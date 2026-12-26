"""Where raised-panes keeps its files, and the skin that is chosen."""
import fcntl
import json
import os
import plistlib
import subprocess
from pathlib import Path

from raised_panes.skins import SKINS

GUID = "raised-panes"
PROFILE = "Raised Panes"
HOME = Path.home() / "Library/Application Support/raised-panes"
CACHE = Path.home() / "Library/Caches/raised-panes"
ITERM = Path.home() / "Library/Application Support/iTerm2"
DYNAMIC = ITERM / "DynamicProfiles/raised-panes.json"
AUTOLAUNCH = ITERM / "Scripts/AutoLaunch.scpt"
MENU = ITERM / "Scripts/Raised Panes"  # iTerm2 shows this folder in its Scripts menu
PREVIOUS = HOME / "previous.json"
START = HOME / "start.sh"
LOG = HOME / "helper.log"
LOCK = HOME / "helper.lock"
SETTLED = HOME / "settled"  # there once the settings were changed; after that they are the user's to change
LEAVING = HOME / "uninstalling"  # there from `panes uninstall` until iTerm2 quits
DOMAIN = "com.googlecode.iterm2"
SETTINGS = {"TerminalMargin": 22, "TerminalVMargin": 20, "PerPaneBackgroundImage": True,
            "ExtendBackgroundColorIntoMargins": False,  # full-screen programs would paint over the card's edge
            "TabStyleWithAutomaticOption": 4,  # Automatic: a title bar to drag and double-click
            "SplitPaneDividerWidth": 5}  # points, the most iTerm2 allows; its own line is too thin to grab


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text)
    os.replace(temporary, path)


def skin():
    try:
        value = (HOME / "skin").read_text().strip()
    except OSError:
        return "system"
    return value if value in SKINS else "system"


def choose(value):
    if value not in SKINS:
        raise ValueError(value)
    write(HOME / "skin", value + "\n")


def system_theme():
    r = subprocess.run(["defaults", "read", "-g", "AppleInterfaceStyle"], capture_output=True, text=True)
    return "dark" if r.stdout.strip() == "Dark" else "light"


def previous():
    try:
        return json.loads(PREVIOUS.read_text())
    except OSError:
        return None


def guids():
    """Profiles whose panes get cards. With `install --default`, panes of the old default too."""
    old = previous() or {}
    return {GUID, old["default"], *old.get("earlier", [])} if old.get("everywhere") else {GUID}


def is_ours(profile):
    return not guids().isdisjoint((profile.guid, profile.original_guid))


def hold_lock():
    """Take the helper's lock and record its process id; None if a helper already runs."""
    HOME.mkdir(parents=True, exist_ok=True)
    lock = open(LOCK, "a+")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        lock.close()
        return None
    lock.truncate(0)
    lock.write(str(os.getpid()))
    lock.flush()
    return lock


def helper_pid():
    """The running helper's process id, or None. A leftover file without a lock does not count."""
    try:
        with open(LOCK) as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except OSError:
                return int(lock.read() or 0) or None
    except FileNotFoundError:
        pass
    return None


def iterm_pid():
    r = subprocess.run(["ps", "-xo", "pid=,comm="], capture_output=True, text=True)  # this user's only
    for line in r.stdout.splitlines():
        pid, _, command = line.strip().partition(" ")
        if command.endswith("/MacOS/iTerm2"):
            return int(pid)
    return None


def read_settings():
    """The current values of the settings raised-panes changes; None where iTerm2's own default applies."""
    r = subprocess.run(["defaults", "export", DOMAIN, "-"], capture_output=True, check=True)
    values = plistlib.loads(r.stdout)
    return {key: values.get(key) for key in SETTINGS}


def write_commands(values, now):
    """The `defaults` commands that turn `now` into `values`."""
    commands = []
    for key, value in values.items():
        if value == now[key]:
            continue
        if value is None:
            commands.append(["defaults", "delete", DOMAIN, key])
        elif isinstance(value, bool):
            commands.append(["defaults", "write", DOMAIN, key, "-bool", str(value).lower()])
        else:
            kind = "-float" if isinstance(value, float) else "-int"
            commands.append(["defaults", "write", DOMAIN, key, kind, str(value)])
    return commands
