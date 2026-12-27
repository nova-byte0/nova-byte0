"""Draws the trail map and cuts it into the images the README stacks.

    python draw_trail.py OUT_FOLDER

Standard library only. All positions are in a 846 x 2560 drawing.
"""

import math
import sys
from html import escape
from pathlib import Path
from textwrap import wrap

W, H = 846, 2560
FONT = "Inter, system-ui, Segoe UI, sans-serif"

BG, PANEL, FACE, LINE, MUTED = "#111215", "#1a1c21", "#22252b", "#2c2f36", "#6b717c"
TEXT, BODY, SOFT = "#e8eaed", "#c3c8cf", "#a3a9b2"
GOLD, CORAL, LILAC = "#f7d774", "#ff9a8b", "#c8a2f5"    # trail gradient, top to bottom
VIOLET = "#b18cff"    # warning, "If it fails", "You are here"
TREE = "#5a8f78"

# Bezier pieces: the first starts with its x, y, then every piece is two control points and an end.
WALKED = [(62, 160, 62, 215, 50, 250, 50, 310), (50, 490, 798, 362, 798, 535), (798, 637, 798, 738, 798, 840),
          (798, 1010, 50, 920, 50, 1090), (50, 1150, 64, 1205, 64, 1265), (64, 1325, 50, 1380, 50, 1440),
          (50, 1455, 50, 1470, 50, 1480), (50, 1535, 95, 1575, 150, 1575), (340, 1575, 530, 1575, 720, 1575),
          (761.4, 1575, 795, 1608.6, 795, 1650), (795, 1691.4, 761.4, 1725, 720, 1725),
          (530, 1725, 340, 1725, 150, 1725), (95, 1725, 50, 1770, 50, 1825), (50, 1870, 50, 1915, 50, 1955),
          (50, 2015, 99, 2064, 160, 2064), (173, 2064, 187, 2064, 200, 2064)]
AHEAD = [(200, 2064, 221, 2064, 238, 2081, 238, 2102), (238, 2123, 221, 2140, 200, 2140),
         (180, 2140, 160, 2140, 145, 2140), (92, 2140, 50, 2182, 50, 2235), (50, 2295, 50, 2355, 50, 2412),
         (50, 2467, 95, 2512, 150, 2512), (290, 2512, 430, 2512, 570, 2512), (690, 2512, 738, 2505, 738, 2462),
         (738, 2400, 570, 2446, 570, 2382), (570, 2322, 724, 2362, 724, 2302), (724, 2250, 648, 2285, 648, 2232),
         (648, 2200, 672, 2175, 690, 2142)]

# Contour lines fade behind these: x, y, width, height
QUIET = [(20, 20, 520, 115), (120, 213, 640, 160), (20, 448, 710, 130), (20, 643, 710, 285), (120, 1020, 690, 70),
         (120, 1395, 650, 105), (90, 1585, 670, 50), (90, 1735, 670, 50), (110, 2185, 430, 185)]

BIRD_TOP, BIRD_BOTTOM = 1096, 1346
SLOTS = [(126, 1224, -2.5, GOLD), (354, 1218, 1.5, CORAL), (582, 1226, -1.5, LILAC)]    # left, middle y, tilt, pin

# name: x, y, width, height
PIECES = {"top": (0, 0, 846, 496), "project": (0, 496, 732, 90), "project-side": (732, 496, 114, 90),
          "skills": (0, 586, 846, 510), "birds-left": (0, BIRD_TOP, 126, 250),
          **{f"slot-{n}": (x, BIRD_TOP, 228, 250) for n, (x, *_) in enumerate(SLOTS, 1)},
          "birds-right": (810, BIRD_TOP, 36, 250), "ai": (0, 1346, 846, 970),
          # GitHub's lines are at least 24px tall, so a shorter row would leave a gap under it on a phone
          "linkedin": (0, 2316, 360, 68), "linkedin-side": (360, 2316, 486, 68), "mountain": (0, 2384, 846, 176)}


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


