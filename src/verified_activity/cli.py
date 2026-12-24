"""Command line entry point: ``python -m verified_activity``."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import __version__
from .analysis import Account, Commit, Report, analyse
from .github import Client, GitHubError, parse_time
from .render import as_json, badge_svg, markdown

MAX_PAGES = 5  # 500 commits per repo is plenty of signal

CALENDAR_QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    contributionsCollection {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}
"""


def fetch_account(client: Client, user: str) -> Account:
    data = client.graphql(CALENDAR_QUERY, {"login": user})["user"]
    if data is None:
        raise GitHubError(f"user '{user}' not found")
    weeks = data["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}
    return Account(created_at=parse_time(data["createdAt"]), calendar_days=days)


def list_repos(client: Client, user: str, exclude: set[str]) -> list[str]:
    names: list[str] = []
    for page in range(1, 11):
        batch = client.get(f"users/{user}/repos?type=owner&per_page=100&page={page}")
        names += [r["full_name"] for r in batch if not r["fork"]]
        if len(batch) < 100:
            break
    return [n for n in names if n.lower() not in exclude and n.split("/")[-1].lower() not in exclude]


def fetch_commits(client: Client, repo: str, user: str) -> list[Commit]:
    out: list[Commit] = []
    for page in range(1, MAX_PAGES + 1):
        batch = client.get(f"repos/{repo}/commits?author={user}&per_page=100&page={page}")
        for item in batch:
            c = item["commit"]
            out.append(Commit(
                repo=repo,
                author_date=parse_time(c["author"]["date"]),
                committer_date=parse_time(c["committer"]["date"]),
                verified=bool((c.get("verification") or {}).get("verified")),
                email=c["author"].get("email", ""),
                message=c["message"].split("\n")[0].strip().lower(),
            ))
        if len(batch) < 100:
            break
    return out


def run(client: Client, user: str, repos: list[str] | None, exclude: set[str]) -> Report:
    account = fetch_account(client, user)
    repos = [r for r in repos if r.lower() not in exclude and r.split("/")[-1].lower() not in exclude] \
        if repos else list_repos(client, user, exclude)
    commits: list[Commit] = []
    for repo in repos:
        try:
            commits += fetch_commits(client, repo, user)
        except GitHubError as err:  # empty repo, no access, etc.
            print(f"skipped {repo}: {err}", file=sys.stderr)
    return analyse(account, commits)


def write_outputs(user: str, report: Report, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "verified-activity.svg").write_text(badge_svg(report))
    (out / "verified-activity-light.svg").write_text(badge_svg(report, light=True))
    (out / "verified-activity.md").write_text(markdown(user, report))
    (out / "verified-activity.json").write_text(as_json(report))


def publish_to_actions(user: str, report: Report) -> None:
    """Expose results to the surrounding GitHub Actions run, if there is one."""
    if path := os.environ.get("GITHUB_OUTPUT"):
        with open(path, "a") as f:
            f.write(f"score={report.score if report.score is not None else ''}\n")
            f.write(f"verdict={report.verdict}\n")
    if path := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(path, "a") as f:
            f.write(markdown(user, report))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="verified-activity", description=__doc__)
    p.add_argument("--user", default=os.environ.get("GITHUB_REPOSITORY_OWNER") or os.environ.get("GITHUB_ACTOR"),
                   help="GitHub username to check (default: the workflow owner)")
    p.add_argument("--repos", nargs="*", help="owner/name list (default: all your non-fork repos)")
    p.add_argument("--exclude", nargs="*", default=[], help="repo names to skip entirely")
    p.add_argument("--out", default="dist", help="folder for the badge and reports")
    p.add_argument("--min-score", type=int, default=0, help="exit with status 1 if the score is below this")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv: list[str] | None = None, client: Client | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.user:
        print("error: --user is required", file=sys.stderr)
        return 2
    client = client or Client(os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"))
    try:
        report = run(client, args.user, args.repos, {x.lower() for x in args.exclude})
    except GitHubError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    write_outputs(args.user, report, Path(args.out))
    publish_to_actions(args.user, report)
    print(markdown(args.user, report))
    if report.score is not None and report.score < args.min_score:
        return 1
    return 0
