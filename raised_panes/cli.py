"""The `panes` command."""
import argparse
import asyncio
import json
import os
import shlex
import subprocess
import sys
import time

from raised_panes import __version__, skins, state

IMAGE = "Background Image Location", "Background Image Mode", "Blend"
HELPER = "raised_panes.helper"
ABOUT = {"system": "follow macOS", "light": "always light", "dark": "always dark",
         "othello": "alternate, dark card first, on a light frame",
         "inverse": "alternate, light card first, on a dark frame"}


def start_script():
    return f"""#!/bin/bash
# Written by `panes install`. Tries again only while iTerm2 is still starting.
cd /
while [ $SECONDS -lt 30 ]; do
  ps -xo comm | grep -q '/MacOS/iTerm2$' || exit 0
  {shlex.quote(sys.executable)} -m {HELPER} >> {shlex.quote(str(state.LOG))} 2>&1
  case $? in 0|143) exit 0;; esac  # it ended, or `panes stop` ended it
  sleep 2
done
"""


def launch(command):
    """Start a program that outlives this one, in / so that Python imports nothing from the current folder."""
    subprocess.Popen(command, cwd="/", start_new_session=True, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def start():
    launch(["/bin/bash", str(state.START)])
    for _ in range(40):
        time.sleep(0.25)
        if state.helper_pid():
            return
    sys.exit(f"The helper did not start. See {state.LOG}")


def stop():
    if state.helper_pid():
        os.kill(state.helper_pid(), 15)
    for _ in range(20):
        if not state.helper_pid():
            return
        time.sleep(0.1)


def in_iterm(work):
    """Run `work(iterm2, connection)` in iTerm2."""
    r = subprocess.run(["defaults", "read", "com.googlecode.iterm2", "EnableAPIServer"], capture_output=True, text=True)
    if r.stdout.strip() != "1":
        sys.exit("Turn on iTerm2 > Settings > General > Magic > Enable Python API, then run this again.")
    import iterm2
    iterm2.run_until_complete(lambda connection: work(iterm2, connection))


async def find(iterm2, connection, guid):
    for _ in range(40):  # iTerm2 needs a moment to read a new profile file
        found = await iterm2.PartialProfile.async_query(connection, guids=[guid])
        if found:
            return found[0]
        await asyncio.sleep(0.25)
    raise SystemExit(f"iTerm2 has no profile {guid}")


def autolaunch_text():
    line = f"/bin/bash {shlex.quote(str(state.START))} > /dev/null 2>&1 &"
    return "do shell script " + json.dumps(line, ensure_ascii=False)


def menu_scripts():
    """The entries of the Scripts menu and what each one runs."""
    return {state.MENU / f"{name.capitalize()}.scpt":
            "do shell script " + json.dumps(f"cd /; {shlex.quote(sys.executable)} -m raised_panes.cli {name}"
                                            " > /dev/null 2>&1 &", ensure_ascii=False)
            for name in skins.SKINS}


def add_menu():
    state.MENU.mkdir(parents=True, exist_ok=True)
    for path, text in menu_scripts().items():
        subprocess.run(["osacompile", "-o", str(path), "-e", text], check=True)


def remove_menu():
    for path in menu_scripts():
        path.unlink(missing_ok=True)
    if state.MENU.exists() and not any(p.name != ".DS_Store" for p in state.MENU.iterdir()):
        (state.MENU / ".DS_Store").unlink(missing_ok=True)
        state.MENU.rmdir()


def autolaunch_is_ours():
    """True only for exactly the script `install` writes; one with anything else in it is the user's."""
    r = subprocess.run(["osadecompile", str(state.AUTOLAUNCH)], capture_output=True, text=True)
    return r.stdout.strip() == autolaunch_text()


def cancel_settle():
    subprocess.run(["pkill", "-U", str(os.getuid()), "-f", " -m raised_panes[.]settle (un)?install$"])


def settle(action):
    """Change iTerm2's settings when it quits."""
    cancel_settle()
    launch([sys.executable, "-m", "raised_panes.settle", action])


def custom_folder():
    r = subprocess.run(["defaults", "read", state.DOMAIN, "LoadPrefsFromCustomFolder"], capture_output=True, text=True)
    return r.stdout.strip() == "1"


def install(default):
    if custom_folder():
        sys.exit("iTerm2 loads its settings from a custom folder or URL, which would undo the margins and the theme.\n"
                 "Turn that off in Settings > General > Settings, then run this again.")

    async def work(iterm2, connection):
        old = state.previous()
        now = await iterm2.Profile.async_get_default(connection)
        if old is None:
            old = {"default": now.guid, "everywhere": False, "settings": state.read_settings()}
        old["settings"] = {**state.read_settings(), **old["settings"]}  # a newer version may change more of them
        if state.LEAVING.exists():
            old["everywhere"] = False  # a fresh start after an uninstall
        if now.guid not in (state.GUID, old["default"]):  # another default was chosen since the last install
            old["earlier"] = sorted({*old.get("earlier", []), old["default"]} - {now.guid})
            old["default"] = now.guid
        old["everywhere"] = old["everywhere"] or default
        state.write(state.PREVIOUS, json.dumps(old, indent=1))
        profile = {"Name": state.PROFILE, "Guid": state.GUID, "Dynamic Profile Parent GUID": old["default"],
                   **skins.colours()}
        state.write(state.HOME / "profile.json", json.dumps({"Profiles": [profile]}, indent=1))
        state.DYNAMIC.parent.mkdir(parents=True, exist_ok=True)
        os.replace(state.HOME / "profile.json", state.DYNAMIC)  # iTerm2 reads every file in that folder
        ours = await find(iterm2, connection, state.GUID)
        if default:
            await ours.async_make_default()
    stop()
    in_iterm(work)
    cancel_settle()  # an uninstall may be waiting for iTerm2 to quit; if the lines above failed, it still is
    state.LEAVING.unlink(missing_ok=True)
    state.write(state.START, start_script())
    if state.AUTOLAUNCH.exists() and not autolaunch_is_ours():
        print(f"{state.AUTOLAUNCH} is yours, so it was left alone. Run `panes start` after iTerm2 starts.")
    else:
        state.AUTOLAUNCH.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["osacompile", "-o", str(state.AUTOLAUNCH), "-e", autolaunch_text()], check=True)
    add_menu()
    if state.write_commands(state.SETTINGS, state.read_settings()):
        state.SETTLED.unlink(missing_ok=True)
        settle("install")
        print("Installed. Quit iTerm2 and open it again to finish: the margins, dividers and theme change while it is closed.")
    else:
        state.write(state.SETTLED, "")
        start()
        print(f"Installed. Pick a skin: panes {'|'.join(skins.SKINS)}")


