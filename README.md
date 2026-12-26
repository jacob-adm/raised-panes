# raised-panes

**Rounded, raised panes for iTerm2.** Light, dark, or both at once.

<p align="center"><a href="https://github.com/jacob-adm/raised-panes/releases/latest/download/raised-panes-demo.mp4"><img src="https://raw.githubusercontent.com/jacob-adm/raised-panes/main/docs/demo.webp" width="100%" alt="A terminal tab is split into four raised cards, which then change between the light, dark, othello and inverse skins"></a></p>

<p align="center"><a href="https://github.com/jacob-adm/raised-panes/releases/latest/download/raised-panes-demo.mp4"><b>Watch the full demo</b></a> (85 seconds)</p>

[![Release](https://img.shields.io/github/v/release/jacob-adm/raised-panes?style=flat-square&color=0F6378&label=release)](https://github.com/jacob-adm/raised-panes/releases/latest) [![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https://raw.githubusercontent.com/jacob-adm/raised-panes/main/pyproject.toml&style=flat-square&color=0F6378&label=python)](https://github.com/jacob-adm/raised-panes/blob/main/pyproject.toml) [![Licence](https://img.shields.io/github/license/jacob-adm/raised-panes?style=flat-square&color=0F6378&label=licence)](https://github.com/jacob-adm/raised-panes#license)

## Before and after

<table>
<tr><th width="50%">iTerm2 as it comes, tabs on the left</th><th width="50%">With raised-panes</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/jacob-adm/raised-panes/main/docs/screenshots/before.png" alt="Four flat panes separated by thin lines"></td>
<td><img src="https://raw.githubusercontent.com/jacob-adm/raised-panes/main/docs/screenshots/othello.png" alt="The same four panes as raised cards, dark and light alternating"></td>
</tr>
</table>

## Pick a skin

<table>
<tr>
<td width="50%"><img src="https://raw.githubusercontent.com/jacob-adm/raised-panes/main/docs/screenshots/dark.png" alt="Four dark cards on a dark frame"><br><code>panes dark</code></td>
<td width="50%"><img src="https://raw.githubusercontent.com/jacob-adm/raised-panes/main/docs/screenshots/light.png" alt="Four light cards on a light frame"><br><code>panes light</code></td>
</tr>
<tr>
<td><img src="https://raw.githubusercontent.com/jacob-adm/raised-panes/main/docs/screenshots/othello.png" alt="Dark and light cards alternating on a light frame"><br><code>panes othello</code></td>
<td><img src="https://raw.githubusercontent.com/jacob-adm/raised-panes/main/docs/screenshots/inverse.png" alt="Light and dark cards alternating on a dark frame"><br><code>panes inverse</code></td>
</tr>
</table>

The fifth skin, `panes system`, is the default: light or dark, whichever macOS uses. One command,
shortcut or menu entry changes every open pane, and macOS stays as it is.

The title bar and the tab list are iTerm2's own and follow macOS. The `panes light` picture was taken
with macOS in light mode, the other three in dark mode.

## Install

You need a Mac with iTerm2, Python 3.10 or later and [pipx](https://pipx.pypa.io). Turn on
**Settings > General > Magic > Enable Python API** in iTerm2, then run:

```sh
git clone https://github.com/jacob-adm/raised-panes
pipx install ./raised-panes
panes install --default
```

Quit iTerm2 and open it again. **Quitting ends whatever is running in it.** Then try it: split the tab
with Command-D and run `panes othello`.

`--default` makes it your default profile, and open panes of your old one get cards too. Without it,
you get a separate **Raised Panes** profile.

To catch its shortcuts, the helper is sent every key pressed in iTerm2. It acts on its three
shortcuts, and stores and sends nothing. See
[Limitations and security](https://github.com/jacob-adm/raised-panes/blob/main/docs/limitations-and-security.md).

### Remove it

`panes uninstall` puts your settings back and removes everything. Quit iTerm2 to finish, then run
`pipx uninstall raised-panes` from another terminal.

## Commands

| Command | Shortcut | What it does |
| --- | --- | --- |
| `panes system` | Control-Option-S | Follows macOS. This is the default. |
| `panes toggle` | Control-Option-L | Switches between light and dark. |
| `panes light`, `panes dark` | | Always light, always dark. |
| `panes othello`, `panes inverse` | Control-Option-Z switches between them | Neighbouring panes alternate. Othello starts with a dark card on a light frame, inverse with a light card on a dark frame. |
| `panes`, `panes status` | | Shows the skin and whether the helper runs. |
| `panes start`, `panes stop` | | Starts or stops the helper. |

The five skins are also in iTerm2's menu bar, under **Scripts > Raised Panes**.

The chosen skin is kept when iTerm2 restarts.

## How it works

iTerm2 has no setting for rounded panes, but it can show a background image in each pane. A small
helper draws a card at the exact size of each pane and sets it as that image.

1. `panes install` adds a profile based on your current default, so your font and keys stay. It
   changes six iTerm2 settings and saves the old values first: wider side margins, wider top and
   bottom margins, one background image per pane, no program colours in the margins, 5-point dividers
   that are easy to grab, and the Automatic theme, whose title bar you can drag and double-click.
   These six apply to every profile. They change while iTerm2 is closed, because iTerm2 3.7.10 crashed when the margins and the theme
   changed with about 30 panes open.
2. The helper draws again when you split, resize, change the skin or switch macOS between light and
   dark.
3. The helper starts with iTerm2 through `Scripts/AutoLaunch.scpt` and ends when iTerm2 quits. If
   you already have a script there, it is left alone and you run `panes start` yourself.
4. iTerm2's Claude toolbar names its panes "Chat". The helper puts back the title the program sent.

## Documentation

- [Limitations and security](https://github.com/jacob-adm/raised-panes/blob/main/docs/limitations-and-security.md): what it changes, what the helper can see, and
  the known limits.
- [Contributing](https://github.com/jacob-adm/raised-panes/blob/main/CONTRIBUTING.md): running the tests and contributing a change.
- [Reporting a vulnerability](https://github.com/jacob-adm/raised-panes/blob/main/SECURITY.md)

## License

Apache License 2.0; see [LICENSE](https://github.com/jacob-adm/raised-panes/blob/main/LICENSE).
