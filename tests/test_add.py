"""Checks add.py against the saved output in tests/golden. See test_rotate.py for how to update it.

Reads made-up iNaturalist replies from a temp folder, so nothing here goes online.
"""

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "birds"))
import add

LINK = "https://www.inaturalist.org/observations/"


class AddTests(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        (self.root / "birds/photos").mkdir(parents=True)
        (self.root / "birds/birds.toml").write_text("# The list\n", "utf-8")
        self.addCleanup(setattr, add, "API", add.API)
        add.API = self.root.as_uri()

    def reply(self, number, licenses=("cc-by",), taxon="Test Bird", person="Test Person"):
        """Saves a made-up reply for one link, with a photo for each license."""
        photos = []
        for count, code in enumerate(licenses, 1):
            folder = self.root / f"{number}-{count}"
            folder.mkdir()
            (folder / "square.jpg").write_text("small photo")
            (folder / "large.jpg").write_text(f"large photo {count}")
            photos.append({"license_code": code, "url": f"{folder.as_uri()}/square.jpg?123"})
        if isinstance(taxon, str):
            taxon = {"name": "Testus birdus", "preferred_common_name": taxon}
        seen = {"taxon": taxon, "user": {"name": person, "login": "test_login"}, "photos": photos}
        (self.root / str(number)).write_text(json.dumps({"results": [seen]}), "utf-8")

    def add(self, *args):
        """Exit code and printed text in one string."""
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            code = add.main(*args, root=self.root)
        return f"exit {code}\n{printed.getvalue()}"

    def check(self, name, *runs):
        """Compares the runs, the list after, and every saved photo."""
        got = "\n".join([*runs, "==== birds.toml ====",
                         (self.root / "birds/birds.toml").read_bytes().decode(),
                         "==== photos ====",
                         *(f"{photo.name}: {photo.read_text()}"
                           for photo in sorted((self.root / "birds/photos").iterdir())), ""])
        path = HERE / "golden" / f"{name}.txt"
        if os.environ.get("REFRESH_GOLDEN"):
            path.write_bytes(got.encode())
        self.assertEqual(got, path.read_bytes().decode())

    def test_adds_the_photo_and_the_entry(self):
        self.reply(1)
        self.reply(2, ["cc-by-nc", "cc-by-sa"], "Tester's Bird")
        self.reply(3, ["cc0"], 'Té "Quoted" Bird', person="")
        self.reply(4, taxon={"name": "Testus birdus"}, person="Tést Person")
        self.check("add", self.add(LINK + "1"), self.add(LINK + "2?tab=x", 2),
                   self.add(LINK + "3"), self.add(LINK + "4"))

    def test_leaves_everything_alone_when_it_cant_add(self):
        self.reply(1)
        self.reply(2, ["cc-by-nc"], "No Selling Bird")
        self.reply(3, [None], "Reserved Bird")
        self.reply(4, taxon=None)
        self.reply(5)
        self.reply(6, [], "No Photo Bird")
        (self.root / "7").write_text('{"results": []}')
        self.check("add_refused", self.add(LINK + "1"), self.add(LINK + "2"),
                   self.add(LINK + "3"), self.add(LINK + "4"), self.add(LINK + "5"),
                   self.add(LINK + "6"), self.add(LINK + "7"), self.add(LINK + "1", 2),
                   self.add(LINK + "1", 0), self.add("https://example.com/bird"))


if __name__ == "__main__":
    unittest.main()
