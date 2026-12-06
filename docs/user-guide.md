# bookmark-organizer user guide

This guide covers installing, using, updating and uninstalling `bookmark-organizer`. It also explains what gets installed, where it goes, and which files the tool reads and changes.

`bookmark-organizer` finds duplicate bookmarks and duplicate folders in **Brave, Chrome and Chromium** and cleans them up. It's built and tested for **macOS**. Linux and Windows locations are in the code but untested; support for them is deferred (see [Windows](#windows) and the project [design](design.md#platform-support)).

## Contents

1. [Before you start](#before-you-start)
2. [Install](#install)
3. [What gets installed, and where](#what-gets-installed-and-where)
4. [First run: a safe walkthrough](#first-run-a-safe-walkthrough)
5. [Everyday use](#everyday-use) (including [choosing the browser](#choosing-browsers-and-profiles))
6. [Backups and restore](#backups-and-restore)
7. [Update](#update)
8. [Uninstall](#uninstall)
9. [Troubleshooting](#troubleshooting)

## Before you start

You need:

| Requirement | Why | Check |
|---|---|---|
| macOS | The supported platform (the bash installer also runs on Linux, untested) | — |
| [uv](https://docs.astral.sh/uv/getting-started/installation/) | Installs the tool and its Python dependencies in an isolated environment. uv downloads a suitable Python (3.10+) if you don't have one. | `uv --version` |
| `curl` and `tar` | Download and unpack the source | `curl --version`, `tar --version` |
| `~/.local/bin` on your `PATH` | Where the `bookmark-organizer` command is placed | `echo $PATH` |

No administrator rights (`sudo`) are needed. Everything is installed inside your home folder.

To put `~/.local/bin` on your `PATH`, add this line to `~/.zshrc` (macOS) or `~/.bashrc` (Linux), then open a new terminal:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

`uv tool update-shell` does the same for you.

## Install

### Standard install

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/main/chromium/install.sh | bash
```

Then check it works:

```bash
bookmark-organizer --help
```

### Install a specific release, with verification (recommended)

Installing from `main` gets whatever is on the main branch at that moment. For a fixed, verifiable version, install a release tag and check the download's SHA-256:

```bash
# 1. Get the tarball's checksum (or copy it from the release notes)
curl -fsSL https://github.com/digg-consulting/bookmark-organizer/archive/v0.3.0.tar.gz | shasum -a 256

# 2. Install that exact version; the installer aborts if the checksum differs
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/v0.3.0/chromium/install.sh \
  | BOOKMARK_ORGANIZER_REF=v0.3.0 BOOKMARK_ORGANIZER_SHA256=<checksum from step 1> bash
```

### What the installer does, step by step

1. Checks that `uv`, `curl` and `tar` are available.
2. If a previous installation exists, asks before replacing it (or replaces it without asking when not run from a terminal, or when `FORCE_INSTALL=1`).
3. Downloads the source tarball from GitHub (`github.com/digg-consulting/bookmark-organizer`) into a temporary folder and, if you set `BOOKMARK_ORGANIZER_SHA256`, verifies it.
4. Copies the `chromium/` project into the install folder, replacing any previous copy.
5. Writes `constraints.txt` from the project's `uv.lock`, so dependencies are installed at the exact versions that were tested.
6. Runs `uv tool install`, which builds the tool, downloads its dependencies from PyPI into an isolated environment, and links the `bookmark-organizer` command into `~/.local/bin`.
7. Runs `bookmark-organizer --help` to confirm the install works.
8. Deletes the temporary download folder.

### Installer settings

| Variable | Default | Effect |
|---|---|---|
| `BOOKMARK_ORGANIZER_REF` | `main` | Branch or tag to install |
| `BOOKMARK_ORGANIZER_SHA256` | none | Expected SHA-256 of the downloaded tarball; install stops on mismatch |
| `BOOKMARK_ORGANIZER_SOURCE` | none | Install from a local checkout of `chromium/` instead of downloading (for development) |
| `FORCE_INSTALL` | `0` | `1` replaces an existing install without asking |
| `XDG_DATA_HOME`, `XDG_CONFIG_HOME`, `XDG_CACHE_HOME` | `~/.local/share`, `~/.config`, `~/.cache` | Base folders used below |

## What gets installed, and where

| What | Location | Notes |
|---|---|---|
| The command | `~/.local/bin/bookmark-organizer` | A link to the tool's environment |
| Tool environment | `~/.local/share/uv/tools/bookmark-organizer/` | Managed by uv: the tool's own Python environment with its dependencies |
| Source copy | `~/.local/share/digg/bookmark-organizer/` | The `chromium/` project that was installed, plus `constraints.txt` |
| Config folder | `~/.config/digg/bookmark-organizer/` | Created for future settings; currently empty |
| Cache folder | `~/.cache/digg/bookmark-organizer/` | Created for future use; currently empty |
| uv download cache | uv's cache (`uv cache dir` shows it) | Shared by everything you install with uv |

Dependencies installed into the tool environment (pinned by `uv.lock`): `typer` and `rich`, plus their dependencies `annotated-doc`, `shellingham`, `markdown-it-py`, `mdurl` and `pygments` (and `colorama` on Windows).

Nothing is installed system-wide and no background service is set up. When you run it, the tool makes one network request: it asks GitHub for the latest release, to offer updates ([details](update.md#automatic-update-check); turn off with `BOOKMARK_ORGANIZER_NO_UPDATE_CHECK=1`). Your bookmarks never leave your Mac. The installer and updater download from GitHub and PyPI.

### Files the tool reads and writes

| File | When | Access |
|---|---|---|
| Your browser's `Bookmarks` file (locations below) | `scan` | Read only |
| Your browser's `Bookmarks` file | `dedupe`, `restore` | Read, then replaced after you confirm |
| `Bookmarks.<date>-<time>.bak` next to it | `dedupe`, `restore` | New backup created before every write |
| A file you name with `--output` | `dedupe --output FILE` | Written; the original is not touched |

Bookmark file locations (`<profile>` is `Default` unless you pass `--profile`):

| Browser | macOS | Linux |
|---|---|---|
| Brave | `~/Library/Application Support/BraveSoftware/Brave-Browser/<profile>/Bookmarks` | `~/.config/BraveSoftware/Brave-Browser/<profile>/Bookmarks` |
| Chrome | `~/Library/Application Support/Google/Chrome/<profile>/Bookmarks` | `~/.config/google-chrome/<profile>/Bookmarks` |
| Chromium | `~/Library/Application Support/Chromium/<profile>/Bookmarks` | `~/.config/chromium/<profile>/Bookmarks` |

The tool never touches Chrome's own `Bookmarks.bak`, your history, passwords or any other profile data.

## First run: a safe walkthrough

By default every command works on **every browser** it finds (Brave, Chrome, Chromium), each on its own. A browser with one profile is used as is. If a browser has several, the command stops and lists them: pick one with `--profile "Profile 1"`, or use them all with `--profile all`. To start with one browser, add `--browser chrome` (or `brave`, `chromium`) to every step. See [Choosing browsers and profiles](#choosing-browsers-and-profiles).

1. **Look first.** This only reads your bookmarks:

    ```bash
    bookmark-organizer scan
    ```

    Each profile gets its own report. The line under each heading should say **Checksum verified**. That confirms the tool computes the browser's bookmark checksum correctly, so the browser will accept the deduplicated file as-is.

2. **Quit the browsers completely.** On macOS use Cmd+Q, not just closing the window. A running browser keeps bookmarks in memory and overwrites the file when it saves or exits, undoing the changes. ([Why, in detail](why-close-the-browser.md).) If any browser being changed is open, `dedupe` stops before changing anything and names it.

3. **Preview the changes:**

    ```bash
    bookmark-organizer dedupe --auto --dry-run
    ```

    This prints a table of every change (links removed, folders merged) for each profile, then a summary, and writes nothing.

4. **Remove the duplicates.** Either let the tool decide (keep the first copy of each duplicate):

    ```bash
    bookmark-organizer dedupe --auto
    ```

    or decide each group yourself (the default):

    ```bash
    bookmark-organizer dedupe
    ```

    When more than one profile will be changed, the tool first lists them and asks `Dedupe all N profiles above?`. Then, for each profile, you see the change table and `Write changes to …? [Y/n]`. Answering yes saves a backup and writes that profile's file. A summary table at the end shows what happened to each.

5. **Start the browsers** and check your bookmarks. If anything looks wrong in one profile, quit that browser and run `bookmark-organizer restore --browser chrome --profile Default` (with that browser and profile).

### Interactive choices

`dedupe` works in two steps: first duplicate **folders**, then duplicate **bookmarks** (links). It starts by showing how many of each it found, and labels each step as it begins. Merging folders first means bookmarks that land in the same folder are then caught as duplicates in step 2.

For each **duplicate folder** group (folders are matched by name; each is listed with its bookmark count and how many of those are found only in that folder):

Whenever folders are merged, only **unique** bookmarks move. A bookmark whose URL is already in the folder it would move into is dropped and listed as a removed link. Folders with identical contents therefore end up as one copy.

| Key | Action |
|---|---|
| `K` | Keep the first folder. For each other folder that has contents, you're asked whether to **merge** them into the kept folder (default) or **delete** them. |
| `S` | Select which folder to keep; same as above for the others |
| `D` | Delete one folder you choose; if it has contents, you're asked whether to merge them (default) or delete them |
| `M` (default, just press Enter) | Merge every folder in the group into the highest-level one (the first one if they're at the same level). No further questions. |
| `Q` | Stop: skip the remaining groups of this profile (changes already chosen are still applied if you confirm the write); the next profile starts normally |

For each **duplicate link** group:

| Key | Action |
|---|---|
| `K` | Keep the first copy, remove the others |
| `S` | Select which copy to keep |
| `D` | Delete one copy you choose |
| `A` | Delete **every** copy of this link |
| `Q` | Stop: skip the remaining groups of this profile |

Folders are handled first, then links, so that links brought together by a folder merge are offered as duplicates afterwards.

### What counts as a duplicate

- **Links:** same address after ignoring letter case in the domain, default ports, a trailing `/` and the order of `?` parameters. Titles and folders don't matter. Addresses that differ after `#` are **different** by default, because many web apps use `#` for separate pages.
  - `--ignore-fragment` treats `page#a` and `page#b` as the same.
  - `--loose` also treats `http`/`https` and `www.example.com`/`example.com` as the same, and ignores tracking parameters such as `utm_source`, `fbclid` and `gclid`.
- **Folders:** same name, ignoring case, anywhere in your bookmarks (default). With `--folder-match path`, only folders with the same full path (same name under the same parent) count. A folder is never treated as a duplicate of its own subfolder.
  - `--auto` only merges same-name folders that are in the same place, ignoring the top level and "Imported" folders: `Imported/Fitness/Health` merges into `Fitness/Health`, but `FA/Training` and `Investing/Trading/Training` are kept apart and listed as "Kept separate". Run without `--auto` to decide those yourself.

When folders are merged, their subfolders with the same name are merged too. Bookmarks are never dropped by a merge.

## Everyday use

```bash
bookmark-organizer scan                                  # report duplicates, every browser and profile
bookmark-organizer scan -b chrome --no-folders --loose   # Chrome only, links only, looser matching
bookmark-organizer dedupe --dry-run                      # preview
bookmark-organizer dedupe --auto --remove-empty --yes    # no questions; also remove empty folders
bookmark-organizer dedupe -b brave -p Default            # one profile
bookmark-organizer dedupe -b chrome -p Default -o ~/deduped.json  # write a copy, leave Chrome's file alone
bookmark-organizer dedupe ~/Downloads/Bookmarks          # work on a copied Bookmarks file
```

| Option | Commands | Meaning |
|---|---|---|
| `PATH` | all | Use this Bookmarks file instead of the browsers' own |
| `--browser`, `-b` | all | `all` (default), `brave`, `chrome`, `chromium` |
| `--profile`, `-p` | all | A profile folder, e.g. `Default`, `Profile 1`, or `all`. Needed only when a browser has more than one profile |
| `--links/--no-links`, `--folders/--no-folders` | scan, dedupe | Limit to links or folders |
| `--folder-match name\|path` | scan, dedupe | How folders are matched (see above) |
| `--ignore-fragment`, `--loose` | scan, dedupe | Looser link matching (see above) |
| `--interactive/--auto` | dedupe | Ask per group (default) or decide automatically |
| `--remove-empty` | dedupe | Remove empty folders afterwards |
| `--dry-run` | dedupe | Show every change, write nothing |
| `--yes`, `-y` | dedupe | Don't ask before deduping several profiles or writing each one |
| `--output`, `-o` | dedupe | Write the result to another file (one profile only) |
| `--backup/--no-backup` | dedupe | Back up before writing (default: on) |
| `--allow-running` | dedupe, restore | Write even if a browser seems to be running (not recommended) |
| `--list`, `--from FILE` | restore | List backups, or restore a specific one |
| `--version` | (before the command) | Show the version and exit |
| `--no-update-check` | (before the command) | Skip the update check for this run, e.g. `bookmark-organizer --no-update-check scan` |

`clean`, the name of `dedupe` in v0.2.0, still works. `--browser auto` from v0.2.0 now means `all`.

Run `bookmark-organizer COMMAND --help` for the full list.

### Choosing browsers and profiles

`scan` and `dedupe` work on **every browser** they find, in the order Brave, Chrome, Chromium. Each profile is handled on its own: `dedupe` removes duplicates **inside** each profile and never copies bookmarks between them.

- **Profiles:** a browser with one profile (usually `Default`) is used as is. If a browser has several, the command stops before doing anything and lists them, e.g. `Choose a profile. More than one was found (Chrome: Default, Profile 1).` Then:
  - `--profile "Profile 1"` uses that profile, in every browser that has one by that name;
  - `--profile all` uses every profile of every browser.
- `--browser chrome` (or `brave`, `chromium`) limits the run to one browser. Combine with `--profile` for exactly one profile.
- A file path (`bookmark-organizer scan ~/Downloads/Bookmarks`) uses just that file.
- When `dedupe` would change more than one profile, it lists them and asks `Dedupe all N profiles above?` before starting. `--yes` skips this and the per-profile write question.
- If any browser being changed is running, nothing is changed: quit it and try again. `scan` and `--dry-run` work with browsers open.
- `restore` and `--output` work on one profile at a time; name it with `--browser` and `--profile`.

Making several browsers hold the same bookmarks is a separate, planned command, `sync` (see [design](design.md#sync-engine)).

### If you use Chrome Sync or Brave Sync

Changes made by `dedupe` sync to your other devices like edits made in the browser. Removed duplicates are removed everywhere. Run the cleanup on one computer, start the browser there, and let sync carry the result to the others.

## Backups and restore

Every `dedupe` and `restore` saves the current file first as `Bookmarks.<YYYYmmdd-HHMMSS>.bak` in the profile folder. Backups are never overwritten or deleted by the tool. Delete old ones yourself when you no longer need them.

With the browser quit:

```bash
bookmark-organizer restore --list                    # show backups, newest first
bookmark-organizer restore                           # restore the newest backup
bookmark-organizer restore --from "Bookmarks.20261204-105800.bak"
```

`restore` checks that the backup is a valid bookmarks file and saves the current file as a new backup before replacing it, so a restore can itself be undone.

## Update

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/main/chromium/update.sh | bash
```

From v0.3.0 you rarely need this: each command checks for a newer release and, at a terminal, asks `Update now?`. Yes installs it (SHA-256 verified) and runs your command again ([details](update.md#automatic-update-check)).

`update.sh` checks that the tool is installed, then runs the installer again for the latest `main` (or `BOOKMARK_ORGANIZER_REF`), replacing the source copy and the tool environment. `BOOKMARK_ORGANIZER_REF` and `BOOKMARK_ORGANIZER_SHA256` work the same as for install. Your backups and config are not touched.

Check the installed version with:

```bash
bookmark-organizer --version
```

## Uninstall

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/main/chromium/uninstall.sh | bash
```

| Removed | Kept |
|---|---|
| The `bookmark-organizer` command and its uv tool environment | Your browser bookmarks and all `Bookmarks.*.bak` backups |
| The source copy in `~/.local/share/digg/bookmark-organizer/` | `uv` itself and its download cache |
| The cache folder | The config folder, unless you answer yes when asked (only asked when run in a terminal) |

To remove the backups too, delete the `Bookmarks.*.bak` files in your browser's profile folder (see the locations table above).

## Windows

The bash installers don't run on Windows. With [uv](https://docs.astral.sh/uv/) installed, run:

```powershell
uv tool install "git+https://github.com/digg-consulting/bookmark-organizer@main#subdirectory=chromium"
```

Update with `uv tool upgrade bookmark-organizer` and remove with `uv tool uninstall bookmark-organizer`. Bookmarks are found under `%LOCALAPPDATA%\<vendor>\User Data\<profile>\Bookmarks`. Windows support is deferred and untested.

## Troubleshooting

| Message or problem | What to do |
|---|---|
| `bookmark-organizer: command not found` | `~/.local/bin` is not on your `PATH`. See [Before you start](#before-you-start), then open a new terminal. |
| `'uv' is required but not found in PATH` | Install uv, open a new terminal, and run the installer again. |
| `Brave is running. Quit it first; nothing was changed.` | Quit the browser fully (Cmd+Q on macOS), wait a few seconds, try again. To leave that browser out, use `--browser` for the others. |
| `Choose a profile. More than one was found (…)` | A browser has several profiles. Add `--profile "<name>"` for one, or `--profile all` for every profile. |
| `No Chrome bookmarks found for profile 'Work'.` | Use `--profile` with one of the profiles listed, or leave it out to use them all. |
| `Warning: the file's stored checksum does not match its contents` | The file was edited outside the browser. Cleaning still works; the browser may renumber bookmark IDs once, which is harmless. If `scan` shows this on a file only the browser has touched, please report it. |
| Duplicates came back after cleaning | The browser was running during `dedupe` (used `--allow-running`?), or sync restored them from another device that still had them. Quit the browser and run `dedupe` again. |
| Something went wrong after `dedupe` | Quit the browser and run `bookmark-organizer restore --browser … --profile …` for that profile. |
| `restore works on one profile at a time` | Add `--browser` and `--profile`; the message lists the profiles found. |
| `checksum mismatch` during install | The download doesn't match the SHA-256 you gave. Don't install; check the tag and checksum. |
