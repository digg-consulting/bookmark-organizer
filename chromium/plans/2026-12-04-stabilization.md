# Plan: Stabilize the Chromium CLI

## Problem Statement

A review on 2026-12-04 found that `clean` could silently lose bookmarks and damage sync data, and that the repository was half-way through moving the CLI into `chromium/`:

- `clean --auto` deleted duplicate folders with their contents.
- Interactive "Delete #N" on folders kept #N and deleted the others.
- Writing dropped `id`, `guid`, `date_last_used`, `meta_info` and left a stale `checksum`.
- Merging a folder into its own same-name subfolder detached the subtree.
- The live file was overwritten non-atomically, with no running-browser check and backups off by default.
- URL normalization merged distinct hash-routed pages; `--browser chromium` was broken; only the `Default` profile was searched.
- CI and the installer still pointed at the pre-restructure root copy; `uv.lock` was not committed.

New browsers and sync are explicitly deferred. The LinkedIn extension moves to its own tool (archived on branch `archive/linkedin-extension`).

## Design

- Nodes keep all original JSON fields (`extra`); only changed fields are rewritten. Changed folders get a new `date_modified`. The checksum is recomputed with Chromium's algorithm.
- Folder cleanup merges by default (recursively, case-insensitive); deletion of contents only on explicit choice. Folders are processed before links so link groups reflect the merged tree.
- Groups are re-validated before each decision; nested same-name folders are never grouped; moves into a folder's own subtree raise.
- All changes are recorded in a `ChangeLog`, printed for every run and for `--dry-run`.
- Writes: running-browser check, timestamped backup (default on), temp file + `os.replace`. New `restore` command.
- Matching: fragments kept by default (`--ignore-fragment` opt-in), `--loose` rules, `--folder-match name|path`.
- Paths: `browsers.py` covers macOS, Linux, Windows; `--profile`; Chromium on macOS.
- Repo: remove root copy, CI `working-directory: chromium`, installers under `chromium/` with ref/SHA-256 options and local-source mode, `uv.lock` committed and `--frozen`.

## Numbered Tasks

1. Archive and remove `linkedin/`. — Done.
2. Data-safety fixes in `models`, `parser`, `writer`, `cleanup`, `cli`, new `checksum`. — Done.
3. Matching and path improvements in `normalizer`, `dedup`, new `browsers`. — Done.
4. Restructure: remove root copy, CI, installers, `uv.lock`, docs. — Done.
5. Tests for each fix (70 tests); ruff and mypy clean. — Done.

## Verification

```bash
cd chromium
uv run pytest tests/ -v
uv run ruff check src/ tests/
uv run mypy src/ tests/
bash -n install.sh && bash -n uninstall.sh && bash -n update.sh
```

Manual, on a real profile (browser closed):

1. `bookmark-organizer scan` prints "Checksum verified" (confirms the checksum algorithm against the browser's own file).
2. `bookmark-organizer clean --dry-run` lists changes and writes nothing.
3. `bookmark-organizer clean`, then start the browser: bookmarks load, no duplicates reappear from sync.
4. `bookmark-organizer restore` brings back the previous file.

## Risks

- The checksum algorithm is reproduced from Chromium's source, not checked here against a real file. If `scan` reports a mismatch on an untouched file, the browser will reassign bookmark IDs after a clean (GUIDs are preserved, so sync is unaffected).
- Process detection is best-effort (`pgrep`/`tasklist`); `--allow-running` overrides it.
- The old install URL (`.../main/install.sh` at the repo root) stops working once this merges.