def uninstall():
    old = state.previous()
    if old is None:
        sys.exit("raised-panes is not installed.")

    async def work(iterm2, connection):
        others = [p for p in await iterm2.PartialProfile.async_query(connection) if p.guid != state.GUID]
        if not others:
            raise SystemExit("Raised Panes is the only profile. Add another in iTerm2, then run this again.")
        # the old default may have been deleted since; then the first other profile takes its place
        back = await next((p for p in others if p.guid == old["default"]), others[0]).async_get_full_profile()
        if (await iterm2.Profile.async_get_default(connection)).guid == state.GUID:
            await back.async_make_default()
        app = await iterm2.async_get_app(connection)
        own = {p.guid: p for p in others}
        for session in [s for w in app.windows for t in w.tabs for s in t.sessions]:
            profile = await session.async_get_profile()
            if state.is_ours(profile):
                source = own.get(profile.original_guid or profile.guid)  # none for the Raised Panes profile
                values = (await source.async_get_full_profile() if source else back).all_properties
                before = {k: values.get(k) for k in (*skins.colours(), *IMAGE)}
                await session.async_set_profile_properties(iterm2.LocalWriteOnlyProfile(before))
    stop()
    in_iterm(work)
    state.write(state.LEAVING, "")
    if state.AUTOLAUNCH.exists() and autolaunch_is_ours():
        state.AUTOLAUNCH.unlink()
    remove_menu()
    settle("uninstall")
    print("The cards are gone. Quit iTerm2 to finish: your margins and theme come back while it is closed.\n"
          "If the Mac restarts first, run `panes uninstall` again.")


def run(argv=None):
    parser = argparse.ArgumentParser(prog="panes", description="Rounded, raised panes for iTerm2.")
    parser.add_argument("--version", action="version", version=f"raised-panes {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="command")
    add = sub.add_parser("install", help="add the profile, the settings it needs and the helper")
    add.add_argument("--default", action="store_true",
                     help="make it the default profile, and give open panes of the old default cards too")
    sub.add_parser("uninstall", help="put your settings back and remove everything")
    sub.add_parser("start", help="start the helper")
    sub.add_parser("stop", help="stop the helper")
    sub.add_parser("status", help="show the skin and whether the helper runs (also without a command)")
    sub.add_parser("toggle", help="switch between light and dark")
    for name in skins.SKINS:
        sub.add_parser(name, help=ABOUT[name])
    args = parser.parse_args(argv)
    if sys.platform != "darwin":
        sys.exit("raised-panes needs macOS and iTerm2.")
    if args.command == "install":
        return install(args.default)
    if args.command == "uninstall":
        return uninstall()
    if args.command == "stop":
        return stop()
    if state.previous() is None:
        sys.exit("raised-panes is not installed. Run: panes install")
    if state.LEAVING.exists():
        sys.exit("raised-panes is being uninstalled. Quit iTerm2 to finish, or run: panes install")
    if args.command == "start" and not state.helper_pid():
        if not state.SETTLED.exists():
            settle("install")
            sys.exit("Quit iTerm2 and open it again first: the margins change while it is closed.")
        start()
    if args.command == "toggle":
        state.choose(skins.toggle(state.skin(), state.system_theme()))
    elif args.command in skins.SKINS:
        state.choose(args.command)
    running = bool(state.helper_pid())
    print(f"skin: {state.skin()}\nhelper: {'running' if running else 'not running, start it with: panes start'}")


if __name__ == "__main__":
    sys.exit(run())
