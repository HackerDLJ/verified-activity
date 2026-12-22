# Verified Activity

[![CI](https://github.com/HackerDLJ/verified-activity/actions/workflows/ci.yml/badge.svg)](https://github.com/HackerDLJ/verified-activity/actions/workflows/ci.yml)
[![verified activity](https://raw.githubusercontent.com/HackerDLJ/verified-activity/main/dist/verified-activity.svg)](dist/verified-activity.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A GitHub Action that checks whether your own commit history looks natural and turns the result into a badge for your profile README.

Contribution graphs can be filled with back-dated commits, so a green graph says little by itself. This action looks at the commit metadata behind it and shows how it reached its score.

**Works with GitHub** through GitHub Actions, the REST API and the GraphQL API.

## Quick start

Add `.github/workflows/verified-activity.yml` to your profile repository:

```yaml
name: Verified Activity
on:
  schedule:
    - cron: "0 4 * * 1"
  workflow_dispatch:

permissions:
  contents: write

jobs:
  badge:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: HackerDLJ/verified-activity@v1.0.0
      - run: |
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git add dist
          git diff --cached --quiet || (git commit -m "Update badge" && git push)
```

Run it once from the **Actions** tab, then add this to your README:

```md
![verified activity](dist/verified-activity.svg)
```

## Inputs and outputs

| Input | Default | Purpose |
|---|---|---|
| `user` | repository owner | Account to check |
| `token` | built-in token | Token used for reading; the default sees public activity |
| `exclude` | none | Space-separated repository names to skip |
| `out` | `dist` | Output folder |
| `min-score` | `0` | Fail the step below this score |

Outputs: `score` (0 to 100, empty if there is too little data) and `verdict`.

## How the score works

It starts at 100. Each check can subtract points, and signed commits can win a few back.

| Check | Looks for | Effect |
|---|---|---|
| Commit timing | Commits recorded over 7 days after their stated date | up to -35 |
| Impossible dates | Future dates, or most commits older than the account | up to -25 |
| Daily rhythm | Commits nearly every day, or in machine-like amounts | up to -25 |
| Message variety | The same messages over and over | up to -20 |
| Bursts | One day holding over 35% of commits | -10 |
| Author emails | More than six personal addresses | -6 |
| Signed commits | Verified signatures | up to +8 |
| Calendar match | Green days backed by commits found | information only |

80 and above is **verified**, 55 to 79 is **mixed signals**, and below 55 is **not verified**. Fewer than 20 commits gives no score.

## Limitations

- **The score is a signal, not proof.** The thresholds are hand-picked heuristics and have not been measured against a labelled dataset.
- **It can be fooled.** Git lets anyone set both commit dates, so a careful forger can pass.
- **Honest histories can score low.** Rebasing, imports and automated commits all look unusual.
- **Coverage is partial.** It reads up to 500 commits per repository on the default branch and skips forks.
- **It is for your own account.** Please don't use it to judge or accuse other people.

This is an independent project. It is not made, endorsed or certified by GitHub, and its "verified" result is unrelated to GitHub's own Verified badges. GitHub is a trademark of GitHub, Inc.

## GitHub APIs used

- **GraphQL:** account creation date and contribution calendar, in one request
- **REST:** repository list and commit metadata

## Command line

Needs Python 3.10 or later and has no dependencies.

```bash
pip install git+https://github.com/HackerDLJ/verified-activity
export GITHUB_TOKEN=...   # a read-only token
verified-activity --user YOUR_NAME --exclude some-repo
```

## Project files

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [MIT License](LICENSE)
