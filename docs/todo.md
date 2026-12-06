# To-do

Prioritized work list. Feature IDs (`F-…`) refer to [features.md](features.md). Task IDs (`T-…`) are stable; reference them in commits and plans.

_Last updated: 2026-12-05._

## Now: finish verifying v0.2.0

v0.2.0 is released (plan [`chromium/plans/2026-12-04-stabilization.md`](../chromium/plans/2026-12-04-stabilization.md)). Left: the checks that need a closed browser on a real Mac.

- [x] **T-001** Run the full check suite on the branch: `pytest`, `ruff`, `mypy`, `bash -n` on the three scripts (see [development.md](development.md#checks)).
- [ ] **T-002** Run the install test locally on macOS (`uv run pytest tests/test_install.py`).
- [ ] **T-003** Manual verification on a real **Brave** profile (browser closed):
  - [ ] `scan` prints **Checksum verified** (confirms the checksum algorithm, F-202)
  - [ ] `dedupe --dry-run` lists changes and writes nothing
  - [ ] `dedupe`, then start Brave: bookmarks load, IDs not renumbered, no duplicates come back via sync
  - [ ] `restore` brings back the previous file
- [ ] **T-004** Repeat T-003 on **Chrome** (and Chromium if installed). Done 2026-12-05 on a copy of a real Chrome file: checksum verified, dry-run writes nothing, `dedupe --auto` loses no bookmarks, `restore` is byte-exact. Left: `dedupe` on the live profile, then start Chrome.
- [x] **T-005** Open the PR `stabilize-chromium` → `main`; CI green on Ubuntu and macOS.
- [x] **T-006** After merge: tag `v0.2.0`, compute the tarball SHA-256, publish release notes from [CHANGELOG.md](../CHANGELOG.md) including the SHA-256 and the **old install URL no longer works** notice.
- [x] **T-007** Update the version-pinned examples in the docs if the tag isn't `v0.2.0`.

## Next: v0.2.x polish

- [x] **T-101** Add `--version` (F-212) (2026-12-05).
- [ ] **T-102** Backup retention: `restore --prune --keep N` (F-211).
- [ ] **T-103** Run the unit tests on macOS in CI (the supported platform), not only the install test; add a Python 3.10 / 3.13 matrix. Keep the Ubuntu job as a cheap portability check.
- [ ] **T-105** Check running-browser detection against macOS helper processes (e.g. a browser that's quit but still has a helper running).
- [ ] **T-106** Tidy `pyproject.toml`: drop the duplicate `[project.optional-dependencies] dev` (the `[dependency-groups]` one is what `uv` uses). (The `__init__.py` docstring is fixed.)
- [x] **T-107** One options table, in [user-guide.md](user-guide.md); `chromium/README.md` now just points to the root docs (2026-12-05).
- [ ] **T-108** Add Edge / Vivaldi / Opera macOS paths and process names (F-110), with tests.
- [x] **T-109** Rename `clean` to `dedupe`; every browser and profile by default with a confirmation and summary; `--yes` (F-214) (2026-12-05).
- [ ] **T-111** Release v0.3.0: published automatically when the release-on-merge workflow reaches `main`. Then update once by hand from v0.2.0 and check `bookmark-organizer --version`.
- [ ] **T-112** Turn on "Automatically delete head branches" in the GitHub repository settings, so merged branches are removed without anyone running a command.
- [x] **T-110** Profiles in `sync`: same rule as `dedupe`, `--profile` needed when a browser has several (F-407) (2026-12-05).

## Later: v0.3+ multi-browser and sync

- [ ] **T-201** Write a plan for the browser-neutral model and adapter interface (F-300); decide the repository layout question in [design.md](design.md#open-questions).
- [ ] **T-202** Refactor the Chromium code into the first adapter with no behaviour change (all existing tests still pass).
- [ ] **T-301** Spike: DuckDuckGo bookmark storage on macOS — where, what format, is it safe to edit (F-303).
- [ ] **T-302** Spike: Safari `Bookmarks.plist` read/write round-trip, Full Disk Access, iCloud behaviour (F-302).
- [ ] **T-303** Spike: Firefox `places.sqlite` read/write round-trip, locking, Firefox Sync fields (F-301).
- [ ] **T-304** Implement Firefox adapter (F-301).
- [ ] **T-305** Implement Safari adapter (F-302).
- [ ] **T-306** Implement DuckDuckGo adapter or HTML import/export fallback (F-303, F-304).
- [ ] **T-401** Sync for Brave, Chrome, Chromium: `sync --from A` (mirror onto every other browser, F-401), then `sync` (combine, F-402), each with dry-run plans and a confirmation (F-405, F-406), and the `--profile` rule from `dedupe` (F-407). These browsers share one file format, so this doesn't have to wait for the adapter refactor.
- [ ] **T-402** Sync: snapshot-based two-way sync and conflict handling (F-403, F-404).
- [ ] **T-601** Sorting (F-601): design the sort keys and scope, then build with dry-run and backups.
- [ ] **T-602** Dead links (F-602): opt-in network check, rate-limited, report first; then remove or move to a folder.

## Deferred: Linux and Windows

Not planned for now. The per-OS path and process tables stay in the code with their tests (see [design.md](design.md#platform-support)); pick these up when there's a need.

- [ ] **T-801** Linux: manual verification on a real Brave/Chrome profile; Flatpak/Snap profile paths and process names (F-507).
- [ ] **T-802** Windows: run the test suite on `windows-latest`; verify `tasklist` detection and `%LOCALAPPDATA%` paths (F-504).
- [ ] **T-803** Windows: PowerShell `install.ps1` / `update.ps1` / `uninstall.ps1` pinned to `uv.lock` (F-504).
- [ ] **T-804** Restore Linux/Windows sections in the install, update, uninstall and how-it-works docs once supported.

## Housekeeping

- [ ] **T-901** Keep [features.md](features.md), this file and [CHANGELOG.md](../CHANGELOG.md) updated with every merged PR.
- [ ] **T-902** Revisit `x/` (F-501): define scope or remove the placeholder.

## Done

- [x] Stabilization code work: data-safety fixes, matching and path improvements, `chromium/` restructure, 70 tests, ruff/mypy clean (2026-12-04)
- [x] User guide, `uv.lock` pinning, v0.2.0 version bump (2026-12-04)
- [x] Conformance and lint/type debt, CI pinned to SHAs (2026-07-28)
- [x] `--output`, backups, browser auto-detection, install regression test (2026-07-28)
- [x] Project documentation set in `docs/` (2026-12-05)
