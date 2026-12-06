# bookmark-organizer

Tools for organizing browser bookmarks: find and remove duplicate bookmarks and folders, and (planned) keep several browsers in sync.

| Browser | Status |
|---|---|
| Brave, Chrome, Chromium | ✅ Scan, clean, restore (macOS) |
| Firefox, Safari, DuckDuckGo | 📋 Planned |
| Cross-browser sync | 📋 Planned |
| Linux, Windows | ⏸ Deferred (paths kept in code, untested) |

## Install

Requires [uv](https://docs.astral.sh/uv/) (`brew install uv`).

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/main/chromium/install.sh | bash
```

To install a specific release and verify the download, see [docs/install.md](docs/install.md). To update or remove the tool: [update](docs/update.md) · [uninstall](docs/uninstall.md).

## Usage

```bash
bookmark-organizer scan --browser chrome                   # read-only report of duplicates
bookmark-organizer clean --browser chrome --auto --dry-run # show every change, write nothing
bookmark-organizer clean --browser chrome                  # clean, deciding each group yourself
bookmark-organizer clean --browser chrome --auto           # clean, keeping the first copy of each
bookmark-organizer restore --browser chrome                # put back the latest backup
```

- **Quit the browser before `clean` or `restore`.** A running browser overwrites the file when it saves ([why](docs/why-close-the-browser.md)). `clean` refuses to write while it's running.
- **Each command works on one browser.** `--browser` is `brave`, `chrome` or `chromium`. Without it, the tool uses the first of Brave, Chrome, Chromium that it finds, so with Brave installed a plain `clean` never touches Chrome. To clean several browsers, run once per browser ([details](docs/user-guide.md#choosing-the-browser)).
- **Every `clean` and `restore` makes a timestamped backup first** (`Bookmarks.YYYYmmdd-HHMMSS.bak`, next to the browser's file).
- For another profile add `--profile "Profile 1"`. To work on a copied file, pass its path: `bookmark-organizer scan ~/Downloads/Bookmarks`.

All options, interactive keys and a safe first run are in the **[user guide](docs/user-guide.md)**.

## Documentation

- [User guide](docs/user-guide.md): a safe first run, every option, backups, troubleshooting
- [Install](docs/install.md) · [Update](docs/update.md) · [Uninstall](docs/uninstall.md)
- [How it works](docs/how-it-works.md): what counts as a duplicate, what `clean` changes, safety
- [Why the browser must be closed](docs/why-close-the-browser.md)
- [Design](docs/design.md) · [Architecture](docs/architecture.md) · [Development](docs/development.md)
- [Feature tracking](docs/features.md) · [To-do](docs/todo.md) · [Changelog](CHANGELOG.md)

Full index: [docs/README.md](docs/README.md).

## Repository layout

- `docs/`: all documentation.
- `chromium/`: source, tests and install scripts of the CLI for Brave, Chrome and Chromium.
- `x/`: X (Twitter) bookmark organizer (planned).
