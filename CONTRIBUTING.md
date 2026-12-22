# Contributing

Issues and pull requests are welcome.

```bash
git clone https://github.com/HackerDLJ/verified-activity
cd verified-activity
pip install -e . ruff
ruff check .
python -m unittest discover -s tests
```

- Scoring lives in `src/verified_activity/analysis.py` and makes no network calls. Keep it that way.
- Test with made-up commit histories, never a real person's data.
- Do not add runtime dependencies without opening an issue first.
- Keep the tool about checking your own account. Features for ranking or exposing other people are out of scope.

Be respectful and assume good faith. Maintainers may remove abusive comments.
