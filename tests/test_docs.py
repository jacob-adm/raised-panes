import re
import unittest
from pathlib import Path

from raised_panes import cli, skins

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text()
OURS = r"https://(?:github\.com/jacob-adm/raised-panes/blob|raw\.githubusercontent\.com/jacob-adm/raised-panes)/main/([\w./-]+)"


class Docs(unittest.TestCase):
    def test_links_to_this_repository_point_at_files(self):
        paths = set(re.findall(OURS, README))
        self.assertGreaterEqual(len(paths), 8)
        for path in paths:
            self.assertTrue((ROOT / path).is_file(), path)

    def test_every_command_is_documented_and_every_documented_one_exists(self):
        source = Path(cli.__file__).read_text()
        commands = set(re.findall(r'add_parser\("(\w+)"', source)) | set(skins.SKINS)
        self.assertEqual(set(re.findall(r"`panes (\w+)", README)), commands)


if __name__ == "__main__":
    unittest.main()
