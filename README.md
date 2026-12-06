# bookmark-organizer

Tools for organizing browser bookmarks: find and remove duplicate bookmarks and folders, and (planned) keep several browsers in sync.

| Browser | Status |
|---|---|
| Brave, Chrome, Chromium | ✅ Scan, dedupe, restore (macOS) |
| Firefox, Safari, DuckDuckGo | 📋 Planned |
| Cross-browser sync | 📋 Planned |
| Linux, Windows | ⏸ Deferred (paths kept in code, untested) |

## Install

Requires [uv](https://docs.astral.sh/uv/) (`brew install uv`).

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/main/chromium/install.sh | bash
```

To install a specific release and verify the download, see [docs/install.md](docs/install.md).

**Updates:** from v0.3.0, each run checks for a newer release and asks `Update now?`; yes installs it (SHA-256 verified) and re-runs your command. Turn it off with `BOOKMARK_ORGANIZER_NO_UPDATE_CHECK=1` ([details](docs/update.md#automatic-update-check)). From v0.2.0, update once by hand: [update](docs/update.md#updating-from-v020) · [uninstall](docs/uninstall.md).

## Usage

```bash
bookmark-organizer scan                    # report duplicates in every browser and profile (read-only)
bookmark-organizer dedupe --auto --dry-run # show every change, write nothing
bookmark-organizer dedupe                  # remove duplicates, deciding each group yourself
bookmark-organizer dedupe --auto           # remove duplicates, keeping the first copy of each
bookmark-organizer restore -b chrome -p Default   # put back the latest backup of one profile
```

- **Every browser by default, one profile each.** `dedupe` and `scan` work on Brave, Chrome and Chromium, each on its own. A browser with one profile is used as is. If a browser has several, the command stops and lists them: pick one with `--profile "Profile 1"`, or use them all with `--profile all`. Before changing more than one profile, `dedupe` lists them and asks to confirm. `--browser chrome` limits it to one browser; a file path uses just that file.
- **`dedupe` doesn't sync browsers.** It removes duplicates inside each profile. Making browsers hold the same bookmarks is the job of `sync`, which is [planned](docs/features.md#4xx-cross-browser-sync).
- **Quit the browsers first.** A running browser overwrites the file when it saves ([why](docs/why-close-the-browser.md)). If any browser being changed is open, `dedupe` stops before changing anything.
- **Every `dedupe` and `restore` makes a timestamped backup first** (`Bookmarks.YYYYmmdd-HHMMSS.bak`, next to the browser's file).

All options, interactive keys and a safe first run are in the **[user guide](docs/user-guide.md)**. `clean`, the command's name in v0.2.0, still works.

## Documentation

- [User guide](docs/user-guide.md): a safe first run, every option, backups, troubleshooting
- [Install](docs/install.md) · [Update](docs/update.md) · [Uninstall](docs/uninstall.md)
- [How it works](docs/how-it-works.md): what counts as a duplicate, what `dedupe` changes, safety
- [Why the browser must be closed](docs/why-close-the-browser.md)
- [Design](docs/design.md) · [Architecture](docs/architecture.md) · [Development](docs/development.md)
- [Feature tracking](docs/features.md) · [To-do](docs/todo.md) · [Changelog](CHANGELOG.md)

Full index: [docs/README.md](docs/README.md).

## Repository layout

- `docs/`: all documentation.
- `chromium/`: source, tests and install scripts of the CLI for Brave, Chrome and Chromium.
- `x/`: X (Twitter) bookmark organizer (planned).
