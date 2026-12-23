"""Puts the next 3 birds in the README.

Finds the last bird showing now and keeps going from there.
Every run counts as a week, manual ones too.
"""

import re
import sys
import tomllib
from html import escape
from pathlib import Path
from urllib.parse import quote, unquote

ROOT = Path(__file__).resolve().parent.parent
START, END = "<!-- birds:start -->", "<!-- birds:end -->"
FIELDS = ("species", "photo", "photographer", "license", "source")
PHOTOS = "birds/photos"
SHOW = 3


def problem(bird: dict, root: Path) -> str:
    """What's missing from the entry. Blank = good to go."""
    for field in FIELDS:
        if not str(bird.get(field, "")).strip():
            return f"no {field}"
    if not (root / PHOTOS / bird["photo"]).is_file():
        return f"{bird['photo']} isn't in {PHOTOS}"
    return ""


def next_birds(birds: list[dict], ready: list[dict], shown: list[str]) -> list[dict]:
    photos = [bird.get("photo") for bird in birds]
    # Last bird got taken off the list? Use the one before it.
    last = next((photos.index(p) for p in reversed(shown) if p in photos), -1)
    in_order = birds[last + 1:] + birds[:last + 1]
    return [bird for bird in in_order if bird in ready][:SHOW]


def block(birds: list[dict]) -> str:
    # Separate rows for photos and credits. The photos aren't all the same height.
    photos, credits = [], []
    for bird in birds:
        species, photographer, license_, source = (
            escape(bird[f]) for f in ("species", "photographer", "license", "source"))
        photos.append(f'<td align="center" width="33%"><img src="{PHOTOS}/{quote(bird["photo"])}" '
                      f'width="240" alt="{species}"></td>')
        credits.append(f'<td align="center"><b>{species}</b><br><sub>Photo by '
                       f'<a href="{source}">{photographer}</a>, {license_}</sub></td>')
    rows = [line for cells in (photos, credits) for line in ("<tr>", *cells, "</tr>")]
    return "\n".join(["", "<table>", *rows, "</table>", ""])


def main(root: Path = ROOT) -> int:
    readme = root / "README.md"
    before, start, rest = readme.read_bytes().decode("utf-8").partition(START)
    old, end, after = rest.partition(END)
    if not end:
        print(f"README.md needs {START} and {END}, in that order.")
        return 1

    birds = tomllib.loads((root / "birds/birds.toml").read_text("utf-8")).get("bird", [])
    ready = []
    for number, bird in enumerate(birds, 1):
        if why := problem(bird, root):
            print(f"Skipping bird {number} ({bird.get('species') or 'no name'}): {why}")
        else:
            ready.append(bird)
    if len(ready) < SHOW:
        print(f"Not enough birds, {len(ready)} of {SHOW}. README not changed.")
        return 1

    shown = [unquote(photo) for photo in re.findall(rf'src="{PHOTOS}/([^"]+)"', old)]
    picked = next_birds(birds, ready, shown)
    readme.write_bytes((before + start + block(picked) + end + after).encode("utf-8"))
    print("Now showing: " + ", ".join(bird["species"] for bird in picked))
    return 0


if __name__ == "__main__":
    sys.exit(main())
