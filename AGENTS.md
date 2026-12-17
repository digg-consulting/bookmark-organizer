<!-- BEGIN:digg-org-rules -->
<!-- Copied from digg-consulting/ORG-RULES.md by sync-org-rules.sh. Edit the master, not this block. -->

## Org rules (digg-consulting)

These rules apply to every repository in github.com/digg-consulting. This repo's own rules follow in the next section; where they conflict, the repo's rules win.

- **Git identity:** commit as David Gadoury <gadouryd@gmail.com>. Commit messages list only the human author: no `Co-authored-by` or other trailers for Claude, Cursor, Kilo or any AI tool.
- **Remotes:** `origin` is `git@github.com:digg-consulting/<repo>.git`; the default branch is `main`.
- **Pushing:** pushing through Claude's GitHub integration is fine. Never force-push, rewrite pushed history or delete remote branches without asking first.
- **Before every commit:** run `git status` and read what is staged. Never commit secrets (`.env`, API keys, tokens, private keys) or customer data (call transcripts, participant lists, client billing data).
- **Tests:** run the repo's tests before committing code changes; the commands are in the repo section below.
- **Handoffs:** handoff notes go in `docs/handoffs/handoff-<topic>-<YYYY-MM-DD>.md` and are committed.
- **Agent config:** project rules live in `AGENTS.md` (this file); `CLAUDE.md` only imports it. Don't add rules to `.cursor/`, `.kilo/rules/` or `.kilocode/rules/`. Commit `.claude/settings.json`; keep `.claude/settings.local.json` and `CLAUDE.local.md` gitignored.
- **Config and cache paths:** tools follow XDG under the `digg/<tool>` namespace: `~/.config/digg/<tool>/`, `~/.cache/digg/<tool>/`.

<!-- END:digg-org-rules -->

## This repo: bookmark-organizer

Finds and removes duplicate browser bookmarks and folders. The Chromium tool (Brave, Chrome, Chromium on macOS) lives in `chromium/` as a uv project; Firefox, Safari and cross-browser sync are planned.

- **Setup:** `cd chromium && uv sync`
- **Tests:** `uv run pytest tests/ -v --deselect tests/test_install.py` (installer end-to-end: `uv run pytest tests/test_install.py -v`)
- **Checks:** `uv run ruff check src/ tests/` and `uv run mypy src/ tests/`
- **Docs:** `docs/` (start with `development.md`, `architecture.md`, `why-close-the-browser.md`). Update `CHANGELOG.md` with user-visible changes.
- Never run the tool against your real browser profiles while testing; use the test fixtures. Writes must stay atomic and keep backups.