def contours():
    """(top, bottom, svg) for each line, so a piece can skip the ones it doesn't show."""
    step = 9
    grid = [[height(i * step, j * step) for i in range(W // step + 2)] for j in range(H // step + 2)]
    found = []
    for n in range(19):
        level = -4 + .45 * n
        color = (GOLD, CORAL, LILAC)[max(0, min(2, int((level + 3) / 2)))]
        width, opacity = (1.5, .26) if n % 5 == 0 else (1, .15)
        for line, closed in contour(level, grid, step):
            path = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in line) + ("Z" if closed else "")
            found.append((min(y for _, y in line), max(y for _, y in line),
                          f'<path d="{path}" stroke="{color}" stroke-width="{width}" opacity="{opacity}"/>'))
    return found


def text(x, y, words, size=17, weight=400, fill=BODY, anchor="start", halo=True, extra=""):
    # The halo is a dark outline that keeps lines from running through the letters
    edge = f' stroke="{BG}" stroke-width="6" stroke-linejoin="round" paint-order="stroke"' if halo else ""
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}"{edge}{extra}>{escape(words, quote=False)}</text>')


def heading(x, y, words):
    return text(x, y, words, 26, 600, TEXT)


def paragraph(x, y, words, letters=74):
    return "".join(text(x, y + 26 * row, line) for row, line in enumerate(wrap(words, letters)))


def link(x, y, words, width):
    # textLength keeps the words as wide as the underline in any font. It breaks up letters that have a halo.
    return (text(x, y, words, 17, 600, LILAC, halo=False, extra=f' textLength="{width}"')
            + f'<path d="M{x} {y + 6}h{width}" stroke="{LILAC}"/>')


def tree(x, y, size=1):
    return (f'<g transform="translate({x} {y}) scale({size})"><path d="M0 0v-8" stroke="{MUTED}" stroke-width="3"/>'
            f'<path d="M-11 -7h22L5 -18h4L0 -36L-9 -18h4Z" fill="{TREE}"/></g>')


def bezier(pieces):
    first = pieces[0]
    return (f"M{first[0]} {first[1]}C" + " ".join(map(str, first[2:]))
            + "".join("C" + " ".join(map(str, piece)) for piece in pieces[1:]))


def trail_x(y):
    """Where the trail first reaches this height, so the stops sit on it."""
    x0, y0 = WALKED[0][:2]
    for x1, y1, x2, y2, x3, y3 in [WALKED[0][2:], *WALKED[1:]]:
        for n in range(401):
            k = n / 400
            a, b, c, d = (1 - k) ** 3, 3 * k * (1 - k) ** 2, 3 * k * k * (1 - k), k ** 3
            if a * y0 + b * y1 + c * y2 + d * y3 >= y:
                return round(a * x0 + b * x1 + c * x2 + d * x3, 1)
        x0, y0 = x3, y3


def trail_color(y):
    k = max(0, min(1, (y - 160) / 2300)) * 2
    a, b, k = (GOLD, CORAL, k) if k < 1 else (CORAL, LILAC, k - 1)
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k):02x}" for i in (1, 3, 5))


def scenery():
    """Compass, mountain, trail and trees, in the order they stack."""
    out = (f'<g transform="translate(762 92)"><circle r="44" fill="{BG}" stroke="{LINE}" stroke-width="2"/>'
           f'<circle r="36" fill="none" stroke="{MUTED}" stroke-dasharray="1 8.42"/>'
           f'<path d="M0 -31L7 0H-7Z" fill="{LILAC}"/><path d="M0 31L7 0H-7Z" fill="{MUTED}"/></g>')
    out += text(762, 38, "N", 14, 600, TEXT, "middle")
    out += (f'<path d="M290 2560L455 2412L560 2500L640 2420L846 2560Z" fill="{PANEL}"/>'
            f'<path d="M375 2560L690 2140L846 2300V2560Z" fill="{FACE}"/>'
            f'<path d="M690 2140L846 2300V2560H740L708 2400L738 2290Z" fill="{PANEL}"/>'
            f'<path d="M690 2140L652 2190L668 2184L682 2202L700 2181L720 2198L741 2192Z" fill="{TEXT}" opacity=".85"/>'
            f'<path d="M375 2560L690 2140L846 2300" fill="none" stroke="{MUTED}" stroke-width="1.5"/>')
    walked, ahead = bezier(WALKED), bezier(AHEAD)
    out += (f'<g fill="none" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="{walked}" stroke="{BG}" stroke-width="13"/><path d="{walked}" stroke="url(#t)" stroke-width="5"/>'
            f'<path d="{ahead}" stroke="{BG}" stroke-width="10"/>'
            f'<path d="{ahead}" stroke="url(#t)" stroke-width="4" stroke-dasharray="1 10"/></g>')
    for spot in [(470, 2556, .8), (496, 2558, .65), (655, 2552), (682, 2556, .8), (786, 2548), (812, 2554, .8)]:
        out += tree(*spot)
    for number, y in enumerate((240, 480, 668, 1040, 1420), 1):
        x = trail_x(y)
        out += f'<circle cx="{x}" cy="{y}" r="18" fill="{BG}" stroke="{trail_color(y)}" stroke-width="3"/>'
        out += text(x, y + 6, str(number), 17, 600, TEXT, "middle", False)
    return out


