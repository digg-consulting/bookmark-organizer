# Why the browser must be closed

`bookmark-organizer` changes the file where a browser stores its bookmarks. That only works if the browser isn't running, because a running browser doesn't treat that file as the source of truth. This page explains why, what the tool does to protect you, and what that means for future browsers and sync.

## Short version

- The browser **loads** the bookmarks file once at startup and works from a copy **in memory**.
- It **writes** that copy back to the file a few seconds after every bookmark change, and again when it quits.
- It **doesn't watch** the file for outside changes.

So if the file is edited while the browser runs, the browser doesn't see the edit, then overwrites it with its old copy. With the browser quit, nothing holds an old copy: the next launch loads the cleaned file.

## How a Chromium browser holds bookmarks

Brave, Chrome and Chromium share the same bookmark code:

1. **At startup** the browser reads `<profile>/Bookmarks` (JSON), checks its `checksum`, and builds its in-memory bookmark model. If the checksum doesn't match, it renumbers every bookmark ID at this point.
2. **While running**, everything uses the in-memory model: the bookmarks bar, the bookmark manager, the address bar suggestions, extensions, and **sync**.
3. **After each change** (adding, moving, renaming, or sync bringing in a change) it schedules a save, and a few seconds later rewrites the whole file from memory.
4. **When quitting** it saves once more.

The file is the browser's *save file*, not a shared database. Nothing tells the browser to re-read it.

## What goes wrong if you edit while it's running

```mermaid
sequenceDiagram
    participant B as Browser (in memory)
    participant F as Bookmarks file
    participant T as bookmark-organizer
    participant S as Sync server

    B->>F: load at startup (with duplicates)
    T->>F: dedupe: write file without duplicates
    Note over B: still shows the duplicates
    B->>S: sync uses the in-memory copy
    B->>F: next save (any change, or quit):<br/>overwrites with duplicates
    Note over F: cleanup lost
```

| Problem | What you'd see |
|---|---|
| **The browser doesn't notice** | The duplicates are still on the bookmarks bar and in the bookmark manager after `dedupe` reports success. |
| **The browser overwrites the file** | Any bookmark change (even one arriving from sync) or quitting writes the old copy back. The cleanup silently disappears, often minutes later. |
| **Sync spreads the old version** | Chrome Sync and Brave Sync send the in-memory model, so other devices keep getting the duplicates. |
| **Changes can be mixed** | If you added a bookmark in the browser between the tool reading and writing the file, one of the two changes is lost. |

## What the tool does about it

Before **writing** to a file that sits inside a browser profile, the tool checks whether that browser is running and stops if it is:

```
Brave is running. Quit it first; nothing was changed. A running browser keeps bookmarks in memory
and overwrites the file on exit. Use --output to write a copy instead, or --allow-running to override.
```

| Command | Needs the browser closed? | Why |
|---|---|---|
| `scan` | No | Read-only. It may miss a change made in the last few seconds that the browser hasn't saved yet. |
| `dedupe --dry-run` | No | Writes nothing. |
| `dedupe --output FILE` | No (unless `FILE` is inside a profile of a running browser) | The browser's own file isn't touched. |
| `dedupe` | **Yes**, every browser it will change | Replaces each browser's file. All are checked before anything is written, so one open browser stops the whole run. Use `--browser` to leave an open browser out. |
| `restore` | **Yes** | Replaces the browser's file. |

The check only applies to files inside a known browser profile. A copied `Bookmarks` file elsewhere (e.g. `~/Desktop/Bookmarks`) can always be cleaned.

### How "running" is detected

On macOS the tool runs `pgrep -x` for the browser's app process name:

| Browser | Process name |
|---|---|
| Brave | `Brave Browser` |
| Chrome | `Google Chrome` |
| Chromium | `Chromium` |

Limits of this check:

- **Closing the window isn't quitting.** On macOS the app keeps running with no windows. Use **Cmd+Q** (or right-click the Dock icon → Quit), then wait a few seconds for the final save.
- **Background mode.** Some extensions or settings keep the browser running in the background after its windows close. That still counts as running.
- **Name-based.** Beta, Dev, Canary and Nightly builds use different names and profile folders and aren't detected or supported. A renamed app isn't detected either.
- **If `pgrep` isn't available**, the tool can't tell and assumes the browser is not running.
- **Helper processes** that linger after quitting aren't checked (see T-105 in [todo.md](todo.md)).

### `--allow-running`

Skips the check. Only use it when you're sure the detection is wrong, for example the browser is definitely quit but a same-named process is still listed. On a profile the browser really has open, the changes will almost certainly be lost.

## Sync

Once the browser is quit and the file is cleaned, the next launch loads the cleaned file as the truth, and Chrome Sync or Brave Sync treat the removals and merges like edits you made in the browser. They spread to your other devices.

If another device still has the duplicates and syncs them back before your change reaches it, they can reappear. Running `dedupe` once more after sync settles fixes that. GUIDs are preserved, so sync recognizes the remaining bookmarks as the same ones.

## Other browsers (planned)

The same constraint applies to every planned browser, which is why `is_running()` is a required part of the adapter interface in [design.md](design.md#browser-adapter-interface).

| Browser | Behaviour while running |
|---|---|
| Firefox | Keeps `places.sqlite` open and holds a profile lock (`.parentlock` on macOS). Outside writes are blocked or can corrupt the database. Must be closed. |
| Safari | Keeps bookmarks in memory like Chromium and syncs with iCloud Bookmarks, which can overwrite local edits. Must be closed; iCloud needs extra care. |
| DuckDuckGo | Not yet investigated (T-301). Assume it must be closed. |

Cross-browser sync makes this stricter: **every browser involved must be closed** for the run.

## Alternatives considered

| Approach | Pros | Cons | Status |
|---|---|---|---|
| **Closed-browser CLI** (current) | One tool for all browsers; works on files; easy to back up and restore; no browser store review | You must quit the browser | ✅ Chosen |
| **Browser extension** using the browser's bookmarks API | Edits the live model, so no quitting; changes go through the browser's own sync; can run continuously | One extension per browser family; Safari needs a native app extension; store reviews; a different product to build and maintain | 💡 Possible later, mainly for sync (see [design.md](design.md#open-questions)) |
| **Kill and restart the browser automatically** | No manual step | Can lose open tabs and unsaved work; surprising and risky | ❌ Rejected |
| **Edit the file, then trust the browser to reload it** | — | Browsers don't reload it | ❌ Not possible |

## See also

- [how-it-works.md](how-it-works.md): the full `dedupe` pipeline and other safety mechanisms
- [design.md](design.md#design-principles): design principle 4, "Never fight the browser"
- [User guide: first run](user-guide.md#first-run-a-safe-walkthrough)
