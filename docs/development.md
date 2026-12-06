# Development

## Setup

Requires [uv](https://docs.astral.sh/uv/). All commands run from `chromium/`.

```bash
git clone https://github.com/digg-consulting/bookmark-organizer.git
cd bookmark-organizer/chromium
uv sync                         # creates .venv with dev tools (pytest, ruff, mypy)
./bookmark-organizer --help     # runs the CLI from the checkout via `uv run`
```

Work on a **copy** of a real `Bookmarks` file, or pass `--output`, while developing:

```bash
cp ~/Library/Application\ Support/BraveSoftware/Brave-Browser/Default/Bookmarks /tmp/Bookmarks
./bookmark-organizer dedupe /tmp/Bookmarks --dry-run
```

## Checks

These are what CI runs. Run them before every push.

```bash
uv run pytest tests/ -v --deselect tests/test_install.py   # unit + CLI tests
uv run pytest tests/test_install.py -v                     # installer end-to-end (slower)
uv run ruff check src/ tests/
uv run mypy src/ tests/
bash -n install.sh && bash -n uninstall.sh && bash -n update.sh
```

Test the installer against your working copy:

```bash
BOOKMARK_ORGANIZER_SOURCE="$PWD" FORCE_INSTALL=1 bash install.sh
```

## Tests

| File | Covers |
|---|---|
| `test_parser.py` | Loading, validation, tree building |
| `test_normalizer.py` | URL normalization rules |
| `test_dedup.py` | Link and folder grouping, nested folders |
| `test_cleanup_links.py`, `test_cleanup_folders.py` | Decisions, merges, ChangeLog |
| `test_writer.py` | Field preservation, atomic writes, backups |
| `test_checksum.py` | Chromium checksum algorithm |
| `test_auto_detect.py` | Browser paths, profiles, auto-detect |
| `test_cli.py` | End-to-end `scan` / `dedupe` / `restore` |
| `test_install.py` | Installer into a temporary home |

Shared fixtures are in `conftest.py` and `helpers.py`. Every bug fix gets a regression test.

## CI

`.github/workflows/ci.yml`, on pushes and PRs to `main`, with `working-directory: chromium`:

- **test** (Ubuntu): `uv sync --frozen`, pytest (without the install test), ruff, mypy, `bash -n` on scripts.
- **install-test** (Ubuntu, macOS): the installer end-to-end.

Actions are pinned to commit SHAs; keep them pinned when updating.

macOS is the supported platform, so a change is only done once it works on a real Mac profile. The Ubuntu jobs stay as a cheap check that the deferred Linux code still runs (see [design.md](design.md#platform-support)). When touching `browsers.py`, keep the Linux and Windows rows and their tests intact.

## Conventions

- **Python 3.10+**, `from __future__ import annotations`, modern type syntax (`list[str]`, `X | None`), `__all__` sorted, line length 100.
- **Plans before significant work.** Write `chromium/plans/YYYY-MM-DD-<topic>.md` (problem, design, numbered tasks, verification, risks). Move it to `plans/archive/` when done.
- **Commit messages:** conventional style (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`), optionally with a feature or task ID: `feat(F-212): add --version`.
- **Branches:** work on a branch, PR into `main`; CI must be green.
- **Design rules** in [design.md](design.md#design-principles) are non-negotiable: never drop data silently, show before writing, back up, refuse while the browser runs, write atomically.
- **Docs:** update [features.md](features.md), [todo.md](todo.md) and [CHANGELOG.md](../CHANGELOG.md) in the same PR as the change. Options changes go in the [user guide](user-guide.md#everyday-use) (the only full options table), and in the root [README](../README.md) if a main command changes.

## Dependencies

Runtime: `typer`, `rich`. Dev: `pytest`, `ruff`, `mypy`. To change them:

```bash
uv add <package>            # or: uv add --dev <package>
uv lock                     # commit the updated uv.lock
```

The installer pins users to `uv.lock`, so a dependency change only reaches users when `uv.lock` is committed.

## Release process

Releasing is merging a pull request; no tag needs to be pushed by hand.

1. Make sure `main` is green and [todo.md](todo.md) has nothing blocking for the release.
2. In a pull request: bump `version` in `chromium/pyproject.toml` and run `uv lock`; move the `Unreleased` section in [CHANGELOG.md](../CHANGELOG.md) under `## [X.Y.Z] - YYYY-MM-DD`; update the version-pinned examples in [install.md](install.md), [update.md](update.md) and the [user guide](user-guide.md).
3. Merge it. The **Release** workflow (`.github/workflows/release.yml`) runs on every push to `main`: when tag `vX.Y.Z` has no release yet, it creates the tag on the merged commit and publishes the release with the changelog section plus the source tarball's SHA-256. It fails, publishing nothing, if the changelog has no section for the version. Pushes that don't change the version do nothing.
4. Installed copies offer the new version on their next run (the update check reads the latest release and its SHA-256).
5. Install the release on a clean machine (or a temporary `HOME`) and run `scan` against a real profile.

Pushing a `vX.Y.Z` tag by hand still works (it must match `pyproject.toml`), and the workflow can be re-run from the Actions tab.
