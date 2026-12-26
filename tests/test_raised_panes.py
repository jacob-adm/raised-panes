import asyncio
import contextlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as Node
from unittest import mock

from PIL import Image, ImageChops

from raised_panes import cards, cli, helper, settle, skins, state


def contrast(a, b):
    def light(colour):
        parts = [v / 255 for v in skins.rgb(colour)]
        parts = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in parts]
        return .2126 * parts[0] + .7152 * parts[1] + .0722 * parts[2]
    high, low = sorted((light(a), light(b)), reverse=True)
    return (high + .05) / (low + .05)


class Skins(unittest.TestCase):
    def test_system_follows_macos(self):
        for theme in ("light", "dark"):
            self.assertEqual(skins.look("system", theme, 1), (theme, theme))

    def test_light_and_dark_ignore_macos(self):
        self.assertEqual(skins.look("light", "dark", 0), ("light", "light"))
        self.assertEqual(skins.look("dark", "light", 1), ("dark", "dark"))

    def test_othello_alternates_and_inverse_swaps_everything(self):
        self.assertEqual([skins.look("othello", "dark", i)[1] for i in range(4)], ["dark", "light"] * 2)
        for i in range(4):
            swapped = tuple(skins.other(t) for t in skins.look("othello", "light", i))
            self.assertEqual(skins.look("inverse", "light", i), swapped)

    def test_toggle_starts_from_what_is_on_screen(self):
        self.assertEqual(skins.toggle("system", "dark"), "light")
        self.assertEqual(skins.toggle("system", "light"), "dark")
        self.assertEqual(skins.toggle("light", "light"), "dark")
        self.assertEqual([skins.toggle_othello(s) for s in ("dark", "othello", "inverse")], ["othello", "inverse", "othello"])

    def test_a_two_by_two_grid_is_a_checkerboard(self):
        grid = Node(children=[Node(children=["a", "b"]), Node(children=["c", "d"])])
        self.assertEqual({k: v % 2 for k, v in skins.positions(grid)}, {"a": 0, "b": 1, "c": 1, "d": 0})

    def test_a_fixed_card_has_one_palette_and_system_has_two(self):
        fixed, system = skins.colours("light"), skins.colours()
        self.assertEqual(fixed["Background Color (Dark)"], fixed["Background Color (Light)"])
        self.assertNotEqual(system["Background Color (Dark)"], system["Background Color (Light)"])
        self.assertEqual(set(fixed), set(system))

    def test_the_title_bar_takes_the_colour_of_the_frame(self):
        self.assertEqual(skins.colours("dark", "light")["Tab Color"], skins.colours("light")["Tab Color"])

    def test_text_is_readable_on_its_card(self):
        for name, p in skins.PALETTES.items():
            skip = {0} if name == "dark" else {7}  # black on dark and white on light are backgrounds
            for i, colour in enumerate(p["ansi"]):
                if i not in skip:
                    self.assertGreaterEqual(contrast(colour, p["card"]), 4.4, (name, i))
            self.assertGreaterEqual(contrast(p["text"], p["select"]), 7)

    def test_only_a_replaced_title_is_put_back(self):
        self.assertEqual(skins.title("Chat", "release notes"), "release notes")
        self.assertEqual(skins.title("Chat", "a \\(b)"), "a /(b)")
        for label, sent in (("Chat", ""), ("Chat", None), ("Chat", "Chat"), ("my name", "release notes")):
            self.assertIsNone(skins.title(label, sent))


    def test_the_card_starts_below_the_bars_that_are_there(self):
        # heights, rows and pixels read from real panes
        self.assertEqual(skins.bars(1098, 58, 1972, 20, True), 62)
        self.assertEqual(skins.bars(374, 16, 544, 20, True), 62)
        self.assertEqual(skins.bars(374, 18, 612, 20, True), 22)
        self.assertEqual(skins.bars(1666, 94, 3196, 20, True), 22)
        self.assertEqual(skins.bars(3261, 189, 6426, 20, False), 0)
        self.assertEqual(skins.bars(500, 0, 0, 20, True), 22)


