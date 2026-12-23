"""Scoring logic. Pure functions over plain data: no network, easy to test."""

from __future__ import annotations

import statistics
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

MIN_COMMITS = 20
SKEW_DAYS = 7  # a commit stamped this long after its author date looks rewritten
VERIFIED_AT = 80
MIXED_AT = 55


@dataclass(frozen=True)
class Commit:
    repo: str
    author_date: datetime
    committer_date: datetime
    verified: bool
    email: str
    message: str


@dataclass
class Account:
    created_at: datetime | None = None
    calendar_days: dict[str, int] | None = None  # "YYYY-MM-DD" -> contributions


@dataclass(frozen=True)
class Check:
    name: str
    status: str  # pass | warn | flag | info
    detail: str
    penalty: int = 0


@dataclass
class Report:
    score: int | None
    verdict: str
    commits: int
    repos: int = 0
    checks: list[Check] = field(default_factory=list)


def _timing(commits: list[Commit]) -> Check:
    skewed = sum(1 for c in commits if c.committer_date - c.author_date > timedelta(days=SKEW_DAYS))
    ratio = skewed / len(commits)
    if ratio > 0.40:
        return Check("Commit timing", "flag",
                     f"{ratio:.0%} of commits were committed over {SKEW_DAYS} days after their stated date", 35)
    if ratio > 0.15:
        return Check("Commit timing", "warn",
                     f"{ratio:.0%} of commits show a date gap over {SKEW_DAYS} days "
                     "(rebases and imports cause this)", 12)
    share = "no" if not ratio else "almost no" if ratio < .005 else f"only {ratio:.0%} of"
    return Check("Commit timing", "pass", f"{share} commits show a date gap over {SKEW_DAYS} days")


def _dates(commits: list[Commit], account: Account, now: datetime) -> Check:
    future = [c for c in commits if c.author_date > now + timedelta(days=1)]
    if future:
        return Check("Impossible dates", "flag", f"{len(future)} commits are dated in the future", 25)
    created = account.created_at
    old = [c for c in commits if created and c.author_date < created - timedelta(days=1)]
    if old and len(old) / len(commits) > 0.5:
        return Check("Impossible dates", "warn",
                     f"{len(old)} commits are older than your account (normal for imported repos, odd otherwise)", 8)
    return Check("Impossible dates", "pass", "no future-dated commits")


def _rhythm(days: Counter, now: datetime) -> Check:
    cutoff = (now - timedelta(days=365)).date()
    cover = len([d for d in days if d > cutoff]) / 365
    counts = list(days.values())
    cv = statistics.pstdev(counts) / statistics.mean(counts) if len(counts) > 3 else 1
    if cover > 0.95 or (cover > 0.7 and cv < 0.25):
        return Check("Daily rhythm", "flag", f"commits on {cover:.0%} of days with machine-like regularity", 25)
    if cover > 0.85:
        return Check("Daily rhythm", "warn", f"commits on {cover:.0%} of the last 365 days", 8)
    return Check("Daily rhythm", "pass", f"activity on {cover:.0%} of days with natural variation")


def _bursts(days: Counter, total: int) -> Check:
    day, count = days.most_common(1)[0]
    if total > 50 and count / total > 0.35:
        return Check("Bursts", "warn", f"{count} commits ({count / total:.0%}) landed on {day}", 10)
    return Check("Bursts", "pass", "no single day dominates")


def _messages(commits: list[Commit]) -> Check:
    counts = Counter(c.message for c in commits if len(c.message) > 3)
    repeated = sum(v for v in counts.values() if v > 3) / len(commits)
    if repeated > 0.5:
        return Check("Message variety", "flag", f"{repeated:.0%} of commit messages are repeats", 20)
    if repeated > 0.3:
        return Check("Message variety", "warn", f"{repeated:.0%} of messages repeat often", 6)
    return Check("Message variety", "pass", "messages are varied")


def _emails(commits: list[Commit]) -> Check:
    personal = {c.email.lower() for c in commits if c.email and "noreply" not in c.email}
    if len(personal) > 6:
        return Check("Author emails", "warn", f"{len(personal)} different personal emails used", 6)
    emails = "email" if len(personal) == 1 else "emails"
    return Check("Author emails", "pass", f"{len(personal)} personal {emails} plus noreply")


def _signatures(commits: list[Commit]) -> Check:
    signed = sum(c.verified for c in commits) / len(commits)
    bonus = 8 if signed > 0.5 else 4 if signed > 0.1 else 0
    return Check("Signed commits", "pass" if bonus else "info",
                 f"{signed:.0%} of commits carry a verified signature", -bonus)


def _calendar(commits: list[Commit], account: Account) -> Check | None:
    if not account.calendar_days:
        return None
    green = {d for d, n in account.calendar_days.items() if n > 0}
    if not green:
        return None
    committed = {c.author_date.date().isoformat() for c in commits}
    pct = len(green & committed) / len(green)
    return Check("Calendar match", "info",
                 f"{pct:.0%} of your {len(green)} green days have a commit in the repos checked "
                 "(private work, reviews, forks and skipped repos can account for others)")


def analyse(account: Account, commits: list[Commit], now: datetime | None = None) -> Report:
    """Score a list of commits. Returns a Report; ``score`` is None when data is too thin."""
    now = now or datetime.now(timezone.utc)
    total = len(commits)
    if total < MIN_COMMITS:
        return Report(None, "not enough data", total, 0, [
            Check("Sample size", "info", f"{total} commits found; need at least {MIN_COMMITS} to judge")])

    days = Counter(c.author_date.date() for c in commits)
    checks = [_timing(commits), _dates(commits, account, now), _rhythm(days, now),
              _bursts(days, total), _messages(commits), _emails(commits), _signatures(commits)]
    calendar = _calendar(commits, account)
    if calendar:
        checks.insert(2, calendar)

    score = max(0, min(100, 100 - sum(c.penalty for c in checks)))
    verdict = "verified" if score >= VERIFIED_AT else "mixed signals" if score >= MIXED_AT else "not verified"
    return Report(score, verdict, total, len({c.repo for c in commits}), checks)
