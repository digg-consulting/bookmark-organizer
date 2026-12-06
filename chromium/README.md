# bookmark-organizer (Chromium CLI)

Source of the `bookmark-organizer` command for Brave, Chrome and Chromium: find and clean up duplicate bookmarks and folders.

**Documentation lives at the top of the repository:** start with the [README](../README.md) and the [user guide](../docs/user-guide.md). Install, update and uninstall: [install](../docs/install.md) · [update](../docs/update.md) · [uninstall](../docs/uninstall.md).

## What's here

| Path | Contents |
|---|---|
| `src/bookmark_organizer/` | The CLI ([architecture](../docs/architecture.md)) |
| `tests/` | pytest suite: unit, CLI end-to-end, installer |
| `install.sh`, `update.sh`, `uninstall.sh` | Installers ([install](../docs/install.md)) |
| `plans/` | Implementation plans (completed ones in `plans/archive/`) |
| `pyproject.toml`, `uv.lock` | Package metadata and pinned dependencies |

## Development

```bash
cd chromium
uv sync
uv run pytest tests/
uv run ruff check src/ tests/
uv run mypy src/ tests/
```

`./bookmark-organizer` runs the CLI from the checkout via `uv run`. To try the installer against your working copy: `BOOKMARK_ORGANIZER_SOURCE="$PWD" bash install.sh`.

More in [development.md](../docs/development.md).
