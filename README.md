# MuxCore Official Spool

This is the official module spool for MuxCore. Add this repository URL to your MuxCore instance to discover official modules and tags.

## URL

```
https://github.com/Muxcore-Media/spool
```

## Tags

Tags are curated module presets — a named set of modules that work together. Pull a tag to load its modules:

```bash
# Start MuxCore with the default tag from the official spool
muxcored --tag default

# Use a minimal preset
muxcored --tag minimal

# Media libraries + scanner / roots (fixture-friendly)
muxcored --tag media

# Fixture-first library ingest (no live indexer)
muxcored --tag acquisition

# Optional music/books (+ comics/audiobooks) libraries — not in default/media
muxcored --tag library-plus
```

### Available Tags

| Tag | Description |
|-----|-------------|
| `default` | Admin UI, REST API, local auth, SQLite, **cache-local**, call/publish policy defaults, encryption, secrets, health monitoring, rate limiting, cron scheduler, durable **userdata-local**, tapestry workflow |
| `minimal` | Bare essentials: admin UI, REST API, local auth, SQLite, encryption, secrets, health monitoring |
| `media` | TMDB metadata, movie/TV libraries, automation, call/publish policies, scanner, roots, Jellyfin, **userdata-local**, optional Arr pipeline peers (custom formats, rename, ffprobe, subtitles) |
| `acquisition` | Fixture-first ingest: scanner, root folders, optional list sync — **no** Pirate Bay / Torznab pin |
| `library-plus` | Optional: `media-music` + `media-books` (required), `media-comics` + `media-audiobooks` (optional) — not part of `default`/`media` |
| `workflow` | Optional: `workflow-tapestry` DAG engine — also listed optional on `default`; opt in with `--tag workflow` |
| `cache-redis` | Optional: swap to [`cache-redis`](https://github.com/Muxcore-Media/cache-redis) (shared Redis) — **not** default; do not combine with `cache-local` |
| `secrets-vault` | Optional: swap to [`secrets-vault`](https://github.com/Muxcore-Media/secrets-vault) (Vault/OpenBao / cloud mocks for CI) — **not** default; do not combine with `secrets-file` |
| `playback-plus` | Tautulli / Tracearr parity: `playback-monitor`, optional `playback-guard`, Jellyfin/Plex/Emby bridges, optional `notification-apprise` |
| `playback-plus-postgres` | Same as `playback-plus` with required `database-postgres` and optional `cache-redis` for Timescale session storage |

Every module entry in a tag pins an explicit published semver (`vX.Y.Z`) that must match `catalog.json`. Floating `latest` is rejected by validation.

**Required modules must include a SHA-256 checksum** (`"checksum": "sha256:…"`) on each tag entry. Core `ResolveTagModule` refuses to load required pins without one — e.g. `muxcored --tag media` is unloadable until checksums are populated. Run `ALL_MODULES=1 _mvp/scripts/populate-spool-checksums.sh spool/tags/*.json` after changing pins. Checksums are of the canonical reproducible build of each tag (umbrella ADR-0012: fresh clone, `-trimpath -buildvcs=false`, toolchain from the module `go` line, `linux/amd64`), the same build core's resolver performs (core ≥ v0.6.5).

`worker-pool-memory` remains in `catalog.json` but is **deprecated** (prefer core’s built-in worker pool).

### Fixture-first acquisition

Laptop demos and product gates use **fixture / offline** acquisition — not live pirate indexers or BitTorrent swarms.

- **`acquisition`** pins only library ingest helpers (`media-scanner`, `media-root-folders`, optional `media-list-sync`). It does **not** require `indexer-piratebay`, Torznab, or a live downloader.
- **`media`** adds libraries, automation, and metadata. It also omits live indexer defaults.
- Pair either tag with the installer / `_mvp` default `DOWNLOADER_ENGINE=fixture` when you need a completed download without a swarm.
- Leave `PIRATEBAY_API_BASE` / Torznab URLs unset. Operators who want live indexers must opt in outside these presets (and keep that path out of CI/smoke gates).

```bash
export DOWNLOADER_ENGINE=fixture   # installer / _mvp default
muxcored --tag acquisition         # ingest helpers only
# or:
muxcored --tag media               # libraries + automation, still no live indexer pin
```

### Optional `library-plus`

Music, books, comics, and audiobook managers stay **out of** `default` / `media` so laptop movie/TV demos stay lean. Pull them explicitly:

```bash
muxcored --tag library-plus
```

| Module | Pin | Role in tag |
|--------|-----|-------------|
| [`media-music`](https://github.com/Muxcore-Media/media-music) | `v0.1.0` (catalog) | required |
| [`media-books`](https://github.com/Muxcore-Media/media-books) | `v0.1.0` (catalog) | required |
| [`media-comics`](https://github.com/Muxcore-Media/media-comics) | `v0.1.0` (catalog) | optional (`required: false`) |
| [`media-audiobooks`](https://github.com/Muxcore-Media/media-audiobooks) | `v0.1.0` (catalog) | optional (`required: false`) |
| [`metadata-musicbrainz`](https://github.com/Muxcore-Media/metadata-musicbrainz) | `v0.1.0` (catalog) | optional (`required: false`) |

Pins are the published catalog semver tags. For MuxCore monorepo / workspace demos, you may load the sibling checkouts under `media-music/`, `media-books/`, `media-comics/`, and `media-audiobooks/` at those same versions instead of fetching GitHub release artifacts — keep pin strings aligned with `catalog.json` so `scripts/validate.py` stays green.

### Optional `workflow`

```bash
muxcored --tag workflow
```

Loads [`workflow-tapestry`](https://github.com/Muxcore-Media/workflow-tapestry) (`v0.1.6`). Also present as `required: false` on the `default` tag.

### Optional `cache-redis`

Default keeps [`cache-local`](https://github.com/Muxcore-Media/cache-local). For multi-host / durable shared cache:

```bash
muxcored --tag cache-redis
```

Do **not** combine with `cache-local` in the same mesh. CI in the `cache-redis` repo uses miniredis for unit tests and optional `redis:7-alpine` for a live round-trip.

### Optional `secrets-vault`

Default / `minimal` keep [`secrets-file`](https://github.com/Muxcore-Media/secrets-file). Swap to Vault/OpenBao (or other backends) with:

```bash
muxcored --tag secrets-vault
```

Do **not** combine with `secrets-file` in the same mesh. Local OpenBao Docker smoke lives in the `secrets-vault` repo (`deploy/run-openbao-smoke.sh`).

### Optional `playback-plus`

Tautulli / Tracearr-style session monitoring and guard rules:

```bash
muxcored --tag playback-plus
```

Loads [`playback-monitor`](https://github.com/Muxcore-Media/playback-monitor) (`v0.1.0`, required) plus optional Jellyfin/Plex/Emby bridges and `notification-apprise`. For PostgreSQL/Timescale session storage:

```bash
muxcored --tag playback-plus-postgres
```

Adds required [`database-postgres`](https://github.com/Muxcore-Media/database-postgres) (`v0.1.2`) and optional `cache-redis`. Set `PLAYBACK_MONITOR_DATABASE_URL` (or `DATABASE_URL`); set `PLAYBACK_MONITOR_TIMESCALE=1` for hypertable mode.

### Schema validation

`scripts/validate.py` checks `catalog.json` and `tags/*.json` (required fields, unique repos, semver pins matching the catalog, SHA-256 checksums on required modules, checksum consistency across tags, and no live indexer peers in curated tags). CI runs it via GitHub Actions (`.github/workflows/ci.yml`):

```bash
SKIP_REMOTE=1 python3 scripts/validate.py
python3 -m unittest scripts/validate_test.py -v
```

Omit `SKIP_REMOTE` (or leave it unset) to also warn when catalog pins are missing as GitHub release tags.

### Secrets backends

Preset tags (`default`, `minimal`) pin [`secrets-file`](https://github.com/Muxcore-Media/secrets-file) for local encrypted-file secrets. Optional tag [`secrets-vault`](tags/secrets-vault.json) pins [`secrets-vault`](https://github.com/Muxcore-Media/secrets-vault) (`v0.1.1`) for Vault/OpenBao (local Docker smoke), Infisical, AWS Secrets Manager, GCP Secret Manager, or Azure Key Vault. **Not** part of default/minimal — opt in with `--tag secrets-vault`. Never run both secrets modules (one `secrets` capability per mesh). `secrets-vault` does not embed a secrets server; point env at OpenBao/Vault or your provider (cloud backends are mock-only in unit tests).

### Cache backends

Preset tags `default` (and laptop demos) pin [`cache-local`](https://github.com/Muxcore-Media/cache-local) (`v0.1.1`) for a **process-local** in-memory `CacheLayer` (`cache.local`, plus legacy `cache.memory` alias). Optional tag [`cache-redis`](tags/cache-redis.json) pins [`cache-redis`](https://github.com/Muxcore-Media/cache-redis) (`v0.1.5`) when you need a shared Redis. **Not** part of default/minimal — opt in with `--tag cache-redis`. Never run both cache modules (one `cache` capability per mesh).

```bash
muxcored --tag cache-redis
```

### Tag Definition Format

Tags live in `tags/<name>.json`:

```json
{
  "name": "default",
  "description": "The official MuxCore starter setup",
  "version": "2.1.0",
  "modules": [
    {
      "repo": "https://github.com/Muxcore-Media/admin-ui",
      "version": "v0.1.0",
      "required": true
    }
  ]
}
```

- `required: true` — core refuses to start without this module (must include `checksum`)
- `required: false` — core starts without it but logs a warning

## For Third-Party Spools

Anyone can create a spool. Create a repo with a `catalog.json` and `tags/` directory. Users add your repo URL to their MuxCore instance with `--spool <url>`.

### Security Warning

**Third-party spools are untrusted.** Modules run with the same privileges as the core process. See [SECURITY.md](SECURITY.md) for the full security disclaimer.

## Module Repo Requirements

Each module repo must have a `muxcore.json` at its root with:

```json
{
  "name": "Module Name",
  "description": "What it does",
  "version": "1.0.0",
  "icon": "https://...",
  "author": "Author Name",
  "kind": "example",
  "capabilities": ["example.capability"],
  "dependencies": [],
  "homepage": "https://github.com/org/repo"
}
```

### Contract Declarations (Required for Third-Party Modules)

If your module uses contract repos that are not from the `Muxcore-Media` GitHub organization, declare them in `muxcore.json` under `contracts`:

```json
{
  "name": "My Custom Module",
  "kind": "example",
  "capabilities": ["example.custom"],
  "contracts": [
    {
      "repo": "github.com/my-org/contracts-example",
      "version": "v2.0.0",
      "interface": "Example"
    }
  ]
}
```

#### How Contract Reconciliation Works

MuxCore uses Go's nominal type system for compile-time safety. Two interfaces with identical method sets but different package paths (e.g., `github.com/my-org/contracts-example.Downloader` vs `github.com/Muxcore-Media/contracts-example.Example`) are different types in Go.

When MuxCore tooling reconciles a module with non-canonical contracts:

1. The reconciler (`contracts-reconciler`) fetches both the third-party contract repo and the canonical Muxcore-Media equivalent
2. It parses both Go source files and extracts interface method signatures via AST
3. If the method sets are structurally identical, it generates a `go.mod replace` directive that normalizes the import to the canonical path
4. If they differ, the import is rejected with a detailed mismatch report

This preserves compile-time type safety while keeping the MuxCore philosophy: **contracts are patterns, not org-bound dependencies.**

#### Requirements for Contract Repos

Third-party contract repos must define interfaces with **structurally identical method signatures** to the canonical equivalents. Only method names, parameter types, and return types are compared — package paths, comments, and embedded interfaces are ignored.

**Recommended:** Use Go type aliases to avoid reconciliation entirely:

```go
package example

import "github.com/Muxcore-Media/contracts-example"

// This IS the same type — no reconciliation needed
type Example = contracts_example.Example
```

Modules that use type aliases don't need contract declarations — the Go compiler already sees them as the canonical types.
