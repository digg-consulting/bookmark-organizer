# bookmark-organizer

Tools for organizing browser bookmarks: find and remove duplicate bookmarks and folders, and (planned) keep several browsers in sync.

| Browser | Status |
|---|---|
| Brave, Chrome, Chromium | ✅ Scan, clean, restore (macOS) |
| Firefox, Safari, DuckDuckGo | 📋 Planned |
| Cross-browser sync | 📋 Planned |
| Linux, Windows | ⏸ Deferred (paths kept in code, untested) |

## Quick start

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/main/chromium/install.sh | bash
bookmark-organizer scan             # read-only report
bookmark-organizer clean --dry-run  # preview changes (quit the browser first)
```

## Documentation

- [Install](docs/install.md) · [Update](docs/update.md) · [Uninstall](docs/uninstall.md)
- [User guide](chromium/docs/user-guide.md): a safe first run, everyday use, backups
- [How it works](docs/how-it-works.md): what counts as a duplicate, what `clean` changes, safety
- [Why the browser must be closed](docs/why-close-the-browser.md)
- [High-level design](docs/design.md): architecture today, multi-browser and sync design, decisions
- [Feature tracking](docs/features.md) · [To-do](docs/todo.md) · [Changelog](CHANGELOG.md)
- [Development](docs/development.md): setup, tests, CI, release process

Full index: [docs/README.md](docs/README.md).

## Structure

- `chromium/` — CLI that finds and cleans up duplicate bookmarks and folders in Brave, Chrome and Chromium. See [chromium/README.md](chromium/README.md).
- `x/` — X (Twitter) bookmark organizer (planned).
- `docs/` — project-wide documentation.

Support for other browsers (Firefox, Safari, DuckDuckGo) and syncing between browsers is planned for a later release, once the Chromium tool is stable.
