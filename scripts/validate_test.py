#!/usr/bin/env python3
"""Unit tests for scripts/validate.py policy checks."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import validate  # noqa: E402


class ValidatePolicyTests(unittest.TestCase):
    def test_required_checksum_missing_fails(self) -> None:
        module = {
            "repo": "https://github.com/Muxcore-Media/admin-ui",
            "version": "v0.1.10",
            "required": True,
        }
        with self.assertRaises(SystemExit):
            validate.check_required_checksum("default", module)

    def test_required_checksum_present_passes(self) -> None:
        module = {
            "repo": "https://github.com/Muxcore-Media/admin-ui",
            "version": "v0.1.10",
            "required": True,
            "checksum": "sha256:" + "a" * 64,
        }
        validate.check_required_checksum("default", module)

    def test_optional_module_without_checksum_passes(self) -> None:
        module = {
            "repo": "https://github.com/Muxcore-Media/jellyfin",
            "version": "v0.2.4",
            "required": False,
        }
        validate.check_required_checksum("media", module)

    def test_forbidden_indexer_fails(self) -> None:
        module = {
            "repo": "https://github.com/Muxcore-Media/indexer-piratebay",
            "version": "v0.1.0",
        }
        with self.assertRaises(SystemExit):
            validate.check_forbidden_indexers("media", module)

    def test_checksum_consistency_mismatch_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            tags = base / "tags"
            tags.mkdir()
            (tags / "default.json").write_text(
                json.dumps(
                    {
                        "name": "default",
                        "description": "d",
                        "version": "1.0.0",
                        "modules": [
                            {
                                "repo": "https://github.com/Muxcore-Media/admin-ui",
                                "version": "v0.1.10",
                                "required": True,
                                "checksum": "sha256:" + "a" * 64,
                            }
                        ],
                    }
                )
            )
            (tags / "minimal.json").write_text(
                json.dumps(
                    {
                        "name": "minimal",
                        "description": "m",
                        "version": "1.0.0",
                        "modules": [
                            {
                                "repo": "https://github.com/Muxcore-Media/admin-ui",
                                "version": "v0.1.10",
                                "required": True,
                                "checksum": "sha256:" + "b" * 64,
                            }
                        ],
                    }
                )
            )
            with self.assertRaises(SystemExit):
                validate.check_checksum_consistency(
                    sorted(tags.glob("*.json"))
                )

    def test_checksum_consistency_match_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            tags = base / "tags"
            tags.mkdir()
            checksum = "sha256:" + "c" * 64
            for name in ("default", "minimal"):
                (tags / f"{name}.json").write_text(
                    json.dumps(
                        {
                            "name": name,
                            "description": name,
                            "version": "1.0.0",
                            "modules": [
                                {
                                    "repo": "https://github.com/Muxcore-Media/admin-ui",
                                    "version": "v0.1.10",
                                    "required": True,
                                    "checksum": checksum,
                                }
                            ],
                        }
                    )
                )
            validate.check_checksum_consistency(sorted(tags.glob("*.json")))


class ValidateIntegrationTests(unittest.TestCase):
    def test_live_repo_passes_with_skip_remote(self) -> None:
        env = {**dict(subprocess.os.environ), "SKIP_REMOTE": "1"}
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "validate.py")],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            self.fail(
                f"validate.py failed:\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
            )


if __name__ == "__main__":
    unittest.main()