def words():
    out = text(50, 84, "Nova Perry", 50, 600, TEXT)
    out += text(52, 116, "Production support, moving into software engineering", 18, fill=SOFT)

    out += heading(130, 249, "Why I code")
    out += paragraph(130, 283, "Coding feels like solving a puzzle to me, and the best part is when I finally get to see "
                     "my logic work. I also have a personal rule that if I have to do a task more than 3 times, it should "
                     "be automated in some way. I work in production support, so that comes up a lot.")

    out += heading(40, 483, "Projects") + link(40, 519, "Weekly birds", 107)
    out += paragraph(40, 549, "The script that changes the birds on this page every Monday. If a bird is missing its "
                     "photo or credit, it gets skipped.", 76)

    out += heading(40, 677, "What I work with")
    for row, (name, use, color) in enumerate([
            ("Python", "The script behind the birds below", GOLD),
            ("SQL", "T-SQL lookups that check data before it's imported", CORAL),
            ("PowerShell", "Automating the work I'd do more than 3 times", LILAC)]):
        y = 724 + row * 46
        out += text(40, y, name, 23, 600, color) + text(210, y, use) + f'<path d="M40 {y + 17}H716" stroke="{LINE}"/>'
    for row, (label, tools) in enumerate([
            ("Business systems", "Dynamics 365 F&O, Azure Data Factory"),
            ("Shipping it", "Azure, Docker, Linux, Azure DevOps Pipelines, Git"),
            ("Also writing", "JavaScript, TypeScript, Java")]):
        out += text(40, 864 + row * 29, label, 15, fill=SOFT) + text(210, 864 + row * 29, tools, 16, fill=TEXT)

    out += heading(130, 1049, "This week at the feeder")
    out += text(130, 1079, "I love way too many birds to pick a favorite, so three new ones show up every Monday.", 16)
    out += text(130, 1364, "Photos are cropped to fit. Click one to see the original.", 13, fill=SOFT)

    out += heading(130, 1429, "How I work with AI")
    out += paragraph(130, 1461, "I use AI as a tool. It should not replace human orchestration or decision making, only "
                     "inform and produce results I can verify.")
    out += (f'<path d="M428 1710C470 1672 618 1672 660 1706" fill="none" stroke="{VIOLET}" stroke-width="2" '
            f'stroke-dasharray="6 5"/><path d="M664 1711l-12 -4l8 -8Z" fill="{VIOLET}"/>')
    out += text(545, 1672, "If it fails", 14, fill=VIOLET, anchor="middle")
    for x, y, step, what, mine in [
            (170, 1575, "Request", "Work that needs automating", True),
            (420, 1575, "Design", "Claude and I finish it first", True),
            (670, 1575, "Issues", "One block each, with a gate", True),
            (670, 1725, "Build", "Claude Code, one PR per issue", False),
            (420, 1725, "Test", "Actions, then my sandbox", True),
            (170, 1725, "Merge", "Release and changelog", True)]:
        fill, edge = (TEXT, BG) if mine else (BG, TEXT)    # hollow dot = Claude Code's step
        out += f'<circle cx="{x}" cy="{y}" r="9" fill="{fill}" stroke="{edge}" stroke-width="3"/>'
        out += text(x, y + 32, step, 18, 600, TEXT, "middle") + text(x, y + 53, what, 14, anchor="middle")

    out += f'<rect x="130.5" y="1826.5" width="676" height="100" rx="6" fill="{PANEL}" stroke="{VIOLET}"/>'
    out += text(152, 1860, "Check the output too", 18, 600, VIOLET, halo=False)
    out += text(152, 1886, "One D365 job will run backwards and still post without an error. That's why", 16, halo=False)
    out += text(152, 1910, "I test against known good results before anything merges.", 16, halo=False)
    out += (f'<path d="M295 1742V1826" stroke="{BG}" stroke-width="8"/>'
            f'<path d="M295 1742V1826" stroke="{VIOLET}" stroke-width="2"/>'
            f'<path d="M295 1704L316 1740H274Z" fill="{BG}" stroke="{VIOLET}" stroke-width="3" stroke-linejoin="round"/>')
    out += text(295, 1735, "!", 19, 600, VIOLET, "middle", False)

    out += (f'<g transform="translate(198 2063) scale(1.35)">'
            f'<path d="M-2 0v-7M4 0v-7" stroke="{VIOLET}" stroke-width="2"/>'
            f'<path d="M-26 -8L-10 -17C-7 -27 1 -31 7 -33C9 -40 19 -41 22 -34L30 -31L22 -29C22 -14 13 -5 1 -5'
            f'C-7 -5 -12 -8 -14 -11Z" fill="{TEXT}" stroke="{BG}" stroke-width="3" paint-order="stroke"/>'
            f'<path d="M-9 -15C-4 -10 6 -11 9 -21C3 -23 -5 -22 -9 -15Z" fill="{CORAL}"/>'
            f'<circle cx="16" cy="-34" r="1.7" fill="{BG}"/></g>')
    out += text(252, 2036, "You are here", 17, 600, VIOLET)

    out += f'<path d="M690 2142V2090" stroke="{TEXT}" stroke-width="3"/><path d="M690 2090l34 11l-34 11Z" fill="{LILAC}"/>'
    out += heading(100, 2222, "Where I'm headed")
    out += paragraph(100, 2256, "I'm moving into software engineering, and I'm working on my B.S. and M.S. at WGU with a "
                     "concentration in domain-driven design.", 47)
    return out + link(100, 2354, "Connect with me on LinkedIn", 237)


