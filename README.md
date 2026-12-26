# raised-panes

[![Release](https://img.shields.io/github/v/release/jacob-adm/raised-panes?style=flat-square&color=0F6378&label=release)](https://github.com/jacob-adm/raised-panes/releases/latest) [![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https://raw.githubusercontent.com/jacob-adm/raised-panes/main/pyproject.toml&style=flat-square&color=0F6378&label=python)](https://github.com/jacob-adm/raised-panes/blob/main/pyproject.toml) [![Licence](https://img.shields.io/github/license/jacob-adm/raised-panes?style=flat-square&color=0F6378&label=licence)](https://github.com/jacob-adm/raised-panes#license)

raised-panes gives every iTerm2 pane a rounded, raised card, in light, dark and mixed skins. One
command or shortcut changes the skin of all open panes, without changing macOS.

<p align="center"><a href="https://github.com/jacob-adm/raised-panes/releases/latest/download/raised-panes-demo.mp4"><img src="https://raw.githubusercontent.com/jacob-adm/raised-panes/main/docs/demo.webp" width="820" alt="A terminal tab is split into four raised cards, which then change between the light, dark, othello and inverse skins"></a></p>

[Watch the full demo](https://github.com/jacob-adm/raised-panes/releases/latest/download/raised-panes-demo.mp4) (85 seconds): every skin, the menu, resizing, and two coding agents
working side by side.

iTerm2 separates split panes with a thin line and has no setting for rounded panes. raised-panes
draws a card at the exact size of each pane and sets it as that pane's background image. A small
helper draws it again when you split, resize or change the skin.

## Example output

One iTerm2 tab with four splits, in each skin. `panes system`, the default, uses the dark or the
light skin to match macOS.

`panes dark`:

<p align="center"><img src="https://raw.githubusercontent.com/jacob-adm/raised-panes/main/docs/screenshots/dark.png" width="820" alt="Four dark panes on a dark frame"></p>

`panes light`:

<p align="center"><img src="https://raw.githubusercontent.com/jacob-adm/raised-panes/main/docs/screenshots/light.png" width="820" alt="Four light panes on a light frame"></p>

`panes othello`, where neighbouring panes alternate:

<p align="center"><img src="https://raw.githubusercontent.com/jacob-adm/raised-panes/main/docs/screenshots/othello.png" width="820" alt="Dark and light panes alternating on a light frame"></p>

`panes inverse`, with every card swapped:

<p align="center"><img src="https://raw.githubusercontent.com/jacob-adm/raised-panes/main/docs/screenshots/inverse.png" width="820" alt="Light and dark panes alternating on a dark frame"></p>

## Requirements

- macOS and iTerm2. Tested with iTerm2 3.7.10.
- Python 3.10 or later.
- iTerm2's Python API, turned on in **Settings > General > Magic > Enable Python API**.

## Install

With [pipx](https://pipx.pypa.io), from a clone:

```sh
git clone https://github.com/jacob-adm/raised-panes
pipx install ./raised-panes
panes install --default
```

Then quit iTerm2 and open it again. Quitting ends whatever is running in it. The margins, the dividers and the theme change while it is
closed, because iTerm2 3.7.10 crashed when the margins and the theme changed with about 30 panes open.

`panes install` without `--default` adds a **Raised Panes** profile and leaves your default
profile as it is. With `--default`, new tabs use it, and open panes that came from your old
default profile get cards too.

To remove everything and put your settings back:

```sh
panes uninstall
```

Quit iTerm2, wait a second, then run `pipx uninstall raised-panes` from another terminal.

## How it works

iTerm2 has no setting for rounded panes, but it can show a background image in each pane.

1. `panes install` adds a profile based on your current default, so your font and keys stay. It
   changes six iTerm2 settings and saves the old values first: wider side margins, wider top and
   bottom margins, one background image per pane, no program colours in the margins, 5-point dividers
   that are easy to grab, and the Automatic theme, whose title bar you can drag and double-click.
   These six apply to every profile.
2. A helper draws a card at the exact size of each pane and sets it as that pane's background. It
   draws again when you split, resize, change the skin or switch macOS between light and dark.
3. The helper starts with iTerm2 through `Scripts/AutoLaunch.scpt` and ends when iTerm2 quits. If
   you already have a script there, it is left alone and you run `panes start` yourself.
4. iTerm2's Claude toolbar names its panes "Chat". The helper puts back the title the program sent.

To catch its shortcuts, the helper is sent every key pressed in iTerm2. It acts on the three
shortcuts below, and stores and sends nothing. See
[Limitations and security](https://github.com/jacob-adm/raised-panes/blob/main/docs/limitations-and-security.md).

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

`panes install` and `panes uninstall` are described under [Install](https://github.com/jacob-adm/raised-panes#install).

## Quick start

```sh
panes install --default   # then quit and reopen iTerm2
panes othello
```

Split the tab with Command-D, then press Control-Option-Z to see the inverse.

## Documentation

- [Limitations and security](https://github.com/jacob-adm/raised-panes/blob/main/docs/limitations-and-security.md): what it changes, what the helper can see, and
  the known limits.
- [Contributing](https://github.com/jacob-adm/raised-panes/blob/main/CONTRIBUTING.md): running the tests and contributing a change.
- [Reporting a vulnerability](https://github.com/jacob-adm/raised-panes/blob/main/SECURITY.md)

## License

Apache License 2.0; see [LICENSE](https://github.com/jacob-adm/raised-panes/blob/main/LICENSE).
