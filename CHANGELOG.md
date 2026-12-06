# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

Feature IDs refer to [docs/features.md](docs/features.md).

## [Unreleased]

## [0.3.0] - 2026-12-05

`clean` becomes `dedupe` and works on every browser at once, and the tool now keeps itself up to date. Updating from v0.2.0: see [docs/update.md](https://github.com/digg-consulting/bookmark-organizer/blob/main/docs/update.md#updating-from-v020).

### Changed
- **`clean` is now `dedupe`.** `clean` still works and prints a note.
- `scan` and `dedupe` work on **every browser** by default (`--browser all`), each on its own, instead of the first browser found. A browser with one profile is used as is; if a browser has several, the command stops and asks for `--profile NAME` or `--profile all`. `--browser auto` now means `all`.
- Before changing more than one profile, `dedupe` lists them and asks for confirmation; a summary table follows. If any browser being changed is running, nothing is changed.
- Interactive `Q` skips the rest of the current profile only.
- `restore` and `--output` work on one profile at a time and say so if several match.
- Documentation for using the tool moved to the top of the repository: the user guide is now `docs/user-guide.md` and the architecture notes `docs/architecture.md`. The root README shows the main commands; `chromium/README.md` points to the root docs. The full options table is kept in one place, the user guide.

### Added
- `dedupe --yes` skips the confirmations.
- Planned features: `sync` modes (combine, and mirror with `--from`), sorting, finding dead links (see `docs/features.md`).
- **Update check:** every command checks GitHub for a newer release (2-second limit, silent on any error). At a terminal it asks `Update now?`; yes installs the release with its SHA-256 verified and re-runs the command. Elsewhere it prints the update command. Turn off with `--no-update-check` or `BOOKMARK_ORGANIZER_NO_UPDATE_CHECK=1`.
- `bookmark-organizer --version` (F-212).
- Releases are published automatically: when a version bump reaches `main`, a workflow creates the `vX.Y.Z` tag and publishes the release with the notes from this changelog and the tarball's SHA-256.
- User guide: "Choosing browsers and profiles".

## [0.2.0] - 2026-12-05

A stabilization release focused on never losing bookmarks. Checked against a real Chrome profile (1,436 bookmarks): checksum verified, no bookmarks lost by `clean --auto`, `restore` returns the original file byte for byte.

### Changed
- macOS is now the only supported platform. Linux and Windows are deferred; their bookmark paths and process checks stay in the code for later.
- **Repository restructured:** the CLI now lives in `chromium/`. Install, update and uninstall URLs changed to `.../main/chromium/*.sh`; **the old root `install.sh` URL no longer works.**
- `clean --auto` merges duplicate folders instead of deleting them with their contents (F-103, F-104). It only merges same-name folders in the same place (ignoring the bookmark root and "Imported" folders), so `FA/Training` and `Investing/Trading/Training` are kept apart and reported.
- Duplicate folders are merged recursively; same-name subfolders are merged too (F-104).
- Folders are cleaned before links, so links brought together by a merge are deduplicated (F-105).
- URL fragments (`#…`) are kept by default; use `--ignore-fragment` to drop them (F-107).
- Backups are on by default and timestamped (`Bookmarks.YYYYmmdd-HHMMSS.bak`); Chrome's own `Bookmarks.bak` is never touched (F-205).
- Installed dependencies are pinned to the committed `uv.lock` (F-503).

### Added
- `restore` command with `--list` and `--from` (F-206).
- `--dry-run` prints every planned change (F-207).
- `--profile`, Chromium on macOS, Windows paths (F-210).
- `--folder-match name|path` (F-106) and `--loose` matching (F-107).
- Refuse to write while the browser is running; `--allow-running` override (F-203).
- Installer options `BOOKMARK_ORGANIZER_REF`, `BOOKMARK_ORGANIZER_SHA256`, `BOOKMARK_ORGANIZER_SOURCE` (F-502).
- User guide (`chromium/docs/user-guide.md`) and architecture notes.
- Project documentation in `docs/`: design, how it works, install, update, uninstall, feature tracking, to-do list, development guide, why the browser must be closed; this changelog.

### Fixed
- Writing no longer drops `id`, `guid`, `date_last_used`, `meta_info` or `sync_metadata`, and the `checksum` is recomputed so the browser doesn't renumber bookmarks (F-201, F-202).
- Interactive "Delete #N" on folders deleted the wrong folders.
- Merging a folder into its own same-name subfolder detached the subtree.
- Files are written atomically (F-204).
- `--browser chromium` didn't work; only the `Default` profile was searched.
- The change table now lists subfolders merged along with their parent folder; before, they were removed without a row.

### Removed
- LinkedIn extension (archived on branch `archive/linkedin-extension`).

## [0.1.0]

Initial release of the CLI.

### Added
- `scan` and `clean` for Brave and Chrome bookmarks (F-101, F-102).
- Interactive and `--auto` cleanup; `--remove-empty`; `--links/--folders` filters (F-108, F-109).
- Full paths for duplicate folders in reports.
- `--output` and optional `--backup` (F-208).
- Browser auto-detection (F-210).
- Install, update and uninstall scripts with an XDG layout; install regression test (F-502).
- CI with pytest, ruff and mypy; Actions pinned to commit SHAs.

[Unreleased]: https://github.com/digg-consulting/bookmark-organizer/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/digg-consulting/bookmark-organizer/releases/tag/v0.3.0
[0.2.0]: https://github.com/digg-consulting/bookmark-organizer/releases/tag/v0.2.0
