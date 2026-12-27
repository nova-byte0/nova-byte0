"""Draws the blocks on the profile: project, skills, workflow, and the frames for the bird cards.

    python art/draw.py assets

One 45 degree fade runs across the whole page, so each block needs to know where it sits.
Moved a block or added a section? Update PLACES and run it again.
"""

import math
import sys
from html import escape
from pathlib import Path

FONT = "Inter, system-ui, Segoe UI, sans-serif"
BG, LINE = "#111215", "#2c2f36"
TEXT, BODY, SOFT = "#e8eaed", "#c3c8cf", "#a3a9b2"
FADE = ("#f7d774", "#ff9a8b", "#c8a2f5")    # gold, coral, lilac
START, END = 480, 2620    # x + y on the page where the fade starts and ends

# Left and top of each block on the page, in pixels, with the page 846 wide
PLACES = {"project": (0, 386), "skills": (0, 644), "workflow": (0, 1480),
          "card-1": (6, 1051), "card-2": (285, 1051), "card-3": (564, 1051)}

WIDTH = 846
CARD_WIDTH, CARD_HEIGHT, PHOTO_HEIGHT = 276, 280, 216


def height(x, y):
    """Made-up terrain for the contour lines."""
    return (1.6 * math.sin(x / 130 + y / 170) + 1.3 * math.sin(x / 95 - y / 140 + 1)
            + .9 * math.sin(x / 60 + y / 210 + 2) * math.cos(y / 85) + .6 * math.sin(y / 55 + x / 200))


def contour(level, grid, step):
    """Every line at one height, each as a list of points (marching squares)."""
    points, links = {}, {}
    for j in range(len(grid) - 1):
        for i in range(len(grid[0]) - 1):
            a, b, c, d = (i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)
            hits = []
            for p, q in ((a, b), (b, c), (d, c), (a, d)):
                u, v = grid[p[1]][p[0]], grid[q[1]][q[0]]
                if (u > level) != (v > level):
                    k = (level - u) / (v - u)
                    points[p, q] = ((p[0] + (q[0] - p[0]) * k) * step, (p[1] + (q[1] - p[1]) * k) * step)
                    hits.append((p, q))
            for one, two in zip(hits[::2], hits[1::2]):
                links.setdefault(one, []).append(two)
                links.setdefault(two, []).append(one)
    seen, lines = set(), []
    for start in sorted(links, key=lambda edge: len(links[edge])):    # open ends first
        if start in seen:
            continue
        line, here = [], start
        while here:
            seen.add(here)
            line.append(here)
            here = next((edge for edge in links[here] if edge not in seen), None)
        closed = len(line) > 2 and line[0] in links[line[-1]]
        lines.append(([points[edge] for edge in line], closed))
    return lines


def contours(width, tall, left, top, bold, thin):
    """Contour lines for one block. left and top pick the part of the terrain it shows."""
    step = 9
    grid = [[height(i * step + left, j * step + top) for i in range(width // step + 2)]
            for j in range(tall // step + 2)]
    out = ""
    for n in range(19):
        size, opacity = (1.5, bold) if n % 5 == 0 else (1, thin)
        for line, closed in contour(-4 + .45 * n, grid, step):
            path = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in line) + ("Z" if closed else "")
            out += f'<path d="{path}" stroke-width="{size}" opacity="{opacity}"/>'
    return f'<g fill="none" stroke="url(#fade)" stroke-linejoin="round">{out}</g>'


def fade(name):
    """The page's fade, moved to where this block sits."""
    left, top = PLACES[name]
    a, b = START / 2, END / 2
    return (f'<linearGradient id="fade" gradientUnits="userSpaceOnUse" x1="{a - left:g}" y1="{a - top:g}" '
            f'x2="{b - left:g}" y2="{b - top:g}"><stop stop-color="{FADE[0]}"/>'
            f'<stop offset=".5" stop-color="{FADE[1]}"/><stop offset="1" stop-color="{FADE[2]}"/></linearGradient>')


def text(x, y, words, size=17, weight=400, fill=BODY, anchor="start"):
    # The dark outline keeps lines from running through the letters
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" '
            f'stroke="{BG}" stroke-width="6" stroke-linejoin="round" paint-order="stroke">{escape(words, quote=False)}</text>')


def trail(path):
    return (f'<path d="{path}" fill="none" stroke="{BG}" stroke-width="12"/>'
            f'<path d="{path}" fill="none" stroke="url(#fade)" stroke-width="4"/>')


def block(name, tall, terrain, quiet, art):
    """A rounded panel with contour lines that fade out behind the quiet areas."""
    size = f'x="0" y="0" width="{WIDTH}" height="{tall}"'
    dim = "".join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}"/>' for x, y, w, h in quiet)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{tall}" viewBox="0 0 {WIDTH} {tall}" '
            f'font-family="{FONT}"><defs>{fade(name)}<clipPath id="panel"><rect {size} rx="6"/></clipPath>'
            f'<filter id="blur" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse" {size}>'
            f'<feGaussianBlur stdDeviation="22"/></filter><mask id="quiet" maskUnits="userSpaceOnUse" {size}>'
            f'<rect {size} fill="#fff"/><g fill="#000" opacity=".85" filter="url(#blur)">{dim}</g></mask></defs>'
            f'<g clip-path="url(#panel)"><rect {size} fill="{BG}"/>'
            f'<g mask="url(#quiet)">{contours(WIDTH, tall, 0, terrain, .42, .26)}</g>{art}</g></svg>\n')


