# Update

## Update to the latest version

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/main/chromium/update.sh | bash
```

## Update to a specific release (recommended)

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/v0.2.0/chromium/update.sh \
  | BOOKMARK_ORGANIZER_REF=v0.2.0 BOOKMARK_ORGANIZER_SHA256=<sha256> bash
```

Get the SHA-256 from the release notes, or compute it as shown in [install.md](install.md#option-2-a-specific-release-verified-recommended).

## What `update.sh` does

1. Checks that the tool is installed (`$XDG_DATA_HOME/digg/bookmark-organizer/pyproject.toml`). If not, it stops and tells you to run `install.sh`.
2. Downloads `install.sh` for the chosen ref (`main` by default) and runs it with `FORCE_INSTALL=1`.
3. The installer replaces the source copy and the uv tool environment, with dependencies pinned to the new version's `uv.lock`.

It accepts the same settings as the installer (`BOOKMARK_ORGANIZER_REF`, `BOOKMARK_ORGANIZER_SHA256`, `BOOKMARK_ORGANIZER_SOURCE`).

## What changes and what doesn't

| Replaced | Not touched |
|---|---|
| Source copy in `~/.local/share/digg/bookmark-organizer/` | Your browser bookmarks |
| Tool environment and the `bookmark-organizer` command | All `Bookmarks.*.bak` backups |
| | Config and cache folders |

## Check which version is installed

```bash
uv tool list | grep bookmark-organizer
```

## Roll back to an earlier version

Install the older tag over the current one:

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/<tag>/chromium/install.sh \
  | FORCE_INSTALL=1 BOOKMARK_ORGANIZER_REF=<tag> bash
```

Rolling back the tool doesn't change your bookmarks. To undo a `clean`, use `bookmark-organizer restore` (see [the user guide](../chromium/docs/user-guide.md#backups-and-restore)).

## Updating from before v0.2.0

Versions before the `chromium/` restructure were installed from `.../main/install.sh` at the repository root. That URL no longer works after v0.2.0. Run the current installer once; it replaces the old installation in the same place:

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/main/chromium/install.sh | FORCE_INSTALL=1 bash
```

Older versions' `--backup` saved to `Bookmarks.bak`, the same name Chrome uses for its own backup. From v0.2.0 on, backups are timestamped (`Bookmarks.YYYYmmdd-HHMMSS.bak`) and on by default, so the two never collide.

## Developers

From a checkout: `cd chromium && BOOKMARK_ORGANIZER_SOURCE="$PWD" bash update.sh`.
