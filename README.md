# Verified Activity

Verified Activity checks whether your own commit history looks natural and turns the result into a badge for your profile. It runs in GitHub Actions every week, so the badge stays up to date by itself.

![Verified Activity: a score out of 100 with the checks behind it](https://raw.githubusercontent.com/HackerDLJ/verified-activity/main/assets/banner.png)

[![CI](https://github.com/HackerDLJ/verified-activity/actions/workflows/ci.yml/badge.svg)](https://github.com/HackerDLJ/verified-activity/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/HackerDLJ/verified-activity/blob/main/LICENSE)

<a href="https://github.com/HackerDLJ/verified-activity/blob/main/dist/verified-activity.md"><picture><source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/HackerDLJ/verified-activity/main/dist/verified-activity-light.svg"><img src="https://raw.githubusercontent.com/HackerDLJ/verified-activity/main/dist/verified-activity.svg" alt="Verified Activity: the author's own live badge"></picture></a>

## Connect

It's free, and there's no sign-up or server.

**1. Add the workflow.** In your profile repository, create `.github/workflows/verified-activity.yml`:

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
      - uses: HackerDLJ/verified-activity@v1.2.0
      - run: |
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git add dist
          git diff --cached --quiet || (git commit -m "Update badge" && git push)
```

**2. Run it once.** Open the **Actions** tab, choose **Verified Activity**, then **Run workflow**.

**3. Show the badge.** Add this to your README. It follows each visitor's light or dark mode:

```html
<picture>
  <source media="(prefers-color-scheme: light)" srcset="dist/verified-activity-light.svg">
  <img src="dist/verified-activity.svg" alt="verified activity">
</picture>
```

## The badge

It's drawn with contribution squares and animates by itself. The colour follows the score, and it stays still for people who turn off animations.

| Score | Badge |
|---|---|
| 80 to 100 | <picture><source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/HackerDLJ/verified-activity/main/assets/badge-92-light.svg"><img src="https://raw.githubusercontent.com/HackerDLJ/verified-activity/main/assets/badge-92.svg" alt="Verified, 92 out of 100"></picture> |
| 55 to 79 | <picture><source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/HackerDLJ/verified-activity/main/assets/badge-63-light.svg"><img src="https://raw.githubusercontent.com/HackerDLJ/verified-activity/main/assets/badge-63.svg" alt="Mixed signals, 63 out of 100"></picture> |
| 0 to 54 | <picture><source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/HackerDLJ/verified-activity/main/assets/badge-24-light.svg"><img src="https://raw.githubusercontent.com/HackerDLJ/verified-activity/main/assets/badge-24.svg" alt="Not verified, 24 out of 100"></picture> |

## How it works

Contribution graphs can be filled with back-dated commits, so a green graph says little by itself. Verified Activity looks at the commit metadata behind it. It never reads your code.

1. **Reads** your public commit metadata through the REST API, and your contribution calendar through the GraphQL API.
2. **Checks** it for signs of rewritten dates, machine-like patterns, repeated messages and more.
3. **Scores** it from 0 to 100 and explains every point in a [readable report](https://github.com/HackerDLJ/verified-activity/blob/main/dist/verified-activity.md).
4. **Updates** the badge in your repository each week.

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

## Inputs and outputs

| Input | Default | Purpose |
|---|---|---|
| `user` | repository owner | Account to check |
| `token` | built-in token | Token used for reading; the default sees public activity |
| `exclude` | none | Space-separated repository names to skip |
| `out` | `dist` | Output folder |
| `min-score` | `0` | Fail the step below this score |

Outputs: `score` (0 to 100, empty if there is too little data) and `verdict`.

## Command line

Needs Python 3.10 or later and has no dependencies.

```bash
pip install git+https://github.com/HackerDLJ/verified-activity
export GITHUB_TOKEN=...   # a read-only token
verified-activity --user YOUR_NAME --exclude some-repo
```

## Limitations

- **The score is a signal, not proof.** The thresholds are hand-picked heuristics and have not been measured against a labelled dataset.
- **It can be fooled.** Git lets anyone set both commit dates, so a careful forger can pass.
- **Honest histories can score low.** Rebasing, imports and automated commits all look unusual.
- **Coverage is partial.** It reads up to 500 commits per repository on the default branch and skips forks.
- **It is for your own account.** Please don't use it to judge or accuse other people.

This is an independent project. It is not made, endorsed or certified by GitHub, and its "verified" result is unrelated to GitHub's own Verified badges. GitHub is a trademark of GitHub, Inc.

## Resources

- [Support](https://github.com/HackerDLJ/verified-activity/blob/main/SUPPORT.md)
- [Privacy](https://github.com/HackerDLJ/verified-activity/blob/main/PRIVACY.md)
- [Security](https://github.com/HackerDLJ/verified-activity/blob/main/SECURITY.md)
- [Contributing](https://github.com/HackerDLJ/verified-activity/blob/main/CONTRIBUTING.md)
- [Changelog](https://github.com/HackerDLJ/verified-activity/blob/main/CHANGELOG.md)
- [MIT License](https://github.com/HackerDLJ/verified-activity/blob/main/LICENSE)
