# Install

This installs the Chromium CLI (`bookmark-organizer`), which works with **Brave, Chrome and Chromium**. Firefox, Safari and DuckDuckGo support are not available yet (see [features.md](features.md)).

## Requirements

| Requirement | Why | Check |
|---|---|---|
| macOS | The supported platform (Linux and Windows: see [below](#linux-and-windows)) | — |
| [uv](https://docs.astral.sh/uv/getting-started/installation/) | Installs the tool in an isolated environment and fetches Python 3.10+ if needed | `uv --version` |
| `curl`, `tar` | Download and unpack the source | `curl --version` |
| `~/.local/bin` on `PATH` | Where the command is linked | `echo $PATH` |

No `sudo` is needed. Everything goes inside your home folder.

If `~/.local/bin` isn't on your `PATH`, run `uv tool update-shell` (or add `export PATH="$HOME/.local/bin:$PATH"` to `~/.zshrc`) and open a new terminal.

uv itself can be installed with `brew install uv`.

## Option 1: latest version (quick)

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/main/chromium/install.sh | bash
```

This installs whatever is on the `main` branch right now.

## Option 2: a specific release, verified (recommended)

```bash
# 1. Checksum of the release tarball (or copy it from the release notes)
curl -fsSL https://github.com/digg-consulting/bookmark-organizer/archive/v0.2.0.tar.gz | shasum -a 256

# 2. Install that version; the installer stops if the download doesn't match
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/v0.2.0/chromium/install.sh \
  | BOOKMARK_ORGANIZER_REF=v0.2.0 BOOKMARK_ORGANIZER_SHA256=<checksum from step 1> bash
```

> The `v0.2.0` tag is created when the `stabilize-chromium` branch is merged and released. Until then, use Option 1 or Option 3.

## Option 3: from a local checkout (developers)

```bash
git clone https://github.com/digg-consulting/bookmark-organizer.git
cd bookmark-organizer/chromium
BOOKMARK_ORGANIZER_SOURCE="$PWD" bash install.sh
```

To run without installing at all: `./bookmark-organizer scan` from `chromium/` (uses `uv run`).

## Check the install

```bash
bookmark-organizer --help
bookmark-organizer scan        # read-only; first line should say "Checksum verified"
```

Then follow the [safe first run](../chromium/docs/user-guide.md#first-run-a-safe-walkthrough) in the user guide.

## What the installer does

1. Checks for `uv` (and `curl`/`tar` unless installing from a local source).
2. If already installed, asks before replacing (replaces without asking when not in a terminal or with `FORCE_INSTALL=1`).
3. Downloads `github.com/digg-consulting/bookmark-organizer/archive/<ref>.tar.gz` to a temp folder; verifies SHA-256 if given.
4. Copies `chromium/` to a staging folder, then swaps it into place (a failed copy never leaves a half install).
5. Writes `constraints.txt` from `uv.lock` so dependencies are the exact tested versions.
6. Runs `uv tool install`, which links `~/.local/bin/bookmark-organizer`.
7. Runs `bookmark-organizer --help` to confirm it works, then deletes the temp folder.

## What gets installed, and where

| What | Location |
|---|---|
| Command | `~/.local/bin/bookmark-organizer` |
| Tool environment (Python + `typer`, `rich` and their dependencies) | `~/.local/share/uv/tools/bookmark-organizer/` |
| Source copy + `constraints.txt` | `$XDG_DATA_HOME/digg/bookmark-organizer/` (default `~/.local/share/...`) |
| Config folder (empty, reserved) | `$XDG_CONFIG_HOME/digg/bookmark-organizer/` (default `~/.config/...`) |
| Cache folder (empty, reserved) | `$XDG_CACHE_HOME/digg/bookmark-organizer/` (default `~/.cache/...`) |

No system files, services or background jobs are created.

## Installer settings

| Variable | Default | Effect |
|---|---|---|
| `BOOKMARK_ORGANIZER_REF` | `main` | Branch or tag to install |
| `BOOKMARK_ORGANIZER_SHA256` | — | Expected SHA-256 of the tarball; stops on mismatch |
| `BOOKMARK_ORGANIZER_SOURCE` | — | Install from this local `chromium/` folder instead of downloading |
| `FORCE_INSTALL` | `0` | `1` replaces an existing install without asking |
| `XDG_DATA_HOME`, `XDG_CONFIG_HOME`, `XDG_CACHE_HOME` | `~/.local/share`, `~/.config`, `~/.cache` | Base folders |

## Linux and Windows

Not supported for now (see [design.md](design.md#platform-support)). The code already knows the Linux and Windows bookmark locations, so it may work, but it isn't tested:

- **Linux:** the bash installer above runs unchanged.
- **Windows:** there's no installer. `uv tool install "git+https://github.com/digg-consulting/bookmark-organizer@main#subdirectory=chromium"` installs it without the `uv.lock` pinning.

Planned work for both is listed under "Deferred" in [todo.md](todo.md#deferred-linux-and-windows).

## Troubleshooting

| Problem | Fix |
|---|---|
| `bookmark-organizer: command not found` | `~/.local/bin` isn't on `PATH`; see [Requirements](#requirements), open a new terminal |
| `'uv' is required but not found in PATH` | Install uv, open a new terminal, re-run |
| `checksum mismatch: expected …` | The download doesn't match the SHA-256 you gave. Don't install; check the tag and checksum |
| `downloaded archive has no chromium/pyproject.toml` | The ref predates the `chromium/` restructure; install `main` or a tag from v0.2.0 on |
| `installed CLI failed to run` | Run `~/.local/bin/bookmark-organizer --help` to see the error; reinstall with `FORCE_INSTALL=1` |

Next: [update.md](update.md) · [uninstall.md](uninstall.md)
