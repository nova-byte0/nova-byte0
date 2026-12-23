"""Puts Swale's last 3 releases in the README, between the two releases comments.

Reads a checkout of Swale. The versions come from CHANGELOG.md and the names from docs/sprints.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
START, END = "<!-- releases:start -->", "<!-- releases:end -->"
URL = "https://github.com/nova-byte0/Swale/releases"
SHOW = 3
LINES = 2       # changelog lines shown for each release


def read_changelog(text: str) -> list[tuple[tuple[int, int, int], list[str]]]:
    """Every version and its lines, newest first. Unreleased is left out."""
    found = []
    for part in re.split(r"^## ", text, flags=re.M)[1:]:
        if version := re.match(r"\[(\d+)\.(\d+)\.(\d+)\]", part):
            lines = re.findall(r"^- (.+)$", part, flags=re.M)
            found.append((tuple(int(n) for n in version.groups()), lines))
    return sorted(found, reverse=True)


def name(swale: Path, major: int, minor: int) -> str:
    """The sprint's name from its heading, or "" if there's no note for it."""
    for note in sorted((swale / "docs/sprints").glob(f"v{major}.{minor}-*.md")):
        if heading := re.search(r"^# v[\d.]+ (.+)$", note.read_text("utf-8"), flags=re.M):
            return heading[1].strip()
    return ""


def cell(text: str) -> str:
    return text.replace("|", "\\|")


def link(version: tuple[int, int, int], label: str) -> str:
    return f"[{label}]({URL}/tag/v{'.'.join(map(str, version))})"


def table(versions: list, swale: Path) -> str:
    """One row for each release. Its patches go in the last column."""
    rows = ["| Release | What shipped | What changed after |", "| --- | --- | --- |"]
    for version, lines in [v for v in versions if v[0][2] == 0][:SHOW]:
        major, minor, _ = version
        title = name(swale, major, minor)
        patches = [v for v in reversed(versions) if v[0][:2] == (major, minor) and v[0][2] and v[1]]
        after = [f"{link(v, 'v' + '.'.join(map(str, v)))} {cell(changed[0])}" for v, changed in patches]
        rows.append(f"| {link(version, f'v{major}.{minor}')}{f'<br>**{cell(title)}**' if title else ''} "
                    f"| {'<br>'.join(cell(line) for line in lines[:LINES])} | {'<br>'.join(after)} |")
    return "\n".join(["", *rows, "", ""])


def main(swale: Path, root: Path = ROOT) -> int:
    readme = root / "README.md"
    before, start, rest = readme.read_bytes().decode("utf-8").partition(START)
    _, end, after = rest.partition(END)
    if not end:
        print(f"README.md needs {START} and then {END}. Left it alone.")
        return 1
    versions = read_changelog((swale / "CHANGELOG.md").read_text("utf-8"))
    if not any(version[2] == 0 for version, _ in versions):
        print("No releases in the changelog. README not changed.")
        return 1
    readme.write_bytes((before + start + table(versions, swale) + end + after).encode("utf-8"))
    print("Newest release: v" + ".".join(map(str, versions[0][0])))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 releases/update.py path/to/Swale")
    sys.exit(main(Path(sys.argv[1])))