def piece(box, lines, art):
    x, y, width, tall = box
    shown = "".join(svg for top, bottom, svg in lines if bottom >= y - 2 and top <= y + tall + 2)
    quiet = "".join(f'<rect x="{a}" y="{b}" width="{c}" height="{d}"/>' for a, b, c, d in QUIET)
    whole = f'x="0" y="0" width="{W}" height="{H}"'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{tall}" '
            f'viewBox="{x} {y} {width} {tall}" font-family="{FONT}"><defs>'
            f'<filter id="b" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse" {whole}>'
            f'<feGaussianBlur stdDeviation="16"/></filter>'
            f'<linearGradient id="t" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="160" y2="2460">'
            f'<stop stop-color="{GOLD}"/><stop offset=".5" stop-color="{CORAL}"/><stop offset="1" stop-color="{LILAC}"/>'
            f'</linearGradient><mask id="m" maskUnits="userSpaceOnUse" {whole}><rect width="{W}" height="{H}" fill="#fff"/>'
            f'<g fill="#000" opacity=".8" filter="url(#b)">{quiet}</g></mask></defs>'
            f'<rect width="{W}" height="{H}" fill="{BG}"/>'
            f'<g fill="none" stroke-linejoin="round" mask="url(#m)">{shown}</g>{art}<!-- card --></svg>\n')


def main(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    lines, art = contours(), scenery() + words()
    for name, box in PIECES.items():
        (folder / f"{name}.svg").write_text(piece(box, lines, art), "utf-8", newline="\n")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
