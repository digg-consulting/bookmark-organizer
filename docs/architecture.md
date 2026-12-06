# Architecture

Module-level architecture of the Chromium CLI in [`chromium/`](../chromium/). For the project-wide design see [design.md](design.md).

`bookmark-organizer` is a Python CLI (Typer + Rich) that finds and cleans up duplicate bookmarks and folders in Chromium-family browsers (Brave, Chrome, Chromium).

## Layout

```
chromium/
├── src/bookmark_organizer/
│   ├── cli.py         # Typer commands: scan, dedupe, restore; path resolution; safety checks
│   ├── browsers.py    # Profile paths (macOS/Linux/Windows), find profiles, running-process check
│   ├── parser.py      # Load/validate Bookmarks JSON, build the node tree, collect nodes
│   ├── models.py      # BookmarkNode / FolderNode (keep every original field in `extra`), tree helpers
│   ├── normalizer.py  # URL normalization (strict default; --ignore-fragment; --loose)
│   ├── dedup.py       # Group links by URL key, folders by name or path; drop nested same-name folders
│   ├── cleanup.py     # Interactive/auto decisions; ChangeLog of every change
│   ├── writer.py      # Tree edits (remove, move, recursive merge), atomic write, backups, restore
│   ├── checksum.py    # Chromium's MD5 bookmark checksum
│   ├── reporter.py    # Rich tables for duplicates and changes
│   └── xdg.py         # XDG directories for the installer layout
├── tests/             # pytest suite (unit + CLI end-to-end + installer)
├── install.sh, update.sh, uninstall.sh
├── pyproject.toml, uv.lock
└── plans/             # planning docs (completed plans in plans/archive/)
```

## Data flow (`dedupe`)

1. `cli._resolve_targets` finds the files: an explicit path, or each browser's only profile (`browsers.find_profiles`), narrowed by `--browser`. Without `--profile`, a browser with several profiles stops the run; `--profile NAME` or `--profile all` choose. If any file to be overwritten belongs to a running browser, stop before changing anything. With more than one target, list them and confirm.

Steps 2–8 run in `cli._dedupe_one` once per target; a summary table follows.

2. `parser.load_bookmarks` validates the JSON; `cli` warns if its stored checksum does not match.
3. `parser.build_trees` builds `FolderNode`/`BookmarkNode` trees for `bookmark_bar`, `other`, `synced`. Each node keeps its original JSON fields in `extra`.
4. Folders: `dedup.group_duplicate_folders` → `cleanup.*_cleanup_folders`, which merges (`writer.merge_folders`) or, only on explicit request, deletes. Groups are re-checked before each decision (`models.is_attached`, `dedup.drop_nested`), and moves into a folder's own subtree are refused.
5. Links: `dedup.group_by_normalized_url` on the merged tree → `cleanup.*_cleanup_links`.
6. Optional empty-folder removal.
7. `reporter.print_changes` prints the `ChangeLog`. `--dry-run` stops here.
8. After confirmation: `writer.backup_file` (timestamped), then `writer.write_bookmarks`, which recomputes the checksum and writes via temp file + `os.replace`.

`scan` runs steps 1–3 for each target and prints the duplicate groups plus the checksum status. `restore` validates a backup, backs up the current file, and writes the backup atomically.

## Design rules

- Never drop data the tool did not decide to change: unknown fields round-trip through `extra`.
- Folder cleanup never discards bookmarks unless the user explicitly chooses to.
- Every change is visible before it is written (`--dry-run`) and reversible afterwards (`restore`).
- Writes are atomic and refused while the owning browser is running.

## Out of scope for now

Firefox, Safari, DuckDuckGo and cross-browser sync are planned for a later release. They will need a browser-neutral model with a reader/writer per browser. The proposed design is in [docs/design.md](design.md#target-architecture-multi-browser-and-sync).
