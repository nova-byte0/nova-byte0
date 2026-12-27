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
FRAMES = "assets/card-{}.svg"    # empty cards, drawn by art/draw.py
PHOTO_MARK, TEXT_MARK = "<!-- photo -->", "<!-- text -->"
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


def frame_problem(root: Path) -> str:
    """What's missing from the empty cards. Blank = good to go."""
    for slot in range(1, SHOW + 1):
        frame = root / FRAMES.format(slot)
        if not frame.is_file():
            return f"{frame.name} isn't in assets"
        for mark in (PHOTO_MARK, TEXT_MARK):
            if mark not in frame.read_text("utf-8"):
                return f"{frame.name} has no {mark}"
    return ""


def card(bird: dict, slot: int, root: Path) -> str:
    """Puts the photo, name and credit in an empty card. Slot is 1 to 3, left to right."""
    photo = root / PHOTOS / bird["photo"]
    kind = mimetypes.guess_type(photo.name)[0] or "image/jpeg"
    data = base64.b64encode(photo.read_bytes()).decode()
    image = (f'<image x="4" width="268" height="224" preserveAspectRatio="xMidYMid slice" '
             f'href="data:{kind};base64,{data}"/>')

    license_ = bird["license"].replace(" ", "\u00a0")    # so it never splits across lines
    credit = wrap(f"Photo by {bird['photographer']}, {license_}", 43)
    name_y, credit_y = (241, 260) if len(credit) == 1 else (239, 254)
    name_size = 16 if len(bird["species"]) <= 24 else 14
    # Dark outline, so the lines behind don't run through the letters
    outline = 'stroke="#111215" stroke-width="5" stroke-linejoin="round" paint-order="stroke"'
    words = (f'<text x="18" y="{name_y}" font-size="{name_size}" font-weight="600" fill="url(#fade)" '
             f'{outline}>{escape(bird["species"])}</text>')
    for row, line in enumerate(credit):
        words += (f'<text x="18" y="{credit_y + 14 * row}" font-size="12" fill="#a3a9b2" '
                  f'{outline}>{escape(line)}</text>')

    frame = (root / FRAMES.format(slot)).read_text("utf-8")
    return frame.replace(PHOTO_MARK, image).replace(TEXT_MARK, words)


def card_name(photo: str) -> str:
    return Path(photo).stem + "-card.svg"


def block(birds: list[dict]) -> str:
    # Fixed width, so they stack on a phone instead of shrinking.
    cards = []
    for bird in birds:
        alt = escape(f"{bird['species']}, photo by {bird['photographer']}, {bird['license']}")
        cards.append(f'<a href="{escape(bird["source"])}"><img src="{CARDS}/{quote(card_name(bird["photo"]))}" '
                     f'width="276" alt="{alt}"></a>')
    return "\n".join(["", '<p align="center">', *cards, "</p>", ""])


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

    if why := frame_problem(root):
        print(f"Can't draw the cards, {why}. README not changed.")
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
