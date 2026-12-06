# Uninstall

## Uninstall with the script

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/main/chromium/uninstall.sh | bash
```

To be asked whether to remove the config folder too, run it from a terminal instead of a pipe:

```bash
curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/main/chromium/uninstall.sh -o /tmp/uninstall.sh
bash /tmp/uninstall.sh
```

## What is removed and what is kept

| Removed | Kept |
|---|---|
| The `bookmark-organizer` command (`~/.local/bin/bookmark-organizer`) | Your browser bookmarks |
| The uv tool environment | Every `Bookmarks.<date>-<time>.bak` backup in your browser profile folders |
| The source copy (`~/.local/share/digg/bookmark-organizer/`) | `uv` itself and its download cache |
| The cache folder (`~/.cache/digg/bookmark-organizer/`) | The config folder (`~/.config/digg/bookmark-organizer/`), unless you answer yes |

Your bookmarks stay exactly as the last `dedupe` or `restore` left them. If you want to undo a dedupe, run `bookmark-organizer restore` **before** uninstalling.

## Uninstall by hand

If the script isn't available:

```bash
uv tool uninstall bookmark-organizer
rm -f  ~/.local/bin/bookmark-organizer
rm -rf ~/.local/share/digg/bookmark-organizer
rm -rf ~/.cache/digg/bookmark-organizer
rm -rf ~/.config/digg/bookmark-organizer      # optional
```

If you set `XDG_DATA_HOME`, `XDG_CACHE_HOME` or `XDG_CONFIG_HOME`, use those folders instead. The `digg/` parent folders can be removed if they're empty.

## Remove the backups too (optional)

Backups are kept on purpose. To find them:

```bash
find ~/Library/Application\ Support/{BraveSoftware,Google,Chromium} -name 'Bookmarks.[0-9]*.bak' 2>/dev/null
```

Review the list, then delete what you no longer need. The pattern above skips Chrome's own `Bookmarks.bak`, which you should leave alone.
