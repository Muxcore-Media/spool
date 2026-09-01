#!/usr/bin/env python3
"""Validate spool catalog.json and tags/*.json (schema + uniqueness)."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEMVER_TAG = re.compile(r"^v\d+\.\d+\.\d+")
CHECKSUM = re.compile(r"^sha256:[0-9a-f]{64}$")
FORBIDDEN_INDEXERS = ("indexer-piratebay", "indexer-torznab")


def fail(msg: str) -> None:
    print(f"FAIL: {msg}", file=sys.stderr)
    raise SystemExit(1)


def load(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except Exception as e:
        fail(f"{path}: invalid JSON ({e})")


def check_catalog(cat: dict) -> list[dict]:
    for key in ("name", "description", "version", "modules"):
        if key not in cat:
            fail(f"catalog missing {key}")
    mods = cat["modules"]
    if not isinstance(mods, list) or not mods:
        fail("catalog.modules must be a non-empty list")
    names: set[str] = set()
    repos: set[str] = set()
    for i, m in enumerate(mods):
        for key in ("repo", "name", "version"):
            if not m.get(key):
                fail(f"modules[{i}] missing {key}")
        if m["name"] in names:
            fail(f"duplicate module name {m['name']}")
        names.add(m["name"])
        if m["repo"] in repos:
            fail(f"duplicate repo {m['repo']}")
        repos.add(m["repo"])
        if not m["repo"].startswith("https://github.com/"):
            fail(f"{m['name']}: repo must be https://github.com/...")
        if not SEMVER_TAG.match(m["version"]):
            fail(f"{m['name']}: version {m['version']!r} must look like vX.Y.Z")
        if m.get("deprecated") is True and not m.get("description"):
            fail(f"{m['name']}: deprecated modules need a description")
    return mods


def check_tag(path: Path, catalog_by_repo: dict[str, str], catalog_version: str) -> None:
    tag = load(path)
    for key in ("name", "description", "version", "modules"):
        if key not in tag:
            fail(f"{path.name}: missing {key}")
    if tag["version"] != catalog_version:
        fail(
            f"{path.name}: version {tag['version']!r} must match catalog.json "
            f"version {catalog_version!r}"
        )
    seen: set[str] = set()
    for i, m in enumerate(tag["modules"]):
        for key in ("repo", "version"):
            if not m.get(key):
                fail(f"{path.name} modules[{i}] missing {key}")
        if m["repo"] in seen:
            fail(f"{path.name}: duplicate repo {m['repo']}")
        seen.add(m["repo"])
        if m["repo"] not in catalog_by_repo:
            fail(f"{path.name}: {m['repo']} not in catalog.json")
        want = catalog_by_repo[m["repo"]]
        if m["version"] != want:
            slug = m["repo"].rstrip("/").rsplit("/", 1)[-1]
            fail(
                f"{path.name}: {slug} pin {m['version']!r} != catalog {want!r}"
            )
        if "required" in m and not isinstance(m["required"], bool):
            fail(f"{path.name}: required must be bool")
        check_forbidden_indexers(path.name, m)
        check_required_checksum(path.name, m)


def check_forbidden_indexers(tag_name: str, module: dict) -> None:
    slug = module["repo"].rstrip("/").rsplit("/", 1)[-1]
    if slug in FORBIDDEN_INDEXERS:
        fail(
            f"{tag_name}: curated tag must not list live indexer {slug!r} "
            f"({module['repo']}@{module['version']})"
        )


def check_required_checksum(tag_name: str, module: dict) -> None:
    if module.get("required") is not True:
        return
    checksum = module.get("checksum", "")
    if not checksum:
        slug = module["repo"].rstrip("/").rsplit("/", 1)[-1]
        fail(
            f"{tag_name}: required module {slug}@{module['version']} "
            "missing checksum (core ResolveTagModule refuses unloadable pins)"
        )
    if not CHECKSUM.match(checksum):
        slug = module["repo"].rstrip("/").rsplit("/", 1)[-1]
        fail(f"{tag_name}: {slug} checksum {checksum!r} must match sha256:<hex>")


def check_checksum_consistency(tag_paths: list[Path]) -> None:
    """Same repo@version must carry the same checksum across all tags."""
    seen: dict[tuple[str, str], tuple[str, str]] = {}
    for path in tag_paths:
        tag = load(path)
        for m in tag.get("modules", []):
            key = (m["repo"], m["version"])
            checksum = m.get("checksum", "")
            if not checksum:
                continue
            if key in seen:
                prev_tag, prev_sum = seen[key]
                if prev_sum != checksum:
                    slug = m["repo"].rstrip("/").rsplit("/", 1)[-1]
                    fail(
                        f"checksum mismatch for {slug}@{m['version']}: "
                        f"{prev_tag} has {prev_sum!r}, {path.name} has {checksum!r}"
                    )
            else:
                seen[key] = (path.name, checksum)


def tag_exists(slug: str, tag: str, token: str) -> bool | None:
    """Return True/False if resolvable, None on transport/auth errors."""
    # Prefer `gh` (uses user auth / GITHUB_TOKEN) to avoid anonymous rate limits.
    try:
        r = subprocess.run(
            ["gh", "api", f"repos/{slug}/git/ref/tags/{tag}", "--jq", ".ref"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if r.returncode == 0 and tag in (r.stdout or ""):
            return True
        err = (r.stderr or "") + (r.stdout or "")
        if "404" in err or "Not Found" in err:
            # annotated tags sometimes only appear via tags list
            r2 = subprocess.run(
                ["gh", "api", f"repos/{slug}/tags?per_page=100", "--jq", ".[].name"],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            if r2.returncode == 0 and tag in (r2.stdout or "").splitlines():
                return True
            return False
        print(f"WARN: {slug}@{tag}: {err.strip()[:120]}", file=sys.stderr)
        return None
    except FileNotFoundError:
        pass

    url = f"https://api.github.com/repos/{slug}/git/ref/tags/{tag}"
    req = urllib.request.Request(
        url,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "muxcore-spool-validate"},
    )
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return 200 <= resp.status < 300
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False
        print(f"WARN: {slug}@{tag}: HTTP {e.code}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"WARN: {slug}@{tag}: {e}", file=sys.stderr)
        return None


def check_remote_tags(mods: list[dict]) -> None:
    """Optional: verify tags exist (SKIP_REMOTE=1 to disable)."""
    if os.environ.get("SKIP_REMOTE", "") in ("1", "true", "yes"):
        print("skip remote tag checks (SKIP_REMOTE)")
        return
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    missing = []
    for m in mods:
        slug = m["repo"].removeprefix("https://github.com/").rstrip("/")
        tag = m["version"]
        found = tag_exists(slug, tag, token)
        if found is False:
            missing.append(f"{m['name']}@{tag}")
    if missing:
        # Untagged repos are allowed with WARN for first-time pins.
        print("WARN: tags not found on GitHub (publish or retag):")
        for x in missing:
            print(f"  - {x}")
    else:
        print("remote tags OK")


def validate(root: Path | None = None) -> None:
    base = root or ROOT
    cat = load(base / "catalog.json")
    mods = check_catalog(cat)
    catalog_by_repo = {m["repo"]: m["version"] for m in mods}
    tag_paths = sorted((base / "tags").glob("*.json"))
    for path in tag_paths:
        check_tag(path, catalog_by_repo, cat["version"])
        print(f"OK {path.name}")
    check_checksum_consistency(tag_paths)
    print(f"OK catalog.json ({len(mods)} modules)")
    check_remote_tags(mods)
    print("validate OK")


def main() -> None:
    validate()


if __name__ == "__main__":
    main()
