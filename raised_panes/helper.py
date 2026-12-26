"""Keeps a card behind every pane that uses the Raised Panes profile. Ends when iTerm2 quits."""
import asyncio
import fcntl
import functools
import os
import struct
import sys
import termios
import traceback

import iterm2

from raised_panes import cards, cli, skins, state

KEYS = {iterm2.Keycode.ANSI_L: "light/dark", iterm2.Keycode.ANSI_Z: "othello", iterm2.Keycode.ANSI_S: "system"}
MODIFIERS = [iterm2.Modifier.CONTROL, iterm2.Modifier.OPTION]
NOT = [iterm2.Modifier.COMMAND, iterm2.Modifier.SHIFT]


def press(action):
    now = state.skin()
    state.choose({"light/dark": lambda: skins.toggle(now, state.system_theme()),
                  "othello": lambda: skins.toggle_othello(now), "system": lambda: "system"}[action]())


def text_size(tty):
    """(rows, height in pixels) of a terminal, or zeros."""
    try:
        terminal = os.open(tty, os.O_RDONLY | os.O_NOCTTY | os.O_NONBLOCK)
    except (OSError, TypeError):
        return 0, 0
    try:
        rows, _, _, pixels = struct.unpack("HHHH", fcntl.ioctl(terminal, termios.TIOCGWINSZ, bytes(8)))
        return rows, pixels
    except OSError:
        return 0, 0
    finally:
        os.close(terminal)


def in_turn(work, seen):
    """Yield (job, may_stop): what is on screen, then the tabs behind it, the longest unseen first.

    A new round may start only after a tab behind was done, so that every tab gets its turn while
    titles or sizes keep changing.
    """
    for turn, jobs in enumerate(work):
        for job in sorted(jobs, key=lambda job: seen.get(job[0].session_id, 0)):
            seen[job[0].session_id] = max(seen.values(), default=0) + 1
            yield job, turn == 2


async def main(connection):
    app = await iterm2.async_get_app(connection)
    applied, seen, wake, iterm = {}, {}, asyncio.Event(), state.iterm_pid()
    wake.set()

    async def dress(session, frame, card, titled, margin):
        profile = await session.async_get_profile()
        if not state.is_ours(profile):
            applied.pop(session.session_id, None)
            return
        name = skins.title(await session.async_get_variable("autoNameFormat"),
                           await session.async_get_variable("terminalIconName"))
        if name:
            await session.async_set_name(name)
        size = session.frame.size
        top = skins.bars(size.height, *text_size(await session.async_get_variable("tty")), margin, titled)
        file = f"{int(size.width)}x{int(size.height)}-{frame}-{card}-{top}.png"
        if applied.get(session.session_id) == file:
            return
        path = state.CACHE / file
        if not path.exists():
            cards.draw(size.width, size.height, frame, card, path, top)
        # Fixed colours in the system skin too: iTerm2 would change the text before the card is there.
        change = iterm2.LocalWriteOnlyProfile(skins.colours(card, frame))
        change.set_background_image_location(str(path))
        change.set_background_image_mode(iterm2.BackgroundImageMode.STRETCH)
        change.set_blend(1.0)
        await session.async_set_profile_properties(change)
        applied[session.session_id] = file

    async def paint():
        await app.async_refresh()
        skin = state.skin()
        system = "dark" if "dark" in await app.async_get_variable("effectiveTheme") else "light"
        get = functools.partial(iterm2.preferences.async_get_preference, connection)
        titles = await get(iterm2.PreferenceKey.SHOW_PANE_TITLES)
        always = await get(iterm2.PreferenceKey.SHOW_PANE_TITLES_EVEN_IF_ONLY_ONE_PANE)
        margin = await get(iterm2.PreferenceKey.TOP_BOTTOM_MARGINS)
        open_now = set()
        work = [], [], []  # the window in use, then the rest of what is on screen, then the tabs behind it
        front = app.current_window
        for window, tab in [(w, t) for w in app.windows for t in w.tabs]:
            turn = 2 if tab is not window.current_tab else 0 if window is front else 1
            titled = bool(titles and (always or len(tab.sessions) > 1))
            for session, position in skins.positions(tab.root):
                open_now.add(session.session_id)
                frame, card = skins.look(skin, system, position)
                work[turn].append((session, frame, card, titled, margin))
        for known in applied, seen:
            for gone in set(known) - open_now:
                del known[gone]
        for job, may_stop in in_turn(work, seen):  # one at a time: iTerm2's library stalls on requests sent together
            try:
                await dress(*job)
            except iterm2.rpc.RPCException as error:
                if "SESSION_NOT_FOUND" not in str(error):  # the pane was just closed
                    traceback.print_exc()
            if may_stop and wake.is_set():
                return  # something changed meanwhile; the next round starts with what is on screen

    async def painter():
        while True:
            await wake.wait()
            await asyncio.sleep(0.1)
            wake.clear()
            await paint()

    async def layout():
        async with iterm2.LayoutChangeMonitor(connection) as monitor:
            while True:
                await monitor.async_get()
                wake.set()

    async def variable(scope, name, identifier):
        async with iterm2.VariableMonitor(connection, scope, name, identifier) as monitor:
            while True:
                await monitor.async_get()
                wake.set()

    async def choice():
        seen = state.skin()
        while True:
            await asyncio.sleep(0.25)
            try:
                os.kill(iterm, 0)
            except ProcessLookupError:
                os._exit(0)  # iTerm2 is gone; the library would wait for it forever
            now = state.skin()
            if now != seen:
                seen = now
                wake.set()

    async def keys():
        pattern = iterm2.KeystrokePattern()
        pattern.required_modifiers, pattern.forbidden_modifiers = MODIFIERS, NOT
        pattern.keycodes = list(KEYS)
        async with iterm2.KeystrokeFilter(connection, [pattern]):
            async with iterm2.KeystrokeMonitor(connection) as monitor:
                while True:
                    key = await monitor.async_get()
                    held = set(key.modifiers)
                    if key.keycode in KEYS and held.issuperset(MODIFIERS) and not held.intersection(NOT):
                        press(KEYS[key.keycode])
                        wake.set()

    scopes = iterm2.VariableScopes
    watched = "columns", "rows", "profileName", "autoNameFormat"
    await asyncio.gather(painter(), layout(), choice(), keys(), variable(scopes.APP, "effectiveTheme", None),
                         *(variable(scopes.SESSION, n, "all") for n in watched))


def run():
    lock = state.hold_lock()  # kept until this process ends
    if lock is None:
        sys.exit(1)  # one is running, or the one of the last iTerm2 is just ending: start.sh tries again
    if state.LEAVING.exists():
        sys.exit(0)
    if not state.SETTLED.exists():
        cli.settle("install")  # the Mac restarted before iTerm2 had quit
    state.CACHE.mkdir(parents=True, exist_ok=True)
    for old in state.CACHE.glob("*.png"):
        old.unlink()
    iterm2.run_until_complete(main)


if __name__ == "__main__":
    run()
