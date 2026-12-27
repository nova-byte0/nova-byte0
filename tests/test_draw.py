"""Checks that the images in assets are what art/draw.py draws now.

If this fails, run: python art/draw.py assets
"""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "art"))
import draw


class DrawTests(unittest.TestCase):
    def test_images_match_the_script(self):
        with tempfile.TemporaryDirectory() as folder:
            draw.main(folder)
            drawn = {file.name: file.read_bytes() for file in Path(folder).iterdir()}
        for name, image in drawn.items():
            self.assertTrue(image == (ROOT / "assets" / name).read_bytes(), f"{name} is out of date")


if __name__ == "__main__":
    unittest.main()
