"""Waits until iTerm2 quits, then changes its settings: `install` or `uninstall`.

iTerm2 3.7.10 crashed when its margins changed while about 30 panes were open, so these settings are
never changed while it runs.
"""
import subprocess
import sys
import time

from raised_panes import state


def main(action):
    while state.iterm_pid():
        time.sleep(0.2)
    old = state.previous()
    if old is None:
        return
    values = state.SETTINGS if action == "install" else old["settings"]
    for command in state.write_commands(values, state.read_settings()):
        subprocess.run(command, check=True)
    if action == "install":
        state.write(state.SETTLED, "")
    if action == "uninstall":
        state.DYNAMIC.unlink(missing_ok=True)
        for folder in (state.CACHE, state.HOME):
            for path in folder.glob("*"):
                path.unlink()
            if folder.exists():
                folder.rmdir()


if __name__ == "__main__":
    main(sys.argv[1])
