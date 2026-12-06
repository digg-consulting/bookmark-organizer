# Update

## Automatic update check

Every command first asks GitHub whether a newer release exists. This takes at most 2 seconds; with no network, or any error, it says nothing and the command runs as usual.

When a newer release exists:

- **At a terminal**, you're asked `Update now? [y/n] (y)`. Yes downloads that release, checks it against the SHA-256 in its release notes, reinstalls the tool, and runs your command again with the new version. No continues with the version you have.
- **In a script or pipe**, or when the tool wasn't installed with the installer, it prints the update command instead of asking.

To turn the check off for one run, add `--no-update-check` before the command (`bookmark-organizer --no-update-check scan`). To turn it off always, set `BOOKMARK_ORGANIZER_NO_UPDATE_CHECK=1`, e.g. in `~/.zshrc`. The check sends nothing about you or your bookmarks: it is one anonymous request for the latest release.

v0.2.0 doesn't have this check, so update from v0.2.0 by hand once (below).

## Update to the latest version

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/main/chromium/update.sh | bash
```

## Update to a specific release (recommended)

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/v0.3.0/chromium/update.sh \
  | BOOKMARK_ORGANIZER_REF=v0.3.0 BOOKMARK_ORGANIZER_SHA256=<sha256> bash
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
bookmark-organizer --version
```

(Before v0.3.0, use `uv tool list | grep bookmark-organizer`.)

## Roll back to an earlier version

Install the older tag over the current one:

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/<tag>/chromium/install.sh \
  | FORCE_INSTALL=1 BOOKMARK_ORGANIZER_REF=<tag> bash
```

Rolling back the tool doesn't change your bookmarks. To undo a `dedupe`, use `bookmark-organizer restore` (see [the user guide](user-guide.md#backups-and-restore)).

## Updating from v0.2.0

Run the update once by hand; from v0.3.0 on the tool offers updates itself:

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/main/chromium/update.sh | bash
```

What changes for you:

| v0.2.0 | v0.3.0 |
|---|---|
| `bookmark-organizer clean` | `bookmark-organizer dedupe` (`clean` still works and says so) |
| Without `--browser`, only the first browser found (Brave, then Chrome, then Chromium) | Without `--browser`, every browser; it lists them and asks before changing more than one |
| `--profile` defaulted to `Default` | A browser with one profile needs nothing; with several, pass `--profile NAME` or `--profile all` |
| `Q` in the prompts stopped the whole run | `Q` stops the current profile; the next one starts normally |
| No version flag, no update check | `--version`; an update check on every run ([above](#automatic-update-check)) |

Scripts that ran `clean --browser chrome --auto` keep working. Scripts that relied on the default browser should add `--browser`, and `--yes` if they shouldn't be asked to confirm.

## Updating from before v0.2.0

Versions before the `chromium/` restructure were installed from `.../main/install.sh` at the repository root. That URL no longer works after v0.2.0. Run the current installer once; it replaces the old installation in the same place:

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/main/chromium/install.sh | FORCE_INSTALL=1 bash
```

Older versions' `--backup` saved to `Bookmarks.bak`, the same name Chrome uses for its own backup. From v0.2.0 on, backups are timestamped (`Bookmarks.YYYYmmdd-HHMMSS.bak`) and on by default, so the two never collide.

## Developers

From a checkout: `cd chromium && BOOKMARK_ORGANIZER_SOURCE="$PWD" bash update.sh`.
