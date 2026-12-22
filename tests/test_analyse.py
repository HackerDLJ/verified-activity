"""Tests on made-up commit histories only. No GitHub access needed."""
import os, random, sys, unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import verify_activity as va

NOW = datetime(2026, 12, 22, tzinfo=timezone.utc)
CREATED = datetime(2024, 1, 1, tzinfo=timezone.utc)
INFO = {"created_at": CREATED, "repos": {"u/app": CREATED}, "calendar_days": None}


def commit(day, hour=14, lag=0, msg=None, email="me@example.com", signed=False, i=0):
    a = day.replace(hour=hour, minute=(i * 7) % 60)
    return {"repo": "u/app", "author_date": a, "committer_date": a + timedelta(days=lag),
            "verified": signed, "email": email, "message": msg or f"change number {i} to module {i % 17}"}


def natural(n=300, seed=1):
    rnd = random.Random(seed)
    out, i = [], 0
    for _ in range(n):
        day = NOW - timedelta(days=rnd.randint(1, 300))
        if day.weekday() >= 5 and rnd.random() < 0.6:  # fewer weekend commits
            day -= timedelta(days=2)
        out.append(commit(day, hour=rnd.randint(8, 23), msg=f"fix {rnd.choice('abcdefgh')}{i} in view {rnd.randint(1,99)}", i=i))
        i += 1
    return out


class Tests(unittest.TestCase):
    def test_natural_history_is_verified(self):
        r = va.analyse(INFO, natural(), now=NOW)
        self.assertGreaterEqual(r["score"], 80, r["checks"])
        self.assertEqual(r["verdict"], "verified")

    def test_every_day_pattern_is_flagged(self):
        commits = [commit(NOW - timedelta(days=d), i=d) for d in range(1, 366) for _ in range(2)]
        r = va.analyse(INFO, commits, now=NOW)
        rhythm = next(c for c in r["checks"] if c["name"] == "Daily rhythm")
        self.assertEqual(rhythm["status"], "flag")
        self.assertLess(r["score"], 80)

    def test_backdated_history_is_flagged(self):
        commits = [commit(NOW - timedelta(days=300 - i), lag=250, i=i) for i in range(120)]
        r = va.analyse(INFO, commits, now=NOW)
        timing = next(c for c in r["checks"] if c["name"] == "Commit timing")
        self.assertEqual(timing["status"], "flag")

    def test_future_dates_flagged(self):
        commits = natural() + [commit(NOW + timedelta(days=40), i=999)]
        r = va.analyse(INFO, commits, now=NOW)
        self.assertEqual(next(c for c in r["checks"] if c["name"] == "Impossible dates")["status"], "flag")

    def test_repeated_messages_flagged(self):
        commits = [commit(NOW - timedelta(days=i % 200 + 1), msg="update", i=i) for i in range(200)]
        r = va.analyse(INFO, commits, now=NOW)
        self.assertEqual(next(c for c in r["checks"] if c["name"] == "Message variety")["status"], "flag")

    def test_too_little_data(self):
        r = va.analyse(INFO, natural(5), now=NOW)
        self.assertIsNone(r["score"])

    def test_signed_commits_raise_score(self):
        base = va.analyse(INFO, natural(), now=NOW)["score"]
        signed = [dict(c, verified=True) for c in natural()]
        self.assertGreaterEqual(va.analyse(INFO, signed, now=NOW)["score"], base)

    def test_badge_and_markdown_render(self):
        r = va.analyse(INFO, natural(), now=NOW)
        svg = va.badge(r)
        self.assertTrue(svg.startswith("<svg") and "verified activity" in svg)
        self.assertIn("| Commit timing |", va.markdown("u", r))


if __name__ == "__main__":
    unittest.main()
