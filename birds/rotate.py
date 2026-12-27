"""Puts the next 3 birds in the README, and draws a card for each one.

Finds the last bird showing now and keeps going from there.
Every run counts as a week, manual ones too.
"""

import base64
import mimetypes
import re
import sys
import tomllib
from html import escape
from pathlib import Path
from textwrap import wrap
from urllib.parse import quote, unquote

ROOT = Path(__file__).resolve().parent.parent
START, END = "<!-- birds:start -->", "<!-- birds:end -->"
FIELDS = ("species", "photo", "photographer", "license", "source")
PHOTOS = "birds/photos"
CARDS = "birds/cards"
SLOTS = "assets/trail"
SPOT = "<!-- card -->"    # where the card goes in a slot image
PINNED = [(240, 1224, -2.5, "#f7d774"), (468, 1218, 1.5, "#ff9a8b"), (696, 1226, -1.5, "#c8a2f5")]    # x, y, tilt, pin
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
    cards = [card_name(bird.get("photo") or "") for bird in birds]
    # Last bird got taken off the list? Use the one before it.
    last = next((cards.index(c) for c in reversed(shown) if c in cards), -1)
    in_order = birds[last + 1:] + birds[:last + 1]
    return [bird for bird in in_order if bird in ready][:SHOW]


def slot_file(slot: int, root: Path) -> Path:
    return root / SLOTS / f"slot-{slot}.svg"


def slot_problem(slot: int, root: Path) -> str:
    """What's missing from the slot image. Blank = good to go."""
    file = slot_file(slot, root)
    if not file.is_file():
        return f"{file.name} isn't in {SLOTS}"
    if SPOT not in file.read_text("utf-8"):
        return f"{SLOTS}/{file.name} has no {SPOT}"
    return ""


def card(bird: dict, slot: int, root: Path) -> str:
    """The photo, cropped to 3:2, with the name and credit under it, pinned to its piece of the trail map."""
    photo = root / PHOTOS / bird["photo"]
    kind = mimetypes.guess_type(photo.name)[0] or "image/jpeg"
    data = base64.b64encode(photo.read_bytes()).decode()
    license_ = bird["license"].replace(" ", "\u00a0")    # so it never splits across lines
    credit = wrap(f"Photo by {bird['photographer']}, {license_}", 38)
    lines = "".join(f'<text x="18" y="{226 + 17 * row}" font-size="13" fill="#a3a9b2">{escape(line)}</text>'
                    for row, line in enumerate(credit))
    x, y, tilt, pin = PINNED[slot - 1]
    drawn = (f'<g transform="translate({x} {y}) rotate({tilt})">'
             f'<svg x="-107" y="-103" width="214" height="205" viewBox="0 0 272 260" '
             f'font-family="Inter, system-ui, Segoe UI, sans-serif">'
             f'<clipPath id="c"><rect x="4" width="264" height="256" rx="6"/></clipPath>'
             f'<g clip-path="url(#c)"><rect x="4" width="264" height="256" fill="#1a1c21"/>'
             f'<image x="4" width="264" height="176" preserveAspectRatio="xMidYMid slice" '
             f'href="data:{kind};base64,{data}"/></g>'
             f'<rect x="4.5" y="0.5" width="263" height="255" rx="6" fill="none" stroke="#2c2f36"/>'
             f'<text x="18" y="204" font-size="16" font-weight="600" fill="#e8eaed">{escape(bird["species"])}</text>'
             f'{lines}</svg><circle cy="-101" r="7" fill="{pin}" stroke="#111215" stroke-width="2"/></g>')
    return slot_file(slot, root).read_text("utf-8").replace(SPOT, drawn)


def card_name(photo: str) -> str:
    return Path(photo).stem + ".svg"


def block(birds: list[dict]) -> str:
    # No spaces or line breaks between them, or the row wraps
    cards = []
    for bird in birds:
        alt = escape(f"{bird['species']}, photo by {bird['photographer']}, {bird['license']}")
        cards.append(f'<a href="{escape(bird["source"])}"><img align="top" src="{CARDS}/{quote(card_name(bird["photo"]))}" '
                     f'width="26.9503%" alt="{alt}"></a>')
    return "".join(cards)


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

    missing = [why for slot in range(1, SHOW + 1) if (why := slot_problem(slot, root))]
    if missing:
        print("\n".join([*missing, "README not changed."]))
        return 1

    shown = [unquote(name) for name in re.findall(rf'src="{CARDS}/([^"]+)"', old)]
    picked = next_birds(birds, ready, shown)
    folder = root / CARDS
    folder.mkdir(exist_ok=True)
    for last_week in folder.glob("*.svg"):
        last_week.unlink()
    for slot, bird in enumerate(picked, 1):
        (folder / card_name(bird["photo"])).write_bytes(card(bird, slot, root).encode("utf-8"))
    readme.write_bytes((before + start + block(picked) + end + after).encode("utf-8"))
    print("Now showing: " + ", ".join(bird["species"] for bird in picked))
    return 0


if __name__ == "__main__":
    sys.exit(main())
