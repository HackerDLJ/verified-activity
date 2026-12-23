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
HEIGHT, LEFT, BAR = 88, 78, 20
STYLE = """
.b{opacity:0;animation:b 9s linear infinite}@keyframes b{1.3%{opacity:1}10.6%,to{opacity:0}}
.k{animation:k 9s ease-out infinite}@keyframes k{0%,4.3%{opacity:0}14.4%,97%{opacity:1}to{opacity:0}}
.on{animation:i 9s ease-out infinite backwards,w 9s ease-out infinite}
@keyframes i{0%{opacity:0}5%,76%{opacity:1}80%,to{opacity:0}}
@keyframes w{2.7%{fill:LIGHT}10.6%,to{fill:var(--c)}}
.l{stroke-dasharray:0 100;animation:l 9s ease-in-out infinite}
@keyframes l{0%{stroke-dasharray:0 100;stroke-dashoffset:0;opacity:1}16%{stroke-dasharray:22 78}
37.3%{stroke-dasharray:0 100;stroke-dashoffset:-100;opacity:1}
38%,to{stroke-dasharray:0 100;stroke-dashoffset:-100;opacity:0}}
text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}
.t{font-size:15px;font-weight:600;fill:#f0f6fc}.v{font-size:11.5px;fill:#9da7b3}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}
""".replace("\n", "")


def _n(value: float) -> str:
    return f"{value:.1f}".rstrip("0").rstrip(".")


def _burst(width: int, shades: tuple[str, ...]) -> tuple[str, str]:
    """The faint grid, and the burst as one path per ring and shade so that it stays light."""
    step, chance = 9.8, random.Random(7)
    columns, rows = math.ceil(width / step), math.ceil(HEIGHT / step)
    x0, y0 = (width - columns * step) / 2 + 1, (HEIGHT - rows * step) / 2 + 1
    grid, rings = "", {}
    for column in range(columns):
        for row in range(rows):
            x, y = x0 + column * step, y0 + row * step
            square = f"M{_n(x)} {_n(y)}h7.8v7.8h-7.8z"
            grid += square
            if chance.random() < .6:
                away = math.hypot(x + 4 - width / 2, (y + 4 - HEIGHT / 2) * 1.25) / (width / 2)
                key = (round(away * 16), chance.randrange(3))
                rings[key] = rings.get(key, "") + square
    return grid, "".join(f'<path d="{path}" fill="{shades[shade]}" class="b" style="animation-delay:'
                         f'{ring * 62 + shade * 55}ms"/>' for (ring, shade), path in sorted(rings.items()))


def draw(score: int | None, verdict: str, tone: str) -> str:
    shades, scored = SHADES[tone], score is not None
    digits = [DIGITS[d].split() for d in str(score)] if scored else []
    start = LEFT + BAR * 8 + 18
    end = start + sum((len(glyph[0]) + 1) * 6 for glyph in digits)
    width = end + 34 if digits else LEFT + BAR * 8 + 20
    off, on = [], []

    def cell(x: float, y: float, size: float, lit: bool, order: float, mix: int) -> None:
        box = f'<rect x="{_n(x)}" y="{_n(y)}" width="{_n(size)}" height="{_n(size)}" rx="{_n(size * .22)}"'
        off.append(f"{box}/>")
        if lit:
            timing = (f' style="animation-delay:{round(520 + order * 26)}ms,{round(2600 + order * 40)}ms"'
                      if scored else "")
            on.append(f'{box} class="{"on " if scored else ""}s{mix % 4}"{timing}/>')

    for row, line in enumerate(ICONS[tone].split()):
        for column, bit in enumerate(line):
            cell(16 + column * 6.8, 20.4 + row * 6.8, 5.6, bit == "1", column, column * 7 + row * 5 + column * row)
    filled = max(1, round(score / 5)) if score else 0
    for i in range(BAR):
        cell(LEFT + i * 8, 45.5, 6.4, i < filled, 7 + i * .6, i * 7 + i // 3)
    x = start
    for glyph in digits:
        for row, line in enumerate(glyph):
            for column, bit in enumerate(line):
                if bit == "1":
                    cell(x + column * 6, 23 + row * 6, 5, True, 19 + (x - start) / 6 + column,
                         column * 7 + row * 5 + column * row)
        x += (len(glyph[0]) + 1) * 6

    label = escape(f"verified activity: {score}/100 {verdict}" if scored else f"verified activity: {verdict}")
    grid, burst = _burst(width, shades)
    colours = "".join(f".s{i}{{--c:{shades[i]};fill:{shades[i]}}}" for i in range(4))
    content = "k" if scored else ""  # nothing moves on a badge that has no score to show
    trace = (f'<rect x="1" y="1" width="{width - 2}" height="{HEIGHT - 2}" rx="11" fill="none" stroke="{shades[3]}" '
             'stroke-width="1.6" pathLength="100" class="l"/>') if scored else ""
    total = f'<text x="{end + 1}" y="64" class="v">/100</text>' if scored else ""
    stops = "".join(f'<stop offset="{at}" stop-color="#0d1117" stop-opacity="{shade}"/>'
                    for at, shade in ((0, .35), (.12, .78), (.88, .78), (1, .35)))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{HEIGHT}" viewBox="0 0 {width} {HEIGHT}" '
        f'role="img" aria-label="{label}">\n<title>{label}</title>\n'
        f'<defs><clipPath id="c"><rect width="{width}" height="{HEIGHT}" rx="12"/></clipPath>'
        f'<linearGradient id="d">{stops}</linearGradient></defs>\n'
        f'<style>{colours}{STYLE.replace("LIGHT", shades[4])}</style>\n'
        f'<g clip-path="url(#c)"><rect width="{width}" height="{HEIGHT}" fill="#0d1117"/>'
        f'<path d="{grid}" fill="#141b23"/>{burst if scored else ""}'
        f'<rect width="{width}" height="{HEIGHT}" fill="url(#d)" class="{content}"/></g>\n'
        f'<rect x=".5" y=".5" width="{width - 1}" height="{HEIGHT - 1}" rx="11.5" fill="none" stroke="#30363d"/>'
        f'{trace}\n'
        f'<g class="{content}"><g fill="#1c232c">{"".join(off)}</g>{"".join(on)}\n'
        f'<text x="{LEFT}" y="36" class="t">Verified Activity</text>'
        f'<text x="{LEFT}" y="67" class="v">{escape(verdict[:1].upper() + verdict[1:])}</text>{total}</g>\n</svg>\n'
    )
