"""Turn a Report into a badge, Markdown and JSON."""

from __future__ import annotations

import json
from dataclasses import asdict

from .analysis import MIXED_AT, VERIFIED_AT, Report
from .badge import draw, lighten

STATUS_LABEL = {"pass": "pass", "warn": "warn", "flag": "FLAG", "info": "info"}


def badge_svg(report: Report, light: bool = False) -> str:
    if report.score is None:
        tone = "grey"
    elif report.score >= VERIFIED_AT:
        tone = "green"
    else:
        tone = "amber" if report.score >= MIXED_AT else "red"
    svg = draw(report.score, report.verdict, tone)
    return lighten(svg) if light else svg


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
