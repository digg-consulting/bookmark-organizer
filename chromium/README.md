# bookmark-organizer

CLI utility to find and clean up duplicate bookmarks and folders in Brave, Chrome and Chromium.

## Installation

Requires [uv](https://docs.astral.sh/uv/).

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/main/chromium/install.sh | bash
```

To install a specific release and verify the download, pass a tag and the tarball's SHA-256:

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/v0.2.0/chromium/install.sh \
  | BOOKMARK_ORGANIZER_REF=v0.2.0 BOOKMARK_ORGANIZER_SHA256=<sha256> bash
```

Dependencies are pinned to the committed `uv.lock`.

Project-wide docs (design, feature tracking, to-do) are in [../docs/](../docs/README.md).

**New here? Read the [user guide](docs/user-guide.md)**: what gets installed and where, a safe first run, backups, updating and uninstalling.

## Update

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/main/chromium/update.sh | bash
```

## Uninstall

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/main/chromium/uninstall.sh | bash
```

Backups next to your browser's `Bookmarks` file are not removed.

## Usage

**Quit the browser before running `clean` or `restore`.** Browsers keep bookmarks in memory and overwrite the file when they save or exit ([details](../docs/why-close-the-browser.md)). `clean` refuses to write while the browser is running (override with `--allow-running`, or write a copy with `--output`).

Scan for duplicates without changing anything:

```bash
bookmark-organizer scan                      # auto-detects Brave, then Chrome, then Chromium
bookmark-organizer scan --browser chrome --profile "Profile 1"
```

See exactly what `clean` would do, without writing:

```bash
bookmark-organizer clean --dry-run
bookmark-organizer clean --auto --dry-run
```

Clean up, deciding each group yourself (default) or automatically:

```bash
bookmark-organizer clean --browser brave
bookmark-organizer clean --browser brave --auto
```

Restore the most recent backup, or list backups:

```bash
bookmark-organizer restore --list
bookmark-organizer restore
bookmark-organizer restore --from "Bookmarks.20261204-105800.bak"
```

### Options

| Option | Commands | Meaning |
|---|---|---|
| `PATH` | all | Use this Bookmarks JSON file instead of the browser profile's |
| `--browser`, `-b` | all | `auto` (default), `brave`, `chrome`, `chromium` |
| `--profile`, `-p` | all | Profile folder, e.g. `Default` (default) or `Profile 1` |
| `--links/--no-links`, `--folders/--no-folders` | scan, clean | Limit to links or folders |
| `--folder-match name\|path` | scan, clean | `name` (default): same folder name anywhere. `path`: same full path only |
| `--ignore-fragment` | scan, clean | Treat URLs that differ only after `#` as duplicates |
| `--loose` | scan, clean | Also match `http`/`https`, `www.`/bare host, and ignore tracking parameters |
| `--interactive/--auto` | clean | Ask per group (default) or keep the first automatically |
| `--remove-empty` | clean | Remove empty folders afterwards |
| `--dry-run` | clean | List every change, write nothing |
| `--output`, `-o` | clean | Write the result to another file |
| `--backup/--no-backup` | clean | Timestamped backup before overwriting (default: on) |
| `--allow-running` | clean, restore | Write even if the browser appears to be running |

## How it works

`bookmark-organizer` reads the browser's `Bookmarks` JSON file, finds duplicates, applies your decisions to an in-memory tree, and writes the file back.

### What is a duplicate

**Links** are compared by a normalized URL: scheme and host lowercased, default ports (`:80`, `:443`) removed, trailing slash removed, query parameters sorted. Fragments (`#...`) are kept by default because many web apps route on them; `--ignore-fragment` drops them. `--loose` additionally treats `http`/`https` and `www.`/bare host as equal and drops tracking parameters (`utm_*`, `fbclid`, `gclid`, ...). Titles and folder locations are ignored. Bookmarks with an empty URL are never grouped.

**Folders** are compared by case-insensitive name anywhere in the tree (`--folder-match name`), or by full path (`--folder-match path`). A folder is never grouped with its own subfolder (`Work/Work`).

### What clean does

1. **Folders first.** In each group one folder is kept. The others are merged into it: their bookmarks and subfolders move over, and subfolders with the same name are merged recursively. `--auto` always merges, but only folders in the same place: ignoring the bookmark root and "Imported" folders, one path must end with the other (`Imported/Fitness/Health` merges into `Fitness/Health`; `FA/Training` and `Investing/Trading/Training` are kept apart and reported). Interactively you can keep one, delete one, or merge all; when a folder with contents would be removed, you are asked whether to merge (default) or delete its contents.
2. **Then links**, in the merged tree. In each group one bookmark is kept (the first, or the one you choose) and the rest are removed.
3. Optionally, empty folders are removed (`--remove-empty`).
4. Every change is listed in a table. With `--dry-run`, nothing is written.
5. Otherwise, after you confirm, a timestamped backup (`Bookmarks.YYYYmmdd-HHMMSS.bak`) is saved and the file is written atomically.

### What is preserved

Every field of every bookmark and folder is kept, including `id`, `guid`, `date_last_used` and `meta_info`, plus top-level data such as `sync_metadata`. Folders that changed get a new `date_modified`. The file's `checksum` is recomputed with Chromium's algorithm so the browser does not reassign bookmark IDs on load. `scan` prints "Checksum verified" when the stored checksum of your untouched file matches this computation.

### Files

Profile locations searched:

| Browser | macOS | Linux | Windows |
|---|---|---|---|
| Brave | `~/Library/Application Support/BraveSoftware/Brave-Browser/<profile>/Bookmarks` | `~/.config/BraveSoftware/Brave-Browser/<profile>/Bookmarks` | `%LOCALAPPDATA%\BraveSoftware\Brave-Browser\User Data\<profile>\Bookmarks` |
| Chrome | `~/Library/Application Support/Google/Chrome/<profile>/Bookmarks` | `~/.config/google-chrome/<profile>/Bookmarks` | `%LOCALAPPDATA%\Google\Chrome\User Data\<profile>\Bookmarks` |
| Chromium | `~/Library/Application Support/Chromium/<profile>/Bookmarks` | `~/.config/chromium/<profile>/Bookmarks` | `%LOCALAPPDATA%\Chromium\User Data\<profile>\Bookmarks` |

macOS is the supported platform. Linux and Windows locations are kept in the code for later but are untested; on Windows there is no installer (use `uv tool install` from a checkout of `chromium/`).

The installed tool lives under `$XDG_DATA_HOME/digg/bookmark-organizer` (default `~/.local/share/...`), with config and cache directories under `$XDG_CONFIG_HOME` and `$XDG_CACHE_HOME`.

### Chrome Sync

If sync is on, the changes you make (removed bookmarks, merged folders) sync to your other devices like edits made in the browser. Run `clean` while the browser is closed, then start it.

## Development

```bash
cd chromium
uv sync
uv run pytest tests/
uv run ruff check src/ tests/
uv run mypy src/ tests/
```

`./bookmark-organizer` runs the CLI from the checkout via `uv run`.

To try the installer against your working copy without downloading:

```bash
BOOKMARK_ORGANIZER_SOURCE="$PWD" bash install.sh
```
