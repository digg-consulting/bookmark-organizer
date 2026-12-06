# High-level design

## Purpose

Most people who use more than one browser, or have used one browser for years, end up with bookmarks that are duplicated, scattered across same-name folders, and different from browser to browser. `bookmark-organizer` fixes that from the command line:

1. **Find and remove duplicate bookmarks and folders** in a browser's bookmark store.
2. **Support the browsers people actually use:** Brave, Chrome, DuckDuckGo, Safari and Firefox.
3. **Sync several browsers** so they hold the same bookmarks.

## Scope

| In scope | Out of scope (for now) |
|---|---|
| Local bookmark files of installed browsers | A hosted service or account |
| **macOS** | Linux and Windows (deferred; see [Platform support](#platform-support)) |
| | Mobile browsers (reached indirectly through each browser's own sync) |
| A CLI that works while the browser is closed ([why](why-close-the-browser.md)) | A browser extension or a background daemon |
| Dedup, merge, restore, cross-browser sync | Tagging, dead-link checking, AI categorization (see ideas in [features.md](features.md)) |

At run time the tool makes one network request: it asks GitHub for the latest release, to offer updates (opt-out). Bookmarks never leave the machine. The installer and updater talk to GitHub and PyPI.

## Status

| Area | Status |
|---|---|
| Chromium family (Brave, Chrome, Chromium): scan, dedupe, restore | ✅ Working, v0.3.0 |
| Firefox, Safari, DuckDuckGo | 📋 Planned, after the Chromium tool is stable |
| Cross-browser sync | 📋 Planned, needs the browser-neutral model |
| X (Twitter) bookmarks | 💡 Placeholder in `x/` |

Details per feature are in [features.md](features.md).

## Platform support

**macOS is the only supported platform.** Linux and Windows are deferred until there's a need, but the code is structured so adding them later means filling in tables rather than redesigning.

| Platform | Status | What already exists | What's missing |
|---|---|---|---|
| macOS | ✅ Supported, tested | Paths, `pgrep` process check, bash installers, CI install test | — |
| Linux | ⏸ Deferred | Profile paths, `pgrep` check, bash installers run; CI runs the unit tests on Ubuntu | Manual testing on a real profile; Flatpak/Snap paths and process names |
| Windows | ⏸ Deferred | Profile paths under `%LOCALAPPDATA%`, `tasklist` check | Installer (PowerShell), any testing |

Rules that keep the framework ready:

- **All OS-specific knowledge lives in one place per browser**: the path table and process-name table in `browsers.py` today, the adapter's `locate()` / `is_running()` later. Nothing else in the code branches on the OS.
- **Paths and process checks for deferred platforms stay in the code** and keep their unit tests, so they don't rot, but docs and releases make no promises about them.
- **New browsers are designed for macOS first.** Their adapters get a per-OS path table from the start, with only the macOS row required.

## Repository layout

The repository is organized by **platform**: each top-level folder is a self-contained tool with its own `pyproject.toml`, tests, installers and docs.

```
bookmark-organizer/
├── chromium/     Python CLI for Brave, Chrome, Chromium (the working tool)
├── x/            X (Twitter) bookmark organizer (placeholder)
├── docs/         Project-wide documentation (this folder)
└── .github/      CI (runs in chromium/)
```

When Firefox, Safari and DuckDuckGo support arrives, they are expected to become **adapters inside one package** rather than more top-level tools, because cross-browser sync needs them all in one process. See [Target architecture](#target-architecture-multi-browser-and-sync) and the open question on [repository layout](#open-questions).

## Architecture today (Chromium CLI)

A Python 3.10+ CLI built with [Typer](https://typer.tiangolo.com/) (commands, options) and [Rich](https://rich.readthedocs.io/) (tables, prompts), installed with [uv](https://docs.astral.sh/uv/) as an isolated tool.

```mermaid
flowchart LR
    CLI["cli.py<br/>scan · dedupe · restore"]
    BR["browsers.py<br/>profile paths, find profiles,<br/>running-browser check"]
    PA["parser.py<br/>load + validate JSON,<br/>build node tree"]
    MO["models.py<br/>FolderNode / BookmarkNode<br/>(keeps original fields)"]
    DE["dedup.py<br/>group links and folders"]
    NO["normalizer.py<br/>URL normalization"]
    CL["cleanup.py<br/>interactive / auto decisions,<br/>ChangeLog"]
    WR["writer.py<br/>tree edits, atomic write,<br/>backup, restore"]
    CK["checksum.py<br/>Chromium MD5 checksum"]
    RE["reporter.py<br/>Rich tables"]

    CLI --> BR
    CLI --> PA --> MO
    CLI --> DE --> NO
    CLI --> CL --> WR
    WR --> CK
    CLI --> RE
```

| Module | Responsibility |
|---|---|
| `cli.py` | Commands, option parsing, path resolution, safety checks (browser running, confirm before write) |
| `browsers.py` | Where each browser keeps its `Bookmarks` file (macOS supported; Linux/Windows rows kept for later); profile listing; finds profiles in the order Brave → Chrome → Chromium; best-effort process check |
| `parser.py` | Load and validate the JSON; build trees for the `bookmark_bar`, `other` and `synced` roots |
| `models.py` | Tree nodes. Each node keeps **every original JSON field** in `extra` so writing back is lossless |
| `normalizer.py` | Turns a URL into a comparison key (strict by default; `--ignore-fragment`, `--loose`) |
| `dedup.py` | Groups links by URL key and folders by name or path; never groups a folder with its own subfolder |
| `cleanup.py` | Applies the user's (or `--auto`) decisions; records each change in a `ChangeLog` |
| `writer.py` | Remove / move / recursive merge on the tree; timestamped backups; atomic writes; restore |
| `checksum.py` | Recomputes Chromium's bookmark checksum so the browser accepts the file without renumbering IDs |
| `reporter.py` | Prints duplicate groups and the change table |

Module-level detail: [architecture.md](architecture.md). Runtime behaviour: [how-it-works.md](how-it-works.md).

## Design principles

These hold for every browser and every future feature:

1. **Never lose data the user didn't choose to remove.** Unknown fields round-trip untouched. Folder cleanup merges contents by default; deleting contents needs an explicit choice.
2. **Show before writing.** Every change is listed; `--dry-run` writes nothing.
3. **Every write is reversible.** A timestamped backup is taken before every write, and `restore` undoes it (and backs up the file it replaces).
4. **Never fight the browser.** Writes are refused while the owning browser is running: it holds bookmarks in memory, never re-reads the file, and overwrites it on its next save. See [why-close-the-browser.md](why-close-the-browser.md).
5. **Writes are atomic.** Temp file + fsync + rename, so a crash leaves the original intact.
6. **Respect the browser's own integrity checks and sync metadata.** Keep IDs, GUIDs and sync fields; recompute checksums.
7. **Conservative matching by default, looser on request.** Two bookmarks are duplicates only when they load the same page, unless the user opts into looser rules.
8. **Local.** No telemetry; bookmarks never leave the machine. The only network use at run time is the update check, which is anonymous, has a 2-second limit, fails silently and can be turned off.

## Target architecture: multi-browser and sync

> Status: **proposal**. Nothing below is built yet. It records the intended direction so the Chromium code can evolve towards it.

### Overview

```mermaid
flowchart LR
    subgraph Adapters["Browser adapters (read / write / locate / is_running)"]
        CH["Chromium family<br/>Brave · Chrome · Chromium<br/>(+ Edge, Vivaldi, Opera)"]
        FF["Firefox"]
        SA["Safari"]
        DDG["DuckDuckGo"]
    end
    MODEL["Canonical model<br/>BookmarkTree · Folder · Bookmark<br/>+ native fields per node"]
    subgraph Engines
        DEDUP["Dedup engine<br/>(today's dedup + cleanup)"]
        SYNC["Sync engine<br/>mirror · merge · 3-way"]
    end
    STATE[("Sync state<br/>last-synced snapshots")]

    CH <--> MODEL
    FF <--> MODEL
    SA <--> MODEL
    DDG <--> MODEL
    MODEL <--> DEDUP
    MODEL <--> SYNC
    SYNC <--> STATE
```

### Browser adapter interface

Each browser gets one adapter. The engines only see the canonical model.

```python
class BrowserAdapter(Protocol):
    name: str                                    # "brave", "firefox", ...
    def list_profiles(self) -> list[str]: ...
    def locate(self, profile: str) -> Path | None: ...       # from a per-OS path table; macOS row required
    def is_running(self) -> bool: ...                         # per-OS process names; required, see why-close-the-browser.md
    def read(self, path: Path) -> BookmarkTree: ...
    def write(self, tree: BookmarkTree, path: Path) -> None: ...   # atomic; adapter-specific integrity fixes
    def backup(self, path: Path) -> Path: ...
```

### Browser storage (to confirm with a spike per browser)

| Browser | Store | macOS location | What the adapter must handle |
|---|---|---|---|
| Brave, Chrome, Chromium ✅ | JSON `Bookmarks` | `~/Library/Application Support/<vendor>/<profile>/Bookmarks` | MD5 checksum, `guid`, `meta_info`, `sync_metadata` (done) |
| Edge, Vivaldi, Opera | Same Chromium JSON | Vendor-specific folders | Only new paths and process names |
| Firefox | SQLite `places.sqlite` (`moz_bookmarks` + `moz_places`) | `~/Library/Application Support/Firefox/Profiles/<profile>/` | Locked while Firefox runs; keep `guid` and Firefox Sync change counters; profiles listed in `profiles.ini` |
| Safari | Binary property list `Bookmarks.plist` | `~/Library/Safari/` | Terminal needs Full Disk Access; iCloud Bookmarks may overwrite local edits; Reading List lives in the same file |
| DuckDuckGo | Not yet investigated | — | Storage format and whether it can be safely edited are unknown; needs a spike before committing to support |

### Canonical model

- `BookmarkTree` with named roots. Canonical roots: `toolbar`, `menu`, `other`, `mobile`. Each adapter maps its native roots (Chromium `bookmark_bar`/`other`/`synced`; Firefox toolbar/menu/unfiled/mobile; Safari BookmarksBar/BookmarksMenu) and keeps any root it can't map.
- `Folder` and `Bookmark` carry title, URL, created/modified times, and a `native` dict holding every original field. This generalizes today's `extra` so each adapter round-trips its own format losslessly.
- Identity across browsers: bookmarks by normalized URL plus folder path; folders by path (case-insensitive).

### Sync engine

`dedupe` and `sync` are separate commands. `dedupe` removes duplicates inside each browser profile and never moves bookmarks between them. `sync` makes browsers hold the same bookmarks.

Modes, built in this order:

| Command | Behaviour | Deletions | Needs state? |
|---|---|---|---|
| `sync --from chrome` | **Mirror.** The `--from` browser is the primary; every other browser found becomes an exact copy of it | Yes: carries deletions from the primary, and removes anything that exists only in another browser | No |
| `sync` | **Combine.** Every browser gets everything any of them has, then each is deduplicated | Never | No |
| Two-way `sync` | Carries additions **and deletions** both ways without a primary, by comparing each browser with a last-synced snapshot | Yes | Yes: snapshots in `$XDG_DATA_HOME/digg/bookmark-organizer/sync/` |

Rules shared with `dedupe`: every browser involved must be closed ([why](why-close-the-browser.md)); every file is backed up before writing; before changing more than one browser the tool lists them and asks for confirmation (`--yes` skips it); the plan of changes is shown per browser and `--dry-run` writes nothing.

Mirroring copies bookmarks, not files: each target keeps its own `sync_metadata`, and nodes that already exist there keep their `id` and `guid`, so the target browser's own sync isn't confused.

Profiles: same rule as `dedupe`. A browser with one profile is used as is; with several, the user names one with `--profile` (or `--profile all`). Never a silent "all", because syncing would merge separate identities (work and personal).

Conflicts (same bookmark, different title or location in two browsers): default to the most recently modified, with an interactive option to choose.

Each browser's **own** cloud sync (Chrome Sync, Brave Sync, Firefox Sync, iCloud) will propagate whatever the tool writes. Recommended practice: run sync on one computer and let the browsers' own sync carry the result to other devices.

## Open questions

| Question | Options | Leaning |
|---|---|---|
| Repository layout once more browsers arrive | (a) one package, `adapters/` per browser; (b) keep top-level folder per browser plus a shared core package | (a): sync needs all adapters in one process; `chromium/` becomes the package root |
| DuckDuckGo support | Depends on its storage format and whether edits are safe | Spike first; may ship as import/export only |
| Safari Full Disk Access | Ask users to grant it to the terminal; or read-only via HTML export | Document FDA; fall back to export/import |
| Sync deletions | Never delete (merge) vs snapshot-based 3-way | Ship `mirror` and `merge` first |
| Editing bookmarks without quitting the browser | Browser extension using the bookmarks API (per browser family) vs. keep the closed-browser CLI | Keep the CLI; reconsider an extension for continuous sync. See [why-close-the-browser.md](why-close-the-browser.md#alternatives-considered) |
| When to pick up Linux and Windows | When a user needs it | Deferred; keep the per-OS tables and their tests so it stays cheap |

## Decision log

| Date | Decision | Reason |
|---|---|---|
| 2026-07 | Python CLI with Typer + Rich, installed with `uv tool install` into an XDG layout (`~/.local/share/digg/bookmark-organizer`) | Simple to install without admin rights; isolated dependencies |
| 2026-07-28 | Python ≥ 3.10; ruff + mypy + pytest in CI; Actions pinned to commit SHAs | Conformance with house coding rules |
| 2026-12-04 | Move the CLI into `chromium/`; one folder per platform | Make room for other platforms (X); keep the working tool isolated |
| 2026-12-04 | LinkedIn extension removed from this repo (kept on branch `archive/linkedin-extension`) | Separate product |
| 2026-12-04 | Merge duplicate folders by default; deleting contents only on explicit choice | `--auto` used to delete folder contents silently |
| 2026-12-04 | Keep every original JSON field; recompute Chromium's checksum | Writing used to drop `guid`, `meta_info` etc., which breaks sync and makes Chrome renumber IDs |
| 2026-12-04 | Atomic writes, refuse while browser runs, backups on by default, `restore` command | Prevent lost edits and give an undo |
| 2026-12-04 | Keep URL fragments by default (`--ignore-fragment` to drop) | Hash-routed web apps have distinct pages per fragment |
| 2026-12-04 | Pin installed dependencies to `uv.lock`; optional SHA-256 check of the download | Reproducible, verifiable installs |
| 2026-12-04 | Defer new browsers and sync until the Chromium tool is stable | Get the data-safety foundation right first |
| 2026-12-05 | Support macOS only; defer Linux and Windows but keep their path/process tables in the code | The maintainer and users are on macOS; keeping the per-OS framework makes later support cheap |
| 2026-12-05 | Rename `clean` to `dedupe` (`clean` kept as an alias) | Says what it does; "clean" sounded like it could clear other data |
| 2026-12-05 | `scan` and `dedupe` default to every browser, with a confirmation before changing more than one profile. A browser with several profiles needs `--profile` (a name or `all`); the same rule will apply to `sync` | Auto-detecting only the first browser silently skipped the others; picking profiles is left to the user so work and personal profiles are never mixed by default, and both commands behave the same |
| 2026-12-05 | Check for a newer release on every run and offer to install it (SHA-256 verified, then re-run); opt-out flag and env var | Keep users current without them having to remember; asking first keeps the user in control |
| 2026-12-05 | Publish releases from a GitHub Actions workflow when a version bump reaches `main` (the workflow creates the tag) | Releasing is just merging a PR, with no tag to push by hand; the SHA-256 the update check relies on is always in the notes |
| 2026-12-05 | Keep `dedupe` (inside each browser) and `sync` (between browsers) as separate commands; `sync` = combine, `sync --from` = mirror onto every other browser (no `--to`) | Different intents: "everything everywhere" vs "this browser is the source of truth, deletions included" |
