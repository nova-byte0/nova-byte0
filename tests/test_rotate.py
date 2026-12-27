"""Checks each run against the saved output in tests/golden.

To update the saved output:
  1. Run with REFRESH_GOLDEN=1
  2. Read the diff before committing

Don't refresh to get a failing test to pass.
"""

import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "birds"))
import rotate

README = """# Someone

Text above the birds.

<!-- birds:start -->
<!-- birds:end -->

Text below the birds.
"""


def bird(name, **changes):
    """Made-up bird. None drops the field."""
    entry = {"species": f"{name} bird", "photo": f"{name}.jpg", "photographer": f"{name} person",
             "license": "CC BY 4.0", "source": f"https://example.com/{name}", **changes}
    return {field: value for field, value in entry.items() if value is not None}


class RotateTests(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        (self.root / "birds/photos").mkdir(parents=True)
        (self.root / "README.md").write_bytes(README.encode())
        (self.root / "assets").mkdir()
        for slot in (1, 2, 3):
            (self.root / f"assets/card-{slot}.svg").write_text(f"<svg>card {slot}<!-- photo --><!-- text --></svg>\n")

    def birds(self, *birds, missing=()):
        """Writes the list and the photos, minus the missing ones."""
        lines = []
        for entry in birds:
            lines += ["[[bird]]", *(f"{field} = '{value}'" for field, value in entry.items())]
            if entry.get("photo") and entry["photo"] not in missing:
                (self.root / "birds/photos" / entry["photo"]).touch()
        (self.root / "birds/birds.toml").write_text("\n".join(lines), "utf-8")

    def run_week(self):
        """Exit code, printed text, README and cards in one string."""
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            code = rotate.main(self.root)
        readme = (self.root / "README.md").read_bytes().decode()
        cards = "".join(f"{card.name}: {card.read_bytes().decode()}"
                        for card in sorted((self.root / "birds/cards").glob("*.svg")))
        return f"exit {code}\n{printed.getvalue()}\n{readme}\n{cards}"

    def check(self, name, *weeks):
        path = HERE / "golden" / f"{name}.txt"
        got = "\n==== next run ====\n".join(weeks)
        if os.environ.get("REFRESH_GOLDEN"):
            path.write_bytes(got.encode())
        self.assertEqual(got, path.read_bytes().decode())

    def test_moves_three_a_week_and_loops(self):
        self.birds(bird("A"), bird("B"), bird("C"), bird("D", photo="D has spaces.jpg"),
                   bird("E", photographer="E & <Co>"), bird("F", photo="F has spaces.jpg"),
                   bird("G"))
        self.check("three_weeks", self.run_week(), self.run_week(), self.run_week())

    def test_skips_a_bird_with_anything_missing(self):
        self.birds(bird("A"), bird("NoSpecies", species=""), bird("NoPhoto", photo=None),
                   bird("NoFile"), bird("NoPhotographer", photographer=" "),
                   bird("NoLicense", license=None), bird("NoSource", source=""),
                   bird("B"), bird("C"), bird("D"), missing=["NoFile.jpg"])
        self.check("skips", self.run_week(), self.run_week())

    def test_under_three_leaves_the_readme_alone_and_fails(self):
        self.birds(bird("A"), bird("B"), bird("C"))
        first = self.run_week()
        (self.root / "birds/photos/C.jpg").unlink()
        self.check("too_few", first, self.run_week())

    def test_missing_card_leaves_everything_alone_and_fails(self):
        self.birds(bird("A"), bird("B"), bird("C"), bird("D"))
        self.run_week()
        frame = self.root / "assets/card-2.svg"
        files = [self.root / "README.md", *(self.root / "birds/cards").iterdir()]
        before = [file.read_bytes() for file in files]
        for change, why in [(lambda: frame.write_text("<svg><!-- text --></svg>"), "card-2.svg has no <!-- photo -->"),
                            (lambda: frame.write_text("<svg><!-- photo --></svg>"), "card-2.svg has no <!-- text -->"),
                            (frame.unlink, "card-2.svg isn't in assets")]:
            change()
            result = self.run_week()
            self.assertTrue(result.startswith("exit 1\n"))
            self.assertIn(why, result)
            self.assertEqual(files[1:], list((self.root / "birds/cards").iterdir()))
            self.assertEqual(before, [file.read_bytes() for file in files])

    def test_long_names_and_credits(self):
        self.birds(bird("A", photographer="Someone with a name too long for a single line"),
                   bird("B", species="A name with over 24 letters"), bird("C"))
        self.check("long_text", self.run_week())

    def test_keeps_its_place_when_the_list_changes(self):
        self.birds(bird("A"), bird("B"), bird("C"), bird("D"), bird("E"))
        first = self.run_week()
        # C is showing last. Remove it and add one at the top.
        self.birds(bird("New"), bird("A"), bird("B"), bird("D"), bird("E"))
        self.check("list_changed", first, self.run_week())

    def test_readme_without_both_comments_is_left_alone(self):
        self.birds(bird("A"), bird("B"), bird("C"))
        (self.root / "README.md").write_bytes(b"<!-- birds:start -->\nNo end comment.\n")
        self.check("no_end_comment", self.run_week())


if __name__ == "__main__":
    unittest.main()
