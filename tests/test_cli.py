"""End-to-end tests with a fake GitHub client. No network."""
import contextlib
import io
import json
import os
import re
import tempfile
import unittest
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from verified_activity.analysis import Report
from verified_activity.cli import main
from verified_activity.github import Client, GitHubError
from verified_activity.render import badge_svg


class FakeClient:
    def __init__(self):
        self.paths = []

    def graphql(self, query, variables):
        return {"user": {"createdAt": "2020-01-01T00:00:00Z", "contributionsCollection": {
            "contributionCalendar": {"weeks": []}}}}

    def get(self, path):
        self.paths.append(path)
        if path.startswith("users/"):
            return [{"full_name": "u/app", "fork": False}, {"full_name": "u/Frozen", "fork": False},
                    {"full_name": "u/forked", "fork": True}, {"full_name": "u/empty", "fork": False}]
        if "u/empty" in path:
            raise GitHubError("empty")
        now = datetime.now(timezone.utc)
        out = []
        for i in range(40):
            date = (now - timedelta(days=i * 5 + i % 3)).strftime("%Y-%m-%dT%H:%M:%SZ")
            out.append({"commit": {"author": {"date": date, "email": "private@example.com"},
                                   "committer": {"date": date}, "message": f"work {i}", "verification": None}})
        return out


class CliTests(unittest.TestCase):
    def run_cli(self, *args, env=None):
        client = FakeClient()
        with mock.patch.dict(os.environ, env or {}, clear=True), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = main(list(args), client=client)
        return code, client

    def test_writes_outputs_without_leaking_emails(self):
        with tempfile.TemporaryDirectory() as tmp:
            actions = Path(tmp, "output")
            code, _ = self.run_cli("--user", "u", "--out", tmp, env={"GITHUB_OUTPUT": str(actions)})
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(Path(tmp, "verified-activity.json").read_text())["commits"], 80)
            self.assertIn("verdict=verified", actions.read_text())
            for name in (".svg", "-light.svg", ".md", ".json"):
                self.assertNotIn("private@example.com", Path(tmp, f"verified-activity{name}").read_text())

    def test_excluded_and_forked_repos_are_never_requested(self):
        with tempfile.TemporaryDirectory() as tmp:
            for extra in ([], ["--repos", "u/app", "u/Frozen"]):
                _, client = self.run_cli("--user", "u", "--out", tmp, "--exclude", "FROZEN", *extra)
                self.assertFalse([p for p in client.paths if "Frozen" in p or "forked" in p])

    def test_min_score_and_missing_user(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.run_cli("--user", "u", "--out", tmp, "--min-score", "101")[0], 1)
        self.assertEqual(self.run_cli()[0], 2)

    def test_badge_is_valid_xml_for_every_verdict(self):
        for score in (None, 0, 10, 60, 100):
            svg = badge_svg(Report(score, "a & b", 1))
            ET.fromstring(svg)
            self.assertIn("prefers-reduced-motion", svg)
            self.assertEqual("animation-delay" in svg, score is not None)

    def test_light_badge_only_changes_colours(self):
        def bare(svg):
            return re.sub(r"#[0-9a-f]{6}\b", "", svg)
        for score in (None, 0, 60, 100):
            report = Report(score, "a & b", 1)
            dark, light = badge_svg(report), badge_svg(report, light=True)
            ET.fromstring(light)
            self.assertEqual(bare(dark), bare(light))
            self.assertNotIn("#0d1117\" ", light)  # the dark background is gone
            self.assertIn("#ffffff", light)

    def test_bad_token_gives_clear_error(self):
        def opener(request, timeout):
            raise urllib.error.HTTPError(request.full_url, 401, "no", {}, None)
        with self.assertRaisesRegex(GitHubError, "rejected the token"):
            Client("x", opener).get("user")


if __name__ == "__main__":
    unittest.main()
