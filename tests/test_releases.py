"""Checks the release table with a made-up changelog."""

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "releases"))
import update

CHANGELOG = """# Changelog

## [Unreleased]

- not out yet

## [0.10.1]

### Fixed

- fixed a | b

## [0.10.0]

### Added

- ten one
- ten two
- ten three

## [0.9.0]

- nine

## [0.8.2]

- eight again

## [0.8.1]

- eight fix

## [0.8.0]

- eight

## [0.7.0]

- seven
"""


class ReleaseTable(unittest.TestCase):
    def run_it(self, changelog=CHANGELOG, readme="top\n<!-- releases:start -->old<!-- releases:end -->\nbottom\n"):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            root, swale = Path(folder) / "root", Path(folder) / "swale"
            (swale / "docs/sprints").mkdir(parents=True)
            root.mkdir()
            (swale / "docs/sprints/v0.10-ten.md").write_text("---\nrelease: v0.10\n---\n\n# v0.10 Ten things\n")
            (swale / "CHANGELOG.md").write_text(changelog)
            (root / "README.md").write_text(readme)
            code = update.main(swale, root)
            return code, (root / "README.md").read_text()

    def test_table(self):
        url = update.URL + "/tag/"
        code, text = self.run_it()
        self.assertEqual(code, 0)
        self.assertEqual(text, f"""top
<!-- releases:start -->
| Release | What shipped | What changed after |
| --- | --- | --- |
| [v0.10]({url}v0.10.0)<br>**Ten things** | ten one<br>ten two | [v0.10.1]({url}v0.10.1) fixed a \\| b |
| [v0.9]({url}v0.9.0) | nine |  |
| [v0.8]({url}v0.8.0) | eight | [v0.8.1]({url}v0.8.1) eight fix<br>[v0.8.2]({url}v0.8.2) eight again |

<!-- releases:end -->
bottom
""")

    def test_left_alone(self):
        for changelog, readme in [("# Changelog\n", "<!-- releases:start --><!-- releases:end -->"),
                                  (CHANGELOG, "<!-- releases:start --> no end")]:
            with self.subTest(readme=readme):
                self.assertEqual(self.run_it(changelog, readme), (1, readme))


if __name__ == "__main__":
    unittest.main()
