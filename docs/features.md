# Feature tracking

Status legend: ✅ Done · 🚧 In progress · 📋 Planned · ⏸ Deferred (framework kept, no current plan) · 💡 Idea (not committed) · ❌ Won't do

**Platform:** macOS is the supported platform. Linux and Windows are deferred (see [design.md](design.md#platform-support)).

Each feature has an ID so it can be referenced from [todo.md](todo.md), plans, commits and pull requests (e.g. `feat(F-201): …`).

_Last updated: 2026-12-05._

## Browser support

| Browser | Read / scan | Dedupe | Restore | Sync | Platforms | Notes |
|---|---|---|---|---|---|---|
| Brave | ✅ | ✅ | ✅ | 📋 | macOS | Linux/Windows paths in code, untested |
| Chrome | ✅ | ✅ | ✅ | 📋 | macOS | Linux/Windows paths in code, untested |
| Chromium | ✅ | ✅ | ✅ | 📋 | macOS | Linux/Windows paths in code, untested |
| Edge, Vivaldi, Opera | 💡 | 💡 | 💡 | 💡 | — | Same file format; mostly new paths (F-110) |
| Firefox | 📋 | 📋 | 📋 | 📋 | macOS | `places.sqlite` (F-301) |
| Safari | 📋 | 📋 | 📋 | 📋 | macOS | `Bookmarks.plist`, needs Full Disk Access (F-302) |
| DuckDuckGo | 📋 | 📋 | 📋 | 📋 | macOS | Storage format to be investigated (F-303) |
| X (Twitter) bookmarks | 💡 | — | — | — | — | Placeholder in `x/` (F-501) |

## 1xx: Duplicate detection and cleanup (Chromium)

| ID | Feature | Status | Version | Notes |
|---|---|---|---|---|
| F-101 | `scan`: report duplicate links and folders (read-only) | ✅ | 0.1.0 | |
| F-102 | `dedupe` (`clean` until 0.2.0): interactive per-group decisions (`K/S/D/A/M/Q`) | ✅ | 0.1.0 | Renamed after 0.2.0; `clean` kept as an alias |
| F-103 | `dedupe --auto`: keep first, merge folders | ✅ | 0.1.0 / 0.2.0 | 0.2.0: `--auto` merges instead of deleting, only folders in the same place |
| F-104 | Duplicate folder merge (recursive, case-insensitive) | ✅ | 0.2.0 | |
| F-105 | Folders first, then links in the merged tree | ✅ | 0.2.0 | |
| F-106 | `--folder-match name\|path` | ✅ | 0.2.0 | |
| F-107 | URL normalization: strict default, `--ignore-fragment`, `--loose` | ✅ | 0.2.0 | Fragments kept by default |
| F-108 | `--remove-empty` | ✅ | 0.1.0 | |
| F-109 | `--links/--no-links`, `--folders/--no-folders` | ✅ | 0.1.0 | |
| F-110 | More Chromium-based browsers (Edge, Vivaldi, Opera, Arc?) | 💡 | | Arc uses a different store; check first |
| F-111 | Report-only output formats (`--json`, CSV) for `scan` | 💡 | | Useful for scripting |
| F-112 | Smarter "keep" choice in `--auto` (oldest, most recently used, shortest path) | 💡 | | `date_last_used` is already preserved |
| F-113 | Near-duplicate titles / same page different URL detection | 💡 | | |

## 2xx: Safety, integrity and files

| ID | Feature | Status | Version | Notes |
|---|---|---|---|---|
| F-201 | Lossless round-trip of every JSON field (`id`, `guid`, `meta_info`, `sync_metadata`, …) | ✅ | 0.2.0 | |
| F-202 | Chromium checksum recomputation + `scan` verification | ✅ | 0.2.0 | Confirmed on a real Chrome file (2026-12-05) |
| F-203 | Refuse to write while the browser is running (`--allow-running` override) | ✅ | 0.2.0 | Best-effort process detection; see [why-close-the-browser.md](why-close-the-browser.md) |
| F-204 | Atomic writes | ✅ | 0.2.0 | |
| F-205 | Timestamped backups, on by default | ✅ | 0.2.0 | Replaced 0.1.0's optional `Bookmarks.bak` |
| F-206 | `restore` (`--list`, `--from`), backs up before restoring | ✅ | 0.2.0 | |
| F-207 | `--dry-run` with full change table | ✅ | 0.2.0 | |
| F-208 | `--output` to write a copy | ✅ | 0.1.0 | |
| F-209 | Explicit file path argument | ✅ | 0.1.0 | |
| F-210 | Find browsers and profiles; `--browser` and `--profile` | ✅ | 0.1.0 / 0.2.0 / 0.3.0 | 0.3.0: every browser by default (not the first found); `--profile` needed only when a browser has several (`NAME` or `all`) |
| F-211 | Backup retention / pruning (`restore --prune --keep N`) | 📋 | | Backups currently accumulate forever |
| F-212 | `--version` flag | ✅ | 0.3.0 | |
| F-213 | Config file for default options (in the reserved config folder) | 💡 | | |
| F-214 | Several browsers and profiles in one run, with a confirmation first and a summary after; `--yes` | ✅ | 0.3.0 | |

## 3xx: More browsers

| ID | Feature | Status | Version | Notes |
|---|---|---|---|---|
| F-300 | Browser-neutral model + adapter interface | 📋 | 0.3.0 | Prerequisite for 301–303 and 4xx. See [design.md](design.md#target-architecture-multi-browser-and-sync) |
| F-301 | Firefox adapter (`places.sqlite`) | 📋 | | Keep `guid` and sync counters; refuse while running |
| F-302 | Safari adapter (`Bookmarks.plist`) | 📋 | | Full Disk Access; iCloud interaction |
| F-303 | DuckDuckGo adapter | 📋 | | Spike needed (T-301) |
| F-304 | Import/export standard HTML bookmark files (Netscape format) | 💡 | | Universal fallback for any browser |

## 4xx: Cross-browser sync

`dedupe` works inside each browser. `sync` makes browsers hold the same bookmarks. See [design.md](design.md#sync-engine).

| ID | Feature | Status | Version | Notes |
|---|---|---|---|---|
| F-401 | `sync --from A`: mirror; A is the primary, every other browser becomes an exact copy | 📋 | | Carries deletions from A. Removes anything only in the other browsers (backed up) |
| F-402 | `sync`: combine; every browser gets everything any of them has, then dedupe | 📋 | | Never deletes |
| F-403 | Two-way sync with deletion propagation, no primary | 📋 | | Needs last-synced snapshots |
| F-404 | Conflict resolution (newest wins / interactive) | 📋 | | |
| F-405 | Per-browser dry-run plan for sync | 📋 | | Same principle as `dedupe --dry-run` |
| F-406 | Confirmation listing every browser and profile `sync` will change | 📋 | | Same as `dedupe` with several profiles |
| F-407 | Profiles in `sync`: same rule as `dedupe` (`--profile` needed when a browser has several) | 📋 | | Decided 2026-12-05 |

## 6xx: Organizing beyond duplicates

| ID | Feature | Status | Version | Notes |
|---|---|---|---|---|
| F-601 | Sort bookmarks and folders (by name, date added, last used; folders first) | 📋 | | Per folder or whole tree; same dry-run, backup and confirmation rules |
| F-602 | Find dead links (HTTP errors, unreachable hosts) and offer to remove or move them to a folder | 📋 | | First feature that uses the network: opt-in, rate-limited, report first |

## 5xx: Other platforms and packaging

| ID | Feature | Status | Version | Notes |
|---|---|---|---|---|
| F-501 | X (Twitter) bookmark organizer | 💡 | | `x/` placeholder |
| F-502 | macOS installers (install, update, uninstall) with ref pinning + SHA-256 | ✅ | 0.1.0 / 0.2.0 | Bash; also run on Linux but unsupported there |
| F-503 | Dependencies pinned to `uv.lock` on install | ✅ | 0.2.0 | |
| F-504 | Windows support: PowerShell installer, tested paths and process check | ⏸ | | Paths and `tasklist` check already in code |
| F-507 | Linux support: tested paths, Flatpak/Snap locations and process names | ⏸ | | Paths and `pgrep` check already in code; CI runs unit tests on Ubuntu |
| F-508 | Update check on every run; asks to update, verifies SHA-256, re-runs the command | ✅ | 0.3.0 | `--no-update-check` / `BOOKMARK_ORGANIZER_NO_UPDATE_CHECK=1` |
| F-509 | Release workflow: a version bump merged to `main` creates the tag and publishes the release with changelog notes and SHA-256 | ✅ | 0.3.0 | `.github/workflows/release.yml`; a hand-pushed tag works too |
| F-505 | Publish to PyPI (`uv tool install bookmark-organizer`) | 💡 | | |
| F-506 | Homebrew formula | 💡 | | |
| ❌ | LinkedIn extension | ❌ | | Moved out of this repo (branch `archive/linkedin-extension`) |

## Adding or changing a feature

1. Add a row with the next free ID in the right section, status 💡 or 📋.
2. When work starts, set 🚧 and link the plan in `chromium/plans/` (or the PR).
3. When it ships, set ✅, fill in **Version**, and add it to [CHANGELOG.md](../CHANGELOG.md).
