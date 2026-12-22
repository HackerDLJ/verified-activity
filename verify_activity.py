#!/usr/bin/env python3
"""Verified Activity - check your OWN GitHub activity for signs it is real.

Runs inside a GitHub Action (or locally with the `gh` CLI logged in).
Reads commit metadata only, scores it, writes a badge SVG + JSON report.

    python verify_activity.py --user HackerDLJ --out dist
    python verify_activity.py --user HackerDLJ --repos HackerDLJ/LULER --out dist
"""
import argparse, json, os, re, statistics, subprocess, sys
from collections import Counter
from datetime import datetime, timedelta, timezone

MAX_PAGES = 5          # 500 commits per repo is plenty for a signal
SKEW_DAYS = 7          # committer date this far after author date = rewritten history


# ---------------------------------------------------------------- data access
def gh(path):
    r = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or r.stdout.strip())
    return json.loads(r.stdout)


def parse(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def fetch_commits(repo, user):
    out = []
    for page in range(1, MAX_PAGES + 1):
        batch = gh(f"repos/{repo}/commits?author={user}&per_page=100&page={page}")
        for c in batch:
            ci = c["commit"]
            out.append({
                "repo": repo,
                "author_date": parse(ci["author"]["date"]),
                "committer_date": parse(ci["committer"]["date"]),
                "verified": bool(ci.get("verification", {}).get("verified")),
                "email": ci["author"].get("email", ""),
                "message": ci["message"].split("\n")[0].strip().lower(),
            })
        if len(batch) < 100:
            break
    return out


def fetch_calendar(user):
    """One GraphQL call: account age + contribution calendar (last 12 months)."""
    q = ("query($u:String!){user(login:$u){createdAt contributionsCollection{"
         "totalCommitContributions contributionCalendar{totalContributions weeks{"
         "contributionDays{date contributionCount}}}}}}")
    r = subprocess.run(["gh", "api", "graphql", "-f", f"query={q}", "-f", f"u={user}"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    u = json.loads(r.stdout)["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = {d["date"]: d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]}
    return {"created_at": parse(u["createdAt"]),
            "calendar_days": days,
            "calendar_total": cal["totalContributions"],
            "calendar_commits": u["contributionsCollection"]["totalCommitContributions"]}


def collect(user, repos, exclude):
    info = {"created_at": None, "repos": {}, "calendar_days": None}
    try:
        info.update(fetch_calendar(user))
    except Exception as e:
        print(f"calendar unavailable: {str(e)[:80]}", file=sys.stderr)
        try:
            info["created_at"] = parse(gh(f"users/{user}")["created_at"])
        except Exception:
            pass
    if not repos:
        listing = gh(f"users/{user}/repos?type=owner&per_page=100")
        repos = [r["full_name"] for r in listing if not r["fork"]]
    skip = {x.lower() for x in exclude}
    repos = [r for r in repos if r.lower() not in skip and r.split("/")[-1].lower() not in skip]
    commits = []
    for r in repos:
        try:
            meta = gh(f"repos/{r}")
            info["repos"][r] = parse(meta["created_at"])
            commits += fetch_commits(r, user)
        except Exception as e:  # empty repo, no access, etc.
            print(f"skip {r}: {str(e)[:80]}", file=sys.stderr)
    return info, commits


# ------------------------------------------------------------------- analysis
def check(name, status, detail, penalty=0):
    return {"name": name, "status": status, "detail": detail, "penalty": penalty}


def analyse(info, commits, now=None):
    now = now or datetime.now(timezone.utc)
    n = len(commits)
    if n < 20:
        return {"score": None, "verdict": "not enough data", "commits": n, "checks": [
            check("Sample size", "info", f"{n} commits found; need at least 20 to judge")]}

    checks = []

    # 1. rewritten / backdated history
    skewed = [c for c in commits if c["committer_date"] - c["author_date"] > timedelta(days=SKEW_DAYS)]
    ratio = len(skewed) / n
    if ratio > 0.40:
        checks.append(check("Commit timing", "flag", f"{ratio:.0%} of commits were committed over {SKEW_DAYS} days after their stated date", 35))
    elif ratio > 0.15:
        checks.append(check("Commit timing", "warn", f"{ratio:.0%} of commits show a date gap over {SKEW_DAYS} days (rebases and imports cause this)", 12))
    else:
        checks.append(check("Commit timing", "pass", f"only {ratio:.0%} of commits show a date gap over {SKEW_DAYS} days"))

    # 2. impossible dates
    future = [c for c in commits if c["author_date"] > now + timedelta(days=1)]
    created = info.get("created_at")
    old = [c for c in commits if created and c["author_date"] < created - timedelta(days=1)]
    if future:
        checks.append(check("Impossible dates", "flag", f"{len(future)} commits are dated in the future", 25))
    elif old and len(old) / n > 0.5:
        checks.append(check("Impossible dates", "warn", f"{len(old)} commits are older than your account (normal for imported repos, odd otherwise)", 8))
    else:
        checks.append(check("Impossible dates", "pass", "no future-dated commits"))

    # 2b. calendar cross-check (info only: private repos legitimately add green days)
    cal = info.get("calendar_days")
    if cal:
        green = {d for d, v in cal.items() if v > 0}
        backed = {str(d) for d in {c["author_date"].date() for c in commits}} & green
        pct = len(backed) / len(green) if green else 1
        checks.append(check("Calendar match", "info",
                            f"{pct:.0%} of your {len(green)} green days have a commit in the repos checked (private work and reviews explain the rest)"))

    # 3. daily pattern
    days = Counter(c["author_date"].date() for c in commits)
    last_year = [d for d in days if d > (now - timedelta(days=365)).date()]
    cover = len(last_year) / 365
    counts = list(days.values())
    cv = statistics.pstdev(counts) / statistics.mean(counts) if len(counts) > 3 else 1
    if cover > 0.95 or (cover > 0.7 and cv < 0.25):
        checks.append(check("Daily rhythm", "flag", f"commits on {cover:.0%} of days with machine-like regularity", 25))
    elif cover > 0.85:
        checks.append(check("Daily rhythm", "warn", f"commits on {cover:.0%} of the last 365 days", 8))
    else:
        checks.append(check("Daily rhythm", "pass", f"activity on {cover:.0%} of days with natural variation"))

    # 4. bursts
    top_day, top_n = days.most_common(1)[0]
    if top_n / n > 0.35 and n > 50:
        checks.append(check("Bursts", "warn", f"{top_n} commits ({top_n/n:.0%}) landed on {top_day}", 10))
    else:
        checks.append(check("Bursts", "pass", "no single day dominates"))

    # 5. repeated messages
    msgs = Counter(c["message"] for c in commits if len(c["message"]) > 3)
    dup = sum(v for v in msgs.values() if v > 3) / n
    if dup > 0.5:
        checks.append(check("Message variety", "flag", f"{dup:.0%} of commit messages are repeats", 20))
    elif dup > 0.3:
        checks.append(check("Message variety", "warn", f"{dup:.0%} of messages repeat often", 6))
    else:
        checks.append(check("Message variety", "pass", "messages are varied"))

    # 6. identity
    emails = {c["email"].lower() for c in commits if c["email"] and "noreply" not in c["email"]}
    if len(emails) > 6:
        checks.append(check("Author emails", "warn", f"{len(emails)} different personal emails used", 6))
    else:
        checks.append(check("Author emails", "pass", f"{len(emails)} personal email(s) plus noreply"))

    # 7. signatures (bonus only)
    signed = sum(c["verified"] for c in commits) / n
    bonus = 8 if signed > 0.5 else 4 if signed > 0.1 else 0
    checks.append(check("Signed commits", "pass" if bonus else "info",
                        f"{signed:.0%} of commits carry a verified signature", -bonus))

    score = max(0, min(100, 100 - sum(c["penalty"] for c in checks)))
    verdict = "verified" if score >= 80 else "mixed signals" if score >= 55 else "not verified"
    return {"score": score, "verdict": verdict, "commits": n,
            "repos": len({c["repo"] for c in commits}), "checks": checks}


# --------------------------------------------------------------------- output
def badge(report):
    score, verdict = report["score"], report["verdict"]
    right = f"{score}/100 {verdict}" if score is not None else verdict
    color = "#2ea043" if (score or 0) >= 80 else "#d29922" if (score or 0) >= 55 and score else "#6e7681"
    if score is not None and score < 55:
        color = "#da3633"
    left = "verified activity"
    lw, rw = 6.2 * len(left) + 20, 6.2 * len(right) + 20
    w = lw + rw
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="22" role="img" aria-label="{left}: {right}">
<rect width="{lw:.0f}" height="22" rx="4" fill="#21262d"/>
<rect x="{lw:.0f}" width="{rw:.0f}" height="22" rx="4" fill="{color}"/>
<rect x="{lw-4:.0f}" width="8" height="22" fill="{color}"/>
<g fill="#fff" font-family="Verdana,DejaVu Sans,sans-serif" font-size="11" text-anchor="middle">
<text x="{lw/2:.0f}" y="15">{left}</text><text x="{lw+rw/2:.0f}" y="15" font-weight="bold">{right}</text></g></svg>'''


def markdown(user, report):
    lines = [f"# Verified activity: {user}", ""]
    if report["score"] is None:
        lines += [report["verdict"]]
    else:
        lines += [f"**{report['score']}/100 - {report['verdict']}** ({report['commits']} commits across {report['repos']} repos)", "",
                  "| Check | Result | Detail |", "|---|---|---|"]
        icon = {"pass": "pass", "warn": "warn", "flag": "FLAG", "info": "info"}
        lines += [f"| {c['name']} | {icon[c['status']]} | {c['detail']} |" for c in report["checks"]]
    lines += ["", "Checks read commit metadata only. A high score is evidence, not proof, and a low one can have innocent causes such as imported repos or heavy rebasing."]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default=os.environ.get("GITHUB_ACTOR"))
    ap.add_argument("--repos", nargs="*", default=None, help="owner/name list (default: all your non-fork repos)")
    ap.add_argument("--exclude", nargs="*", default=["LULER"],
                    help="repo names to skip entirely (default: LULER)")
    ap.add_argument("--out", default="dist")
    a = ap.parse_args()
    if not a.user:
        sys.exit("--user is required")
    info, commits = collect(a.user, a.repos, a.exclude)
    report = analyse(info, commits)
    os.makedirs(a.out, exist_ok=True)
    with open(f"{a.out}/verified-activity.svg", "w") as f: f.write(badge(report))
    with open(f"{a.out}/verified-activity.md", "w") as f: f.write(markdown(a.user, report))
    with open(f"{a.out}/verified-activity.json", "w") as f:
        json.dump(report, f, indent=2, default=str)
    print(markdown(a.user, report))


if __name__ == "__main__":
    main()
