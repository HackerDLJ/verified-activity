# Verified Activity

A badge that shows your own GitHub activity looks real. It reads commit metadata (dates, signatures, messages, emails), scores how natural the pattern is, and writes a badge you can put in your profile README.

![verified activity](dist/verified-activity.svg)

It only checks **your own account**, using the token GitHub gives the workflow. It never reads code, only commit metadata.

## Why

Contribution graphs can be painted with back-dated commits, so a green graph proves little. This tool looks at things that are hard to fake together: timing gaps, regularity, message variety, signatures and how the graph matches real commits.

## Checks

| Check | What it looks for |
|---|---|
| Commit timing | Commit dates that lag the stated date by over 7 days, which suggests rewritten history |
| Impossible dates | Future-dated commits, or most commits older than the account |
| Daily rhythm | Commits on nearly every day with machine-like regularity |
| Bursts | One day holding a large share of all commits |
| Message variety | Many repeated commit messages |
| Author emails | Many different personal emails |
| Signed commits | Verified signatures add a small bonus |
| Calendar match | Info only: how many green days are backed by commits in the repos checked |

Score 80 or more is **verified**, 55 to 79 is **mixed signals**, below 55 is **not verified**. It needs at least 20 commits to judge.

A low score is a signal, not proof. Rebasing, squashing and imported repos can cause one. Private work won't show.

## Use it

1. Fork or copy this repo.
2. The workflow in `.github/workflows/verified-activity.yml` runs weekly and on demand. It uses the built-in token by default. For a fuller view, add a read-only personal access token as the secret `ACTIVITY_TOKEN`.
3. Add the badge to your profile README, replacing `USER` with your username:

```md
![verified activity](https://raw.githubusercontent.com/USER/verified-activity/main/dist/verified-activity.svg)
```

Run it by hand with the GitHub CLI logged in:

```bash
python verify_activity.py --user USER --out dist
python verify_activity.py --user USER --exclude some-repo another-repo
```

Use `--exclude` to skip any repo by name. Forks are skipped automatically.

## Tests

```bash
python -m unittest discover -s tests
```

The tests use made-up commit histories only: a natural one, an every-day one, a back-dated one and more.
