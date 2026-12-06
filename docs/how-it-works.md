# How it works

This page explains what `bookmark-organizer` does to your bookmarks, step by step. It describes the Chromium CLI (Brave, Chrome, Chromium), which is the tool that exists today.

## The three commands

| Command | Reads | Writes | Purpose |
|---|---|---|---|
| `scan` | Bookmarks files | Nothing | Report duplicate links and folders per profile, and whether each file's checksum matches |
| `dedupe` | Bookmarks files | Each Bookmarks file (or `--output`), plus a backup of each | Merge duplicate folders, remove duplicate links, optionally remove empty folders, inside each profile separately |
| `restore` | A backup | Bookmarks file, plus a backup of the file it replaces | Undo a `dedupe` |

## Finding the bookmarks file

Chromium-family browsers keep all bookmarks of a profile in one JSON file called `Bookmarks` inside the profile folder.

1. If you pass a path (`bookmark-organizer scan ~/copy/Bookmarks`), only that file is used.
2. Otherwise the tool looks in every browser, in the order Brave, Chrome, Chromium (`--browser` limits it to one). A browser with one profile is used as is. If a browser has several, the command stops and lists them: pick one with `--profile "Profile 1"`, or use them all with `--profile all`. `--profile NAME` uses that profile in every browser that has it.
3. If nothing matches, the error lists the profiles that do exist.

Each profile is processed on its own. `dedupe` never moves bookmarks between profiles or browsers; that's what the planned `sync` command is for.

| Browser | macOS location |
|---|---|
| Brave | `~/Library/Application Support/BraveSoftware/Brave-Browser/<profile>/Bookmarks` |
| Chrome | `~/Library/Application Support/Google/Chrome/<profile>/Bookmarks` |
| Chromium | `~/Library/Application Support/Chromium/<profile>/Bookmarks` |

The code also has Linux (`~/.config/...`) and Windows (`%LOCALAPPDATA%\...`) locations, kept for later; those platforms aren't supported yet.

## The `dedupe` pipeline

```mermaid
flowchart TD
    A0[Find profiles<br/>path / browser / profile] --> B{Any browser being<br/>changed running?}
    B -- yes --> X[Stop before any change<br/>name the browsers to quit]
    B -- no / dry run --> P{More than one profile?}
    P -- yes --> Q{Confirm: dedupe all N?}
    Q -- no --> Z0[Stop. Nothing changed]
    Q -- yes --> C
    P -- no --> C
    C[For each profile:<br/>load + validate JSON<br/>warn if checksum mismatches]
    C --> D[Build trees:<br/>bookmark_bar · other · synced]
    D --> E[1. Folders: group duplicates<br/>merge or delete per decision]
    E --> F[2. Links: group duplicates<br/>in the merged tree, keep one]
    F --> G[3. Optional: remove empty folders]
    G --> H[Print change table]
    H --> I{--dry-run?}
    I -- yes --> Y[Stop. Nothing written]
    I -- no --> J{Confirm write?}
    J -- no --> Z[Discard]
    J -- yes --> K[Timestamped backup]
    K --> L[Recompute checksum<br/>atomic write]
    L --> S[Next profile, then summary table]
    Y --> S
    Z --> S
```

Folders are handled **before** links on purpose: merging two `Recipes` folders can put two copies of the same link side by side, and the link step then catches them.

If you press `Q` during the interactive prompts, the remaining groups of that profile are skipped, the changes chosen so far are still offered for writing, and the next profile starts normally.

## Why the browser must be closed

A running browser keeps its bookmarks in memory, saves them back to the file a few seconds after any change and when it quits, and never re-reads the file. A `dedupe` done while it runs is invisible to the browser and gets overwritten, and sync keeps spreading the old bookmarks. So `dedupe` and `restore` refuse to write while the browser is running (with several browsers, `dedupe` checks them all first and changes nothing if any is open); `scan`, `--dry-run` and `--output` to another file are fine.

On macOS, quit with **Cmd+Q**: closing the window leaves the app running.

Full explanation, including how running browsers are detected, the limits of that check, sync, other browsers and the alternatives considered: **[why-close-the-browser.md](why-close-the-browser.md)**.

## What counts as a duplicate

### Links

Two bookmarks are duplicates when their **normalized URLs** are equal. Titles and folder locations don't matter. Bookmarks with an empty URL are never grouped.

| Rule | Default | `--ignore-fragment` | `--loose` |
|---|---|---|---|
| Scheme and host lowercased | ✓ | ✓ | ✓ |
| Default port removed (`:80`, `:443`) | ✓ | ✓ | ✓ |
| Trailing `/` removed | ✓ | ✓ | ✓ |
| Query parameters sorted | ✓ | ✓ | ✓ |
| `#fragment` ignored | — | ✓ | — (combine both flags to get it) |
| `http` = `https` | — | — | ✓ |
| `www.example.com` = `example.com` | — | — | ✓ |
| Tracking parameters dropped (`utm_*`, `fbclid`, `gclid`, `msclkid`, …) | — | — | ✓ |

Examples:

