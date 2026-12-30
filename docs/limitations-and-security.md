# Limitations and security

## Limits

- The thin line between splits, and the title strip above each pane, are drawn by iTerm2.
- A program that picks its colours once at startup, such as an editor, keeps them until it is
  restarted or told to change.
- In light skins, programs that print plain white text are hard to read.
- Resizing can leave broken copies of a multi-line prompt on screen. `clear` removes them.
- Control-Option-L, Control-Option-Z and Control-Option-S do not reach programs in iTerm2 while the
  helper runs. `panes stop` frees them.
- It does not work with iTerm2's option to load settings from a custom folder or URL, which would undo
  the margins and the theme. `panes install` stops if that option is on.
- The menu entries and the start script go to iTerm2's standard scripts folder. With a custom scripts
  folder they do not appear or run; use the `panes` commands and `panes start`.
- If the Mac restarts between `panes uninstall` and quitting iTerm2, run `panes uninstall` again.
- iTerm2's Claude toolbar names its panes "Chat", and the helper replaces that name with the title the
  program sent. A pane that you name "Chat" yourself is renamed too.
- It was tested on one Mac, with iTerm2 3.7.10 and 3.7.11. On 3.7.11 these were tried: starting with
  iTerm2, changing the skin, and splitting, resizing and closing panes. The rest was not, including
  the shortcuts, `panes install` and `panes uninstall`.

## What it changes

`panes install` changes six iTerm2 settings, which apply to every profile: the side margins, the
top and bottom margins, one background image per pane, whether full-screen programs colour the
margins (off), the width of the dividers (5 points) and the theme (Automatic). It saves the old
values first, and `panes uninstall` puts them back. With `--default` it also changes the default
profile. If your old default profile was deleted in the meantime, `panes uninstall` makes another of
your profiles the default.

After that they are yours to change: the helper does not set them again, but another `panes install`
does. These settings are written only while iTerm2 is closed. iTerm2 3.7.10 crashed when they changed
with about 30 panes open, and that ended the programs running in them.

It writes to these places and no others:

| Place | What |
| --- | --- |
| `~/Library/Application Support/iTerm2/DynamicProfiles/raised-panes.json` | The profile |
| `~/Library/Application Support/iTerm2/Scripts/AutoLaunch.scpt` | Starts the helper, unless you have a script there |
| `~/Library/Application Support/iTerm2/Scripts/Raised Panes/` | The entries in the Scripts menu |
| `~/Library/Application Support/raised-panes/` | Your old settings, the chosen skin and the helper's log |
| `~/Library/Caches/raised-panes/` | The card images |
| iTerm2's own preferences | The six settings and the default profile |

`panes uninstall` removes the start script and the menu entries at once and the other files when iTerm2 quits.

## What the helper can see

The helper uses iTerm2's Python API. A program allowed to use that API can read and control every
pane, so turn it on only if you accept that for the programs you run.

- **Keys.** iTerm2 sends the helper every key pressed in it, including passwords typed at a prompt.
  The helper compares each one with its three shortcuts, and stores and sends none of them.
- **Panes.** It reads each pane's size, profile, title and terminal device. It does not read the
  text on screen.
- **Network.** It connects to iTerm2 on the same Mac and to nothing else.