class Cards(unittest.TestCase):
    def test_card_has_round_corners_on_the_frame_colour(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "card.png"
            cards.draw(300, 200, "light", "dark", path, top=22)
            with Image.open(path) as image:
                dark = skins.rgb(skins.DARK["card"])
                self.assertEqual(image.size, (600, 400))
                self.assertEqual(image.getpixel((300, 220)), dark)
                self.assertEqual(image.getpixel((300, 10)), skins.rgb(skins.LIGHT["frame"]))
                self.assertNotEqual(image.getpixel((21, 65)), dark)

    def test_a_stretched_card_equals_one_drawn_in_full(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "card.png"
            cards.draw(400, 300, "light", "dark", path, top=22)
            box = 20, 20 + 44, 800 - 21, 600 - 21
            whole = cards._card((800, 600), skins.LIGHT, skins.DARK, box, 14, 4, 10)
            with Image.open(path) as image:
                self.assertEqual(ImageChops.difference(image, whole).getbbox(), None)

    def test_a_giant_pane_gets_a_half_size_image(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "giant.png"
            cards.draw(1695, 3261, "dark", "dark", path)
            with Image.open(path) as image:
                self.assertEqual(image.size, (1695, 3261))

    def test_a_tiny_pane_still_draws(self):
        with tempfile.TemporaryDirectory() as folder:
            cards.draw(8, 5, "dark", "light", Path(folder) / "tiny.png", top=22)


class Choice(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for name in ("HOME", "PREVIOUS", "LOCK", "LEAVING", "SETTLED"):
            self.addCleanup(setattr, state, name, getattr(state, name))
        state.HOME = Path(folder.name)
        state.PREVIOUS = state.HOME / "previous.json"
        state.LOCK = state.HOME / "helper.lock"
        state.LEAVING = state.HOME / "uninstalling"
        state.SETTLED = state.HOME / "settled"

    def test_defaults_to_system_also_when_the_file_is_damaged(self):
        self.assertEqual(state.skin(), "system")
        (state.HOME / "skin").write_text("purple")
        self.assertEqual(state.skin(), "system")

    def test_command_saves_the_skin(self):
        state.PREVIOUS.write_text("{}")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            cli.run(["othello"])
        self.assertEqual(state.skin(), "othello")
        self.assertIn("skin: othello", out.getvalue())

    def test_command_refuses_before_install(self):
        with self.assertRaises(SystemExit) as stopped:
            cli.run(["dark"])
        self.assertIn("panes install", str(stopped.exception.code))

    def test_panes_of_the_old_default_count_only_after_install_default(self):
        pane = Node(guid="changed", original_guid="old")
        for everywhere in (False, True):
            state.PREVIOUS.write_text(json.dumps({"default": "old", "everywhere": everywhere}))
            self.assertEqual(state.is_ours(pane), everywhere)
        self.assertTrue(state.is_ours(Node(guid=state.GUID, original_guid=None)))

    def test_a_running_helper_is_seen_and_a_leftover_file_is_not(self):
        self.assertIsNone(state.helper_pid())
        lock = state.hold_lock()
        self.assertEqual(state.helper_pid(), os.getpid())
        self.assertIsNone(state.hold_lock())
        lock.close()
        self.assertTrue(state.LOCK.exists())
        self.assertIsNone(state.helper_pid())

    def test_start_script_quotes_its_paths(self):
        self.addCleanup(setattr, cli.sys, "executable", cli.sys.executable)
        cli.sys.executable = "/tmp/a b/python"
        self.assertIn("'/tmp/a b/python' -m", cli.start_script())


class FakeProfile:
    default = None

    def __init__(self, guid):
        self.guid = self.original_guid = guid
        self.all_properties = {"Blend": guid}

    async def async_get_full_profile(self):
        return self

    async def async_make_default(self):
        FakeProfile.default = self.guid


class Installer(unittest.TestCase):
    """install and uninstall in a temporary folder, against a stand-in for iTerm2 and its programs."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        home = root / "raised panes"
        places = {"HOME": home, "CACHE": root / "cache", "DYNAMIC": root / "dynamic/raised-panes.json",
                  "AUTOLAUNCH": root / "AutoLaunch.scpt", "MENU": root / "Scripts/Raised Panes", "PREVIOUS": home / "previous.json", "START": home / "start.sh",
                  "LOG": home / "helper.log", "LOCK": home / "helper.lock", "LEAVING": home / "uninstalling", "SETTLED": home / "settled",
                  "read_settings": lambda: dict(self.settings)}
        self.settings = dict.fromkeys(state.SETTINGS)
        self.profiles, self.sessions, self.calls, self.custom = ["a", "b"], [], [], ""
        FakeProfile.default = "a"
        for owner, values in ((state, places), (cli, {"in_iterm": self.in_iterm, "start": lambda: self.calls.append("start")}),
                              (cli.subprocess, {"run": self.run_program, "Popen": self.popen})):
            for name, value in values.items():
                patch = mock.patch.object(owner, name, value)
                patch.start()
                self.addCleanup(patch.stop)

    def in_iterm(self, work):
        async def query(connection, guids=None):
            known = self.profiles + ([state.GUID] if state.DYNAMIC.exists() else [])
            return [FakeProfile(g) for g in known if guids is None or g in guids]

        async def default(connection):
            return FakeProfile(FakeProfile.default)

        async def app(connection):
            return Node(windows=[Node(tabs=[Node(sessions=self.sessions)])])
        asyncio.run(work(Node(Profile=Node(async_get_default=default), PartialProfile=Node(async_query=query),
                              async_get_app=app, LocalWriteOnlyProfile=dict), None))

    def run_program(self, command, **options):
        out = ""
        if command[0] == "osacompile":
            Path(command[2]).write_text(command[4])
        elif command[0] == "osadecompile":
            out = Path(command[1]).read_text() + "\n"
        elif command[0] == "defaults":
            out = self.custom
        elif command[0] == "pkill":
            self.calls.append("cancel")
        return Node(stdout=out, returncode=0)

    def popen(self, command, **options):
        self.calls.append(command[-1])
        self.assertEqual(options["cwd"], "/")

    def panes(self, *args):
        self.calls.clear()
        with contextlib.redirect_stdout(io.StringIO()):
            cli.run(list(args))

    def test_installing_again_cancels_a_waiting_uninstall(self):
        self.panes("install", "--default")
        self.assertEqual(self.calls[-1], "install")
        self.settings = dict(state.SETTINGS)
        self.panes("uninstall")
        self.assertEqual(self.calls[-1], "uninstall")
        for command in ("start", "othello"):
            with self.assertRaises(SystemExit) as stopped:
                self.panes(command)
            self.assertIn("being uninstalled", stopped.exception.code)
        self.panes("install", "--default")
        self.assertEqual(self.calls, ["cancel", "start"])
        self.panes("othello")

    def test_a_start_script_with_anything_else_in_it_is_left_alone(self):
        self.panes("install")
        mine = state.AUTOLAUNCH.read_text() + "\nsay \"hello\""
        state.AUTOLAUNCH.write_text(mine)
        self.panes("install")
        self.panes("uninstall")
        self.assertEqual(state.AUTOLAUNCH.read_text(), mine)

    def test_uninstall_removes_its_own_start_script(self):
        self.panes("install")
        self.panes("uninstall")
        self.assertFalse(state.AUTOLAUNCH.exists())

    def test_the_menu_has_every_skin_and_uninstall_leaves_other_scripts(self):
        self.panes("install")
        self.assertEqual({p.stem.lower() for p in state.MENU.iterdir()}, set(skins.SKINS))
        self.assertIn("raised_panes.cli othello", (state.MENU / "Othello.scpt").read_text())
        mine = state.MENU / "Mine.scpt"
        mine.write_text("")
        self.panes("uninstall")
        self.assertEqual(list(state.MENU.iterdir()), [mine])
        mine.unlink()
        self.panes("install")
        self.panes("uninstall")
        self.assertFalse(state.MENU.exists())

    def test_a_newer_version_saves_the_old_value_of_a_setting_it_adds(self):
        self.settings["TerminalMargin"] = 7
        self.panes("install")
        old = json.loads(state.PREVIOUS.read_text())
        del old["settings"]["SplitPaneDividerWidth"]
        state.PREVIOUS.write_text(json.dumps(old))
        self.settings = {**state.SETTINGS, "SplitPaneDividerWidth": 2}
        self.panes("install")
        self.assertEqual(self.calls[-1], "install")  # waits for iTerm2 to quit
        saved = json.loads(state.PREVIOUS.read_text())["settings"]
        self.assertEqual((saved["TerminalMargin"], saved["SplitPaneDividerWidth"]), (7, 2))

    def test_uninstall_finishes_when_the_old_default_was_deleted(self):
        self.panes("install", "--default")
        self.assertEqual(FakeProfile.default, state.GUID)
        self.profiles = ["b"]
        self.panes("uninstall")
        self.assertEqual((FakeProfile.default, self.calls[-1]), ("b", "uninstall"))

    def test_a_later_install_uses_the_default_of_that_moment(self):
        self.panes("install")
        FakeProfile.default = "b"
        self.panes("install", "--default")
        self.panes("install", "--default")
        self.assertIn('"Dynamic Profile Parent GUID": "b"', state.DYNAMIC.read_text())
        self.panes("uninstall")
        self.assertEqual(FakeProfile.default, "b")

    def test_settings_the_user_changes_later_are_left_alone(self):
        with mock.patch.object(helper.iterm2, "run_until_complete", lambda main: None):
            self.panes("install")
            helper.run()
            self.assertEqual(self.calls[-1], "install")  # not settled yet, so it waits for iTerm2 to quit
            with mock.patch.object(state, "iterm_pid", lambda: None):
                settle.main("install")
            self.settings = {**state.SETTINGS, "TabStyleWithAutomaticOption": 1}
            self.calls.clear()
            helper.run()
            self.assertEqual(self.calls, [])
            self.panes("start")
            self.assertEqual(self.calls, ["start"])

    def test_an_install_that_fails_leaves_the_uninstall_waiting(self):
        self.panes("install")
        self.panes("uninstall")
        with mock.patch.object(cli, "in_iterm", mock.Mock(side_effect=SystemExit("API off"))), \
                self.assertRaises(SystemExit):
            self.panes("install")
        self.assertEqual(self.calls, [])
        self.assertTrue(state.LEAVING.exists())

    def test_a_plain_install_after_an_uninstall_leaves_the_old_default_alone(self):
        self.panes("install", "--default")
        self.panes("uninstall")
        self.panes("install")
        self.assertEqual(state.guids(), {state.GUID})

    def test_panes_of_an_earlier_default_keep_their_cards(self):
        self.panes("install", "--default")
        FakeProfile.default = "b"
        self.panes("install", "--default")
        self.assertEqual(state.guids(), {state.GUID, "a", "b"})

    def test_uninstall_gives_each_pane_the_look_of_its_own_profile(self):
        self.panes("install", "--default")
        FakeProfile.default = "b"
        self.panes("install", "--default")
        given = {}
        for guid in ("a", "b", state.GUID):
            async def profile(guid=guid):
                return Node(guid="changed", original_guid=guid)

            async def change(values, guid=guid):
                given[guid] = values["Blend"]
            self.sessions.append(Node(async_get_profile=profile, async_set_profile_properties=change))
        self.panes("uninstall")
        self.assertEqual(given, {"a": "a", "b": "b", state.GUID: "b"})

    def test_install_refuses_when_iterm2_loads_settings_from_elsewhere(self):
        self.custom = "1\n"
        with self.assertRaises(SystemExit):
            self.panes("install")
        self.assertFalse(state.HOME.exists())


class Helper(unittest.TestCase):
    def test_every_tab_gets_its_turn_while_titles_keep_changing(self):
        work = [[(Node(session_id=i),) for i in ids] for ids in (["front"], ["side"], ["x", "y", "z"])]
        seen, done = {}, []
        for _ in range(3):  # each round is cut short as early as it may be
            for (session,), may_stop in helper.in_turn(work, seen):
                done.append(session.session_id)
                if may_stop:
                    break
        self.assertEqual(done, ["front", "side", "x", "front", "side", "y", "front", "side", "z"])

    def test_only_the_iterm2_of_this_user_counts(self):
        everyone = subprocess.run(["ps", "-axo", "pid=,uid="], capture_output=True, text=True).stdout.split("\n")
        other = next(line.split()[0] for line in everyone if line and int(line.split()[1]) != os.getuid())
        real = subprocess.run

        def run(command, **options):
            r = real(command, **options)
            rows = [line.split(None, 1)[0] for line in r.stdout.splitlines()]
            return Node(stdout="".join(f"{pid} /MacOS/iTerm2\n" for pid in rows if pid == other))
        with mock.patch.object(state.subprocess, "run", run):
            self.assertIsNone(state.iterm_pid())
        self.assertNotIn("ps -a", cli.start_script())


class StartScript(unittest.TestCase):
    def test_a_stopped_helper_is_not_started_again(self):
        with tempfile.TemporaryDirectory() as folder:
            helper, ps, count = Path(folder) / "python", Path(folder) / "ps", Path(folder) / "count"
            helper.write_text(f"#!/bin/bash\necho x >> {count}\n[ $(wc -l < {count}) -gt 1 ] || exit 1\nkill -TERM $$\n")
            ps.write_text("#!/bin/sh\necho /MacOS/iTerm2\n")
            helper.chmod(0o755)
            ps.chmod(0o755)
            with mock.patch.object(cli.sys, "executable", str(helper)), \
                    mock.patch.object(state, "LOG", Path(folder) / "log"):
                script = cli.start_script()
            subprocess.run(["/bin/bash", "-c", script], env={"PATH": f"{folder}:/usr/bin:/bin"}, timeout=20)
            self.assertEqual(count.read_text(), "x\nx\n")  # tried again after a failure, not after the signal


class Settings(unittest.TestCase):
    now = {"TerminalMargin": None, "TerminalVMargin": 2, "PerPaneBackgroundImage": True,
           "ExtendBackgroundColorIntoMargins": None, "TabStyleWithAutomaticOption": 5, "SplitPaneDividerWidth": None}

    def test_only_what_differs_is_written_and_it_can_be_put_back(self):
        there = [c[3:] for c in state.write_commands(state.SETTINGS, self.now)]
        self.assertEqual(there, [["TerminalMargin", "-int", "22"], ["TerminalVMargin", "-int", "20"],
                                 ["ExtendBackgroundColorIntoMargins", "-bool", "false"],
                                 ["TabStyleWithAutomaticOption", "-int", "4"],
                                 ["SplitPaneDividerWidth", "-int", "5"]])
        back = [c[1:] for c in state.write_commands(self.now, state.SETTINGS)]
        self.assertIn(["delete", state.DOMAIN, "TerminalMargin"], back)
        self.assertEqual(state.write_commands(self.now, self.now), [])

    def test_a_fraction_is_put_back_whole(self):
        old = {"SplitPaneDividerWidth": 1.5}
        self.assertEqual(state.write_commands(old, state.SETTINGS)[0][-2:], ["-float", "1.5"])

    def test_a_menu_entry_does_not_make_iterm2_wait(self):
        with tempfile.TemporaryDirectory() as folder:
            slow = Path(folder) / "python"
            slow.write_text("#!/bin/sh\nsleep 3\n")
            slow.chmod(0o755)
            with mock.patch.object(cli.sys, "executable", str(slow)):
                text = next(iter(cli.menu_scripts().values()))
            subprocess.run(["osascript", "-e", text], check=True, timeout=2.5)

    def test_nothing_changes_while_iterm2_runs(self):
        events = []
        running = iter([1, 1, None])
        for owner, name, value in ((state, "iterm_pid", lambda: events.append("look") or next(running)),
                                   (state, "previous", lambda: {"settings": self.now}),
                                   (state, "read_settings", lambda: self.now),
                                   (settle.time, "sleep", lambda s: None),
                                   (settle.subprocess, "run", lambda c, check: events.append(c[3]))):
            self.addCleanup(setattr, owner, name, getattr(owner, name))
            setattr(owner, name, value)
        settle.main("install")
        self.assertEqual(events[:4], ["look", "look", "look", "TerminalMargin"])

    def test_margins_are_set_nowhere_else(self):
        for path in Path(cli.__file__).parent.glob("*.py"):
            self.assertNotIn("async_set_preference", path.read_text(), path.name)


class Portable(unittest.TestCase):
    def test_no_home_folder_is_written_into_the_code(self):
        for path in Path(cli.__file__).parent.glob("*.py"):
            self.assertNotIn("/Users/", path.read_text(), path.name)


if __name__ == "__main__":
    unittest.main()
