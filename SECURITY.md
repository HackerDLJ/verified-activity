# Security

Please report vulnerabilities privately through the repository's **Security** tab, not in a public issue.
Only the latest release receives fixes.

## Token handling

- The token is read from the environment and sent only to `api.github.com`.
- It is never written to the badge, reports or logs.
- The tool only makes read requests. The workflow needs `contents: write` solely to commit the badge.
- If you supply your own token, use a fine-grained one with read-only access.

## What gets published

The reports hold totals and percentages, not email addresses, commit messages or repository names.
Names of skipped repositories can appear in workflow logs, so take care if you use a token that sees private repositories.