def project():
    art = trail("M560 -10C560 60 640 40 690 78S740 150 856 128")
    art += text(40, 58, "Weekly birds", 24, 600, "url(#fade)")
    art += text(40, 92, "The script that changes the birds on this page every Monday.")
    art += text(40, 118, "If a bird is missing its photo or credit, it gets skipped.")
    art += text(40, 154, "Python, GitHub Actions, unit tests", 15, fill=SOFT)
    return block("project", 184, 300, [(20, 25, 520, 135)], art)


def skills():
    art = trail("M700 -10C700 50 784 60 784 144S716 240 716 306")
    for row, (name, use) in enumerate([("Python", "The script behind the birds below"),
                                       ("SQL", "T-SQL lookups that check data before it's imported"),
                                       ("PowerShell", "Automating the work I'd do more than 3 times")]):
        y = 54 + row * 48
        art += text(40, y, name, 24, 600, "url(#fade)") + text(220, y, use)
        art += f'<path d="M40 {y + 18}H680" stroke="{LINE}"/>'
    for row, (label, tools) in enumerate([("Business systems", "Dynamics 365 F&O, Azure Data Factory"),
                                          ("Shipping it", "Azure, Docker, Linux, Azure DevOps Pipelines, Git"),
                                          ("Also writing", "JavaScript, TypeScript, Java")]):
        art += text(40, 202 + row * 30, label, 15, fill=SOFT) + text(220, 202 + row * 30, tools, 16, fill=TEXT)
    return block("skills", 296, 560, [(20, 20, 650, 256)], art)


def workflow():
    art = trail("M-10 150C10 150 20 84 83 84H763C826 84 836 30 856 30")
    art += (f'<path d="M621 69C599 46 521 46 499 67" fill="none" stroke="{SOFT}" stroke-width="1.5" '
            f'stroke-dasharray="5 4"/><path d="M495 72l1 -11l8 6Z" fill="{SOFT}"/>')
    art += text(559, 42, "If it fails", 13, fill=SOFT, anchor="middle")
    for n, (step, one, two) in enumerate([
            ("Request", "Work that needs", "automating"), ("Design", "A full FDD before", "any coding"),
            ("Issues", "One block each,", "with a clear gate"), ("Build", "Claude Code,", "one PR per issue"),
            ("Test", "GitHub Actions,", "then my sandbox"), ("Merge", "Release and", "changelog")]):
        x = 83 + 136 * n
        fill, edge = (BG, TEXT) if step == "Build" else (TEXT, BG)    # hollow = Claude Code's step
        art += f'<circle cx="{x}" cy="84" r="8" fill="{fill}" stroke="{edge}" stroke-width="3"/>'
        art += text(x, 120, step, 17, 600, TEXT, "middle")
        art += text(x, 143, one, 13.5, anchor="middle") + text(x, 162, two, 13.5, anchor="middle")
    return block("workflow", 196, 1500, [(20, 104, 806, 70), (490, 24, 140, 40)], art)


def card(slot):
    """A bird card without the bird. rotate.py fills in the two comments."""
    left = (slot - 1) * CARD_WIDTH
    # One wave runs under all three photos
    edge = "M" + "L".join(f"{x} {PHOTO_HEIGHT + 6 * math.sin((left + x) / (3 * CARD_WIDTH) * 3 * math.pi):.1f}"
                          for x in range(4, CARD_WIDTH - 3, 4))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_WIDTH}" height="{CARD_HEIGHT}" '
            f'viewBox="0 0 {CARD_WIDTH} {CARD_HEIGHT}" font-family="{FONT}"><defs>{fade(f"card-{slot}")}'
            f'<clipPath id="card"><rect x="4" width="{CARD_WIDTH - 8}" height="276" rx="6"/></clipPath>'
            f'<clipPath id="caption"><path d="{edge}V{CARD_HEIGHT}H4Z"/></clipPath></defs>'
            f'<g clip-path="url(#card)"><!-- photo --><g clip-path="url(#caption)">'
            f'<rect width="{CARD_WIDTH}" height="{CARD_HEIGHT}" fill="{BG}"/>'
            f'{contours(CARD_WIDTH, CARD_HEIGHT, left, 1240, .4, .24)}</g>'
            f'<path d="{edge}" fill="none" stroke="url(#fade)" stroke-width="4"/></g>'
            f'<rect x="4.5" y="0.5" width="{CARD_WIDTH - 9}" height="275" rx="6" fill="none" stroke="{LINE}"/>'
            f'<!-- text --></svg>\n')


def main(folder):
    drawings = {"project": project(), "skills": skills(), "workflow": workflow(),
                **{f"card-{slot}": card(slot) for slot in (1, 2, 3)}}
    for name, svg in drawings.items():
        (Path(folder) / f"{name}.svg").write_text(svg, "utf-8", newline="\n")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
