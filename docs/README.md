# bookmark-organizer documentation

`bookmark-organizer` is a set of tools for organizing browser bookmarks: finding and removing duplicate bookmarks and folders, and (planned) keeping several browsers' bookmarks in sync.

Today the working tool is the **Chromium CLI** (source in [`chromium/`](../chromium/)) (Brave, Chrome, Chromium) on **macOS**. Firefox, Safari, DuckDuckGo and cross-browser sync are planned. Linux and Windows are deferred.

## Start here

| If you want to… | Read |
|---|---|
| Install the tool | [install.md](install.md) |
| Update to a newer version | [update.md](update.md) |
| Remove the tool | [uninstall.md](uninstall.md) |
| Use it: a safe first run, every option, choosing the browser | [user-guide.md](user-guide.md) |
| Understand what it does to your bookmarks | [how-it-works.md](how-it-works.md) |
| Know why the browser must be quit first | [why-close-the-browser.md](why-close-the-browser.md) |
| Understand the overall design and where it's heading | [design.md](design.md) |
| See what's done, in progress and planned | [features.md](features.md) |
| Pick up the next piece of work | [todo.md](todo.md) |
| Work on the code | [development.md](development.md) |
| See what changed between versions | [CHANGELOG.md](../CHANGELOG.md) |

## Document map

```
README.md                      Project overview
CHANGELOG.md                   Release history
docs/
├── README.md                  This index
├── user-guide.md              Using the tool: first run, options, browsers, backups, troubleshooting
├── design.md                  High-level design: goals, architecture today, target architecture, decisions
├── how-it-works.md            Duplicate detection, dedupe pipeline, data preservation, safety
├── why-close-the-browser.md   Why dedupe/restore need the browser quit; detection, sync, alternatives
├── install.md                 Install (macOS)
├── update.md                  Update and roll back
├── uninstall.md               Uninstall, what's kept
├── features.md                Feature tracking and browser support matrix
├── todo.md                    Prioritized to-do list
├── development.md             Dev setup, tests, CI, release process, conventions
└── architecture.md            Module-level architecture of the Chromium CLI
chromium/                      Source, tests and installers of the Chromium CLI
├── README.md                  Developer pointer to these docs
└── plans/                     Implementation plans (completed plans in plans/archive/)
x/README.md                    X (Twitter) bookmark organizer (placeholder)
```

## Keeping these docs current

- When a feature ships, move it to ✅ in [features.md](features.md), tick it in [todo.md](todo.md) and add a line to [CHANGELOG.md](../CHANGELOG.md).
- When a design decision is made, add a row to the decision log in [design.md](design.md#decision-log).
- Command-line options are documented in one place, the [user guide](user-guide.md#everyday-use). The root [README](../README.md) shows only the main commands; update it if those change.
