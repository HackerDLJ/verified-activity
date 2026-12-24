"""The animated badge: contribution squares burst from the centre, then the check, bar and score light up."""

from __future__ import annotations

import math
import random
import re
from html import escape

DIGITS = {
    "0": "01110 10001 10001 10001 10001 10001 01110", "1": "010 110 010 010 010 010 111",
    "2": "01110 10001 00001 00110 01000 10000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "10010 10010 10010 11111 00010 00010 00010", "5": "11111 10000 10000 11110 00001 00001 11110",
    "6": "01110 10000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00010 00100 00100 00100",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00001 01110",
}
ICONS = {
    "green": "0000000 0000001 0000011 1000110 1101100 0111000 0010000",
    "amber": "0000000 0000000 0000000 0111110 0111110 0000000 0000000",
    "red": "0000000 0100010 0010100 0001000 0010100 0100010 0000000",
    "grey": "0000000 0000000 0000000 0101010 0000000 0000000 0000000",
}
SHADES = {  # four shades, then the colour of the passing light
    "green": ("#26a641", "#39d353", "#2ea043", "#4ae168", "#d6ffe0"),
    "amber": ("#9e6a03", "#d29922", "#bb8009", "#e3b341", "#fff3cf"),
    "red": ("#da3633", "#f85149", "#c93c37", "#ff7b72", "#ffe3e0"),
    "grey": ("#6e7681", "#8b949e", "#6e7681", "#8b949e", "#c9d1d9"),
}
LIGHT_MODE = {  # each colour of the dark badge, and what it becomes on white
    "#0d1117": "#ffffff", "#171e27": "#eef1f4", "#0e1319": "#e4e9ee", "#11161d": "#eaedf1", "#141a22": "#f3f5f7",
    "#28313d": "#cdd5dd", "#30363d": "#c5ced8", "#f0f6fc": "#0d1117", "#a9b3bf": "#57606a",
    "#26a641": "#1f883d", "#39d353": "#2da44e", "#2ea043": "#1a7f37", "#4ae168": "#37b35a", "#d6ffe0": "#0a4f22",
    "#9e6a03": "#9a6700", "#d29922": "#bf8700", "#bb8009": "#9a6700", "#e3b341": "#bf8700", "#fff3cf": "#633c01",
    "#ff7b72": "#cf222e", "#ffe3e0": "#82071e", "#c9d1d9": "#424a53",
}
STEP, ROWS, BAR = 7, 13, 20  # every square in the badge sits on this one grid
GRID, EMPTY = "#171e27", "#28313d"
GREYS = ("#0e1319", "#11161d", "#141a22")  # mixed into the grid so that it looks alive, not printed
STYLE = """
.b{fill-opacity:0;animation:b 9s linear infinite}
@keyframes b{1.3%{fill-opacity:1}9%,to{fill-opacity:0}}
.k{animation:k 9s ease-out infinite}@keyframes k{0%,5%{opacity:0}14.4%,97%{opacity:1}to{opacity:0}}
.on{animation:i 9s ease-out infinite backwards}
@keyframes i{0%{fill-opacity:0}5%,76%{fill-opacity:1}80%,to{fill-opacity:0}}
.w{fill:LIGHT;fill-opacity:0;animation:w 9s ease-out infinite}
@keyframes w{2.7%{fill-opacity:1}10.6%,to{fill-opacity:0}}
.l{stroke-dasharray:0 100;animation:l 9s ease-in-out infinite}
@keyframes l{0%{stroke-dasharray:0 100;stroke-dashoffset:0;opacity:1}16%{stroke-dasharray:22 78}
37.3%{stroke-dasharray:0 100;stroke-dashoffset:-100;opacity:1}
38%,to{stroke-dasharray:0 100;stroke-dashoffset:-100;opacity:0}}
text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}
.t{font-size:15px;font-weight:600;fill:#f0f6fc}.v{font-size:11.5px;fill:#a9b3bf}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}
""".replace("\n", "")


def _square(column: int, row: int) -> str:
    """A whole grid cell. The mesh laid over the top gives every one of them the same gaps and corners."""
    return f"M{column * STEP} {row * STEP}h7v7h-7z"


def _paint(path: str, colour: str) -> str:
    return f'<path d="{path}" fill="{colour}"/>'


def _greys(columns: int) -> str:
    chance, paths = random.Random(11), [""] * len(GREYS)
    for column in range(columns):
        for row in range(ROWS):
            pick = chance.random()  # some stay as they are and the rest go darker, never brighter
            if pick < .62:
                paths[0 if pick < .26 else 1 if pick < .44 else 2] += _square(column, row)
    return "".join(_paint(path, grey) for path, grey in zip(paths, GREYS, strict=True))


