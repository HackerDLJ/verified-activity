"""The animated badge: contribution squares burst from the centre, then the check, bar and score light up."""

from __future__ import annotations

import math
import random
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
STEP, CELL, ROWS, BAR = 7, 5.8, 13, 20  # every square in the badge sits on this one grid
GRID, EMPTY = "#171e27", "#252e39"
STYLE = """
.b{opacity:0;stroke-width:1.8;stroke-linejoin:round;animation:b 9s linear infinite}
@keyframes b{1.3%{opacity:1}9%,to{opacity:0}}
.k{animation:k 9s ease-out infinite}@keyframes k{0%,5%{opacity:0}14.4%,97%{opacity:1}to{opacity:0}}
.on{animation:i 9s ease-out infinite backwards,w 9s ease-out infinite}
@keyframes i{0%{opacity:0}5%,76%{opacity:1}80%,to{opacity:0}}
@keyframes w{2.7%{fill:LIGHT}10.6%,to{fill:var(--c)}}
.l{stroke-dasharray:0 100;animation:l 9s ease-in-out infinite}
@keyframes l{0%{stroke-dasharray:0 100;stroke-dashoffset:0;opacity:1}16%{stroke-dasharray:22 78}
37.3%{stroke-dasharray:0 100;stroke-dashoffset:-100;opacity:1}
38%,to{stroke-dasharray:0 100;stroke-dashoffset:-100;opacity:0}}
text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}
.t{font-size:15px;font-weight:600;fill:#f0f6fc}.v{font-size:11.5px;fill:#a9b3bf}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}
""".replace("\n", "")


def _n(value: float) -> str:
    return f"{value:.1f}".rstrip("0").rstrip(".")


def _burst(columns: int, shades: tuple[str, ...]) -> str:
    """One path per ring and shade, so that hundreds of squares stay light."""
    chance, rings = random.Random(7), {}
    for column in range(columns):
        for row in range(ROWS):
            if chance.random() < .58:
                away = math.hypot(column + .5 - columns / 2, (row + .5 - ROWS / 2) * 1.25) / (columns / 2)
                key = (round(away * 16), chance.randrange(3))
                rings[key] = rings.get(key, "") + f"M{_n(column * STEP + 1.5)} {_n(row * STEP + 1.5)}h4v4h-4z"
    return "".join(f'<path d="{path}" fill="{shades[shade]}" stroke="{shades[shade]}" class="b" '
                   f'style="animation-delay:{ring * 62 + shade * 55}ms"/>'
                   for (ring, shade), path in sorted(rings.items()))


def draw(score: int | None, verdict: str, tone: str) -> str:
    shades, scored = SHADES[tone], score is not None
    digits = [DIGITS[d].split() for d in str(score)] if scored else []
    text, number = 11, 11 + BAR + 2  # the columns where the words and the score start
    end = number + sum(len(glyph[0]) + 1 for glyph in digits)
    columns = end + 6 if digits else number
    width, height = columns * STEP, ROWS * STEP
    cells = []

    def cell(column: int, row: int, lit: bool = True) -> None:
        box = f'<rect x="{_n(column * STEP + .6)}" y="{_n(row * STEP + .6)}" width="{CELL}" height="{CELL}" rx="1.4"'
        if not lit:
            cells.append(f'{box} fill="{EMPTY}"/>')
            return
        timing = f' style="animation-delay:{520 + column * 24}ms,{2600 + column * 37}ms"' if scored else ""
        cells.append(f'{box} class="{"on " if scored else ""}s{(column * 7 + row * 5 + column * row) % 4}"{timing}/>')

    for row, line in enumerate(ICONS[tone].split()):
        for column, bit in enumerate(line):
            if bit == "1":
                cell(2 + column, 3 + row)
    filled = max(1, round(score / 5)) if score else 0
    for i in range(BAR):
        cell(text + i, 6, i < filled)
    column = number
    for glyph in digits:
        for row, line in enumerate(glyph):
            for i, bit in enumerate(line):
                if bit == "1":
                    cell(column + i, 3 + row)
        column += len(glyph[0]) + 1

    label = escape(f"verified activity: {score}/100 {verdict}" if scored else f"verified activity: {verdict}")
    colours = "".join(f".s{i}{{--c:{shades[i]};fill:{shades[i]}}}" for i in range(4))
    trace = (f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="11" fill="none" stroke="{shades[3]}" '
             'stroke-width="1.6" pathLength="100" class="l"/>') if scored else ""
    total = f'<text x="{end * STEP + 2}" y="{10 * STEP - 1}" class="v">/100</text>' if scored else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="{label}">\n<title>{label}</title>\n'
        f'<defs><clipPath id="c"><rect width="{width}" height="{height}" rx="12"/></clipPath>'
        f'<pattern id="g" width="{STEP}" height="{STEP}" patternUnits="userSpaceOnUse">'
        f'<rect x=".6" y=".6" width="{CELL}" height="{CELL}" rx="1.4" fill="{GRID}"/></pattern></defs>\n'
        f'<style>{colours}{STYLE.replace("LIGHT", shades[4])}</style>\n'
        f'<g clip-path="url(#c)"><rect width="{width}" height="{height}" fill="#0d1117"/>'
        f'<rect width="{width}" height="{height}" fill="url(#g)"/>{_burst(columns, shades) if scored else ""}</g>\n'
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="11.5" fill="none" stroke="#30363d"/>'
        f'{trace}\n<g{" class=" + chr(34) + "k" + chr(34) if scored else ""}>{"".join(cells)}\n'
        f'<text x="{text * STEP + 1}" y="35" class="t">Verified Activity</text>'
        f'<text x="{text * STEP + 1}" y="65" class="v">{escape(verdict[:1].upper() + verdict[1:])}</text>{total}</g>\n'
        '</svg>\n'
    )
