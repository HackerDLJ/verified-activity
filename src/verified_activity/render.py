"""Turn a Report into a badge, Markdown and JSON."""

from __future__ import annotations

import json
from dataclasses import asdict
from html import escape

from .analysis import MIXED_AT, VERIFIED_AT, Report

GREEN, AMBER, RED, GREY = "#2ea043", "#9a6700", "#cf222e", "#57606a"
STATUS_LABEL = {"pass": "pass", "warn": "warn", "flag": "FLAG", "info": "info"}


def _colour(report: Report) -> str:
    if report.score is None:
        return GREY
    if report.score >= VERIFIED_AT:
        return GREEN
    return AMBER if report.score >= MIXED_AT else RED


def badge_svg(report: Report) -> str:
    left = "verified activity"
    right = f"{report.score}/100 {report.verdict}" if report.score is not None else report.verdict
    left_w, right_w = round(6.3 * len(left) + 20), round(6.3 * len(right) + 20)
    colour = _colour(report)
    label = escape(f"{left}: {right}")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{left_w + right_w}" height="22" '
        f'role="img" aria-label="{label}">\n'
        f'<title>{label}</title>\n'
        f'<rect width="{left_w}" height="22" rx="4" fill="#24292f"/>\n'
        f'<rect x="{left_w}" width="{right_w}" height="22" rx="4" fill="{colour}"/>\n'
        f'<rect x="{left_w - 4}" width="8" height="22" fill="{colour}"/>\n'
        '<g fill="#fff" font-family="Verdana,DejaVu Sans,sans-serif" font-size="11" text-anchor="middle">\n'
        f'<text x="{left_w / 2:.0f}" y="15">{escape(left)}</text>\n'
        f'<text x="{left_w + right_w / 2:.0f}" y="15" font-weight="bold">{escape(right)}</text>\n'
        "</g>\n</svg>\n"
    )


def markdown(user: str, report: Report) -> str:
    lines = [f"# Verified activity: {user}", ""]
    if report.score is None:
        lines.append(report.verdict)
        lines += ["", *(f"- {c.detail}" for c in report.checks)]
    else:
        lines += [f"**{report.score}/100 - {report.verdict}** "
                  f"({report.commits} commits across {report.repos} repos)", "",
                  "| Check | Result | Detail |", "|---|---|---|"]
        lines += [f"| {c.name} | {STATUS_LABEL[c.status]} | {c.detail} |" for c in report.checks]
    lines += ["", "Checks read commit metadata only. A high score is evidence, not proof, "
                  "and a low one can have innocent causes such as imported repos or heavy rebasing."]
    return "\n".join(lines) + "\n"


def as_json(report: Report) -> str:
    return json.dumps(asdict(report), indent=2) + "\n"
