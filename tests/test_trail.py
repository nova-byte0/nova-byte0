"""Checks that the images in assets/trail are what draw_trail.py draws now.

If this fails, run: python trail/draw_trail.py assets/trail
"""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "trail"))
import draw_trail


class TrailTests(unittest.TestCase):
    def test_images_match_the_script(self):
        with tempfile.TemporaryDirectory() as folder:
            draw_trail.main(folder)
            drawn = {file.name: file.read_bytes() for file in Path(folder).iterdir()}
        saved = {file.name: file.read_bytes() for file in (ROOT / "assets/trail").iterdir()}
        self.assertEqual(sorted(drawn), sorted(saved))
        for name in drawn:
            self.assertTrue(drawn[name] == saved[name], f"{name} is out of date")


if __name__ == "__main__":
    unittest.main()