def _burst(columns: int, shades: tuple[str, ...]) -> str:
    """One path per ring and shade, so that hundreds of squares stay light."""
    chance, rings = random.Random(7), {}
    for column in range(columns):
        for row in range(ROWS):
            if chance.random() < .58:
                away = math.hypot(column + .5 - columns / 2, (row + .5 - ROWS / 2) * 1.25) / (columns / 2)
                key = (round(away * 16), chance.randrange(3))
                rings[key] = rings.get(key, "") + _square(column, row)
    return "".join(f'<path d="{path}" fill="{shades[shade]}" class="b" '
                   f'style="animation-delay:{ring * 62 + shade * 55}ms"/>'
                   for (ring, shade), path in sorted(rings.items()))


def draw(score: int | None, verdict: str, tone: str) -> str:
    shades, scored = SHADES[tone], score is not None
    digits = [DIGITS[d].split() for d in str(score)] if scored else []
    text, number = 11, 11 + BAR + 2  # the columns where the words and the score start
    end = number + sum(len(glyph[0]) + 1 for glyph in digits)
    columns = end + 6 if digits else number
    width, height = columns * STEP, ROWS * STEP
    lit: dict[int, list[int]] = {}
    empty = ""

    for row, line in enumerate(ICONS[tone].split()):
        for column, bit in enumerate(line):
            if bit == "1":
                lit.setdefault(2 + column, []).append(3 + row)
    filled = max(1, round(score / 5)) if score else 0
    for i in range(BAR):
        if i < filled:
            lit.setdefault(text + i, []).append(6)
        else:
            empty += _square(text + i, 6)
    column = number
    for glyph in digits:
        for row, line in enumerate(glyph):
            for i, bit in enumerate(line):
                if bit == "1":
                    lit.setdefault(column + i, []).append(3 + row)
        column += len(glyph[0]) + 1
    cells = _paint(empty, EMPTY) if empty else ""
    for column, used in sorted(lit.items()):  # a column moves as one, which keeps the animation light
        mixed = ["", "", "", ""]
        for row in used:
            mixed[(column * 7 + row * 5 + column * row) % 4] += _square(column, row)
        body = "".join(f'<path d="{path}" class="s{i}"/>' for i, path in enumerate(mixed) if path)
        if scored:
            body = (f'<g class="on" style="animation-delay:{520 + column * 24}ms">{body}<path d="{"".join(mixed)}" '
                    f'class="w" style="animation-delay:{2600 + column * 37}ms"/></g>')
        cells += body

    label = escape(f"verified activity: {score}/100 {verdict}" if scored else f"verified activity: {verdict}")
    colours = "".join(f".s{i}{{fill:{shades[i]}}}" for i in range(4))
    trace = (f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="11" fill="none" stroke="{shades[3]}" '
             'stroke-width="1.6" pathLength="100" class="l"/>') if scored else ""
    total = f'<text x="{end * STEP + 2}" y="{10 * STEP - 1}" class="v">/100</text>' if scored else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="{label}">\n<title>{label}</title>\n'
        f'<defs><clipPath id="c"><rect width="{width}" height="{height}" rx="12"/></clipPath>'
        f'<pattern id="g" width="{STEP}" height="{STEP}" patternUnits="userSpaceOnUse"><path fill="#0d1117" '
        'fill-rule="evenodd" d="M0 0h7v7h-7zM2 .6h3a1.4 1.4 0 0 1 1.4 1.4v3a1.4 1.4 0 0 1-1.4 1.4h-3'
        'a1.4 1.4 0 0 1-1.4-1.4v-3a1.4 1.4 0 0 1 1.4-1.4z"/></pattern></defs>\n'
        f'<style>{colours}{STYLE.replace("LIGHT", shades[4])}</style>\n'
        f'<g clip-path="url(#c)"><rect width="{width}" height="{height}" fill="{GRID}"/>{_greys(columns)}'
        f'{_burst(columns, shades) if scored else ""}\n{cells}\n'
        f'<rect width="{width}" height="{height}" fill="url(#g)"/></g>\n'
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="11.5" fill="none" stroke="#30363d"/>'
        f'{trace}\n<g{" class=" + chr(34) + "k" + chr(34) if scored else ""}>'
        f'<text x="{text * STEP + 1}" y="35" class="t">Verified Activity</text>'
        f'<text x="{text * STEP + 1}" y="65" class="v">{escape(verdict[:1].upper() + verdict[1:])}</text>{total}</g>\n'
        '</svg>\n'
    )


def lighten(svg: str) -> str:
    """The same badge for GitHub's light mode."""
    return re.sub(r"#[0-9a-f]{6}\b", lambda m: LIGHT_MODE.get(m[0], m[0]), svg)