| URL A | URL B | Default | `--loose` |
|---|---|---|---|
| `https://Example.com/a/` | `https://example.com/a` | duplicate | duplicate |
| `https://example.com/?b=2&a=1` | `https://example.com/?a=1&b=2` | duplicate | duplicate |
| `https://app.example.com/#/inbox` | `https://app.example.com/#/settings` | **different** | **different** |
| `http://www.example.com/a` | `https://example.com/a` | different | duplicate |
| `https://example.com/a?utm_source=x` | `https://example.com/a` | different | duplicate |

Non-web URLs (`chrome://`, `javascript:`, `file://`) are compared almost as-is.

### Folders

| Mode | Two folders are duplicates when… | Example |
|---|---|---|
| `--folder-match name` (default) | they have the same name, ignoring case, anywhere in the tree | `Bar/Recipes` and `Other/Old/recipes` |
| `--folder-match path` | they have the same full path | two `Bar/Recipes` folders side by side |

A folder is never grouped with its own subfolder (`Work` and `Work/Work`), because merging a folder into its own child would detach the whole subtree.

`scan` and interactive `dedupe` show every same-name folder. `dedupe --auto` is more careful and only merges folders that are in the same place. It ignores the bookmark root and any folder named "Imported…" (which browsers create on import), then requires one folder's path to end with the other's:

| Folders | `--auto` |
|---|---|
| `Bar/AI` and `Bar/Imported/AI` | merged |
| `Bar/Fitness/Health` and `Bar/Imported/Health` | merged |
| `Bar/FA/Training` and `Bar/Investing/Trading/Training` | kept apart (reported as "Kept separate") |

Run `dedupe` without `--auto` to merge folders that `--auto` keeps apart.

## What happens to duplicate folders

**Merge** (the default and what `--auto` does): one folder is kept; everything in the others moves into it. Subfolders with the same name are merged recursively, and each one is listed in the change table. Bookmarks are never dropped by a merge.

```
Before                         After merging into the first "Recipes"
Bookmarks bar                  Bookmarks bar
├── Recipes                    ├── Recipes
│   ├── Pasta/                 │   ├── Pasta/
│   │   └── carbonara          │   │   ├── carbonara
│   └── bread                  │   │   └── cacio e pepe
Other bookmarks                │   ├── bread
└── Recipes                    │   └── soup
    ├── Pasta/                 Other bookmarks
    │   └── cacio e pepe       └── (empty "Recipes" removed)
    └── soup
```

**Delete** (interactive only, on explicit choice): when a folder that still has contents would be removed, you're asked whether to merge its contents (default) or delete them.

Interactive keys for both folders and links are listed in the [user guide](user-guide.md#interactive-choices).

## What is preserved

Chromium's `Bookmarks` file holds much more than names and URLs: `id`, `guid`, `date_added`, `date_last_used`, `meta_info`, and top-level `sync_metadata`. Browser sync depends on these.

- Every node keeps all of its original fields; only fields the tool changes are rewritten.
- Folders whose contents changed get a new `date_modified` (Chrome's format: microseconds since 1601-01-01 UTC).
- Unknown fields and top-level keys are written back untouched.

### The checksum

The file has a `checksum` field: an MD5 over every node, walked depth-first through `bookmark_bar`, `other`, `synced`. For each bookmark it hashes the id (UTF-8), name (UTF-16LE), the literal `url` and the URL; for each folder the id, name, the literal `folder`, then its children. If the stored value doesn't match, Chromium **reassigns every bookmark ID** on load.

`bookmark-organizer` reproduces this algorithm and writes the correct checksum after every change. `scan` reports **Checksum verified** when its computation matches what your browser stored, which confirms the algorithm against your real file. A mismatch on an untouched file means the algorithm differs for your browser version; please report it.

## Safety mechanisms

| Mechanism | What it prevents |
|---|---|
| **Running-browser check** (`pgrep -x` on the app name, e.g. `Brave Browser`) | The browser overwriting the cleaned file with its in-memory copy when it quits. Override: `--allow-running`, or write elsewhere with `--output`. See [why-close-the-browser.md](why-close-the-browser.md) |
| **Change table + confirmation** | Surprise changes. `--dry-run` prints the table and stops |
| **Timestamped backup** `Bookmarks.YYYYmmdd-HHMMSS.bak` | Irreversible mistakes. Never overwrites an existing backup; never touches Chrome's own `Bookmarks.bak` |
| **Atomic write** (temp file, fsync, rename) | A half-written file after a crash or full disk |
| **Re-validation before each decision** | Acting on a folder that an earlier merge already moved or emptied |
| **Move guard** | Moving a folder into itself or its own subfolder |
| **Restore validates the backup** | Restoring a file that isn't valid bookmarks JSON |

## Interaction with browser sync

If Chrome Sync or Brave Sync is on, the cleaned file is treated like edits you made in the browser: removed duplicates are removed on your other devices too. GUIDs are preserved, so sync recognizes the remaining bookmarks as the same ones. If duplicates reappear after cleaning, another device probably still had them and synced them back; run `dedupe` again after sync settles.

## What the tool never touches

History, passwords, cookies, extensions, settings, and Chrome's own `Bookmarks.bak`. It only changes the `Bookmarks` files of the profiles it lists before starting. Its only network use is one request to GitHub for the latest release, to offer updates; your bookmarks never leave your Mac.
