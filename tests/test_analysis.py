"""Scoring tests on made-up histories. No network."""
import random
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from verified_activity.analysis import Account, Commit, analyse

NOW = datetime(2026, 12, 22, tzinfo=timezone.utc)
ACCOUNT = Account(created_at=datetime(2024, 1, 1, tzinfo=timezone.utc))


def commit(days_ago, i=0, lag=0, message=None):
    when = NOW - timedelta(days=days_ago)
    return Commit("u/app", when, when + timedelta(days=lag), False, "me@example.com", message or f"change {i}")


def natural(n=300):
    rnd = random.Random(1)
    return [commit(rnd.randint(1, 300) if rnd.random() < 0.5 else rnd.randint(1, 60), i) for i in range(n)]


def status(report, name):
    return next(c.status for c in report.checks if c.name == name)


class AnalysisTests(unittest.TestCase):
    def test_natural_history_is_verified(self):
        self.assertEqual(analyse(ACCOUNT, natural(), NOW).verdict, "verified")

    def test_every_day_pattern_is_flagged(self):
        report = analyse(ACCOUNT, [commit(d, d) for d in range(1, 366)], NOW)
        self.assertEqual(status(report, "Daily rhythm"), "flag")
        self.assertLess(report.score, 80)

    def test_backdated_history_is_flagged(self):
        report = analyse(ACCOUNT, [commit(300 - i, i, lag=100) for i in range(120)], NOW)
        self.assertEqual(status(report, "Commit timing"), "flag")
        self.assertLess(report.score, 80)

    def test_future_dates_are_flagged(self):
        self.assertEqual(status(analyse(ACCOUNT, natural() + [commit(-40)], NOW), "Impossible dates"), "flag")

    def test_imported_history_only_warns(self):
        report = analyse(ACCOUNT, [commit(2000 + i * 3, i) for i in range(60)], NOW)
        self.assertEqual(status(report, "Impossible dates"), "warn")

    def test_repeated_messages_are_flagged(self):
        report = analyse(ACCOUNT, [replace(c, message="update") for c in natural()], NOW)
        self.assertEqual(status(report, "Message variety"), "flag")

    def test_burst_warns(self):
        report = analyse(ACCOUNT, natural(60) + [commit(5, 900 + i) for i in range(60)], NOW)
        self.assertEqual(status(report, "Bursts"), "warn")

    def test_signatures_offset_a_penalty(self):
        base = natural(60) + [commit(5, 900 + i) for i in range(60)]
        signed = [replace(c, verified=True) for c in base]
        self.assertGreater(analyse(ACCOUNT, signed, NOW).score, analyse(ACCOUNT, base, NOW).score)

    def test_too_little_data_has_no_score(self):
        self.assertIsNone(analyse(ACCOUNT, natural(19), NOW).score)

    def test_calendar_is_informational(self):
        with_calendar = Account(ACCOUNT.created_at, {"2026-12-21": 3, "2020-01-01": 0})
        report = analyse(with_calendar, natural(), NOW)
        self.assertEqual(status(report, "Calendar match"), "info")
        self.assertEqual(report.score, analyse(ACCOUNT, natural(), NOW).score)


if __name__ == "__main__":
    unittest.main()
