"""Minimal GitHub API client built on the standard library (no dependencies)."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import datetime
from typing import Any

API = "https://api.github.com"
API_VERSION = "2022-11-28"


class GitHubError(RuntimeError):
    """A GitHub API call failed in a way the user can act on."""


def parse_time(value: str) -> datetime:
    """Parse GitHub's ISO-8601 timestamps (they end in ``Z``)."""
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class Client:
    def __init__(self, token: str | None, opener: Callable[..., Any] = urllib.request.urlopen):
        self._token = token
        self._open = opener

    def _request(self, url: str, body: dict | None = None) -> Any:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": API_VERSION,
            "User-Agent": "verified-activity",
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(url, data=data, headers=headers)
        try:
            with self._open(request, timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as err:
            raise GitHubError(self._explain(err)) from err
        except urllib.error.URLError as err:
            raise GitHubError(f"could not reach GitHub: {err.reason}") from err

    @staticmethod
    def _explain(err: urllib.error.HTTPError) -> str:
        if err.code == 401:
            return "GitHub rejected the token (401). Check the token you passed."
        if err.code == 403 and err.headers.get("X-RateLimit-Remaining") == "0":
            return "GitHub rate limit reached. Pass a token or try again later."
        if err.code == 404:
            return f"not found or no access (404): {err.url}"
        return f"GitHub returned HTTP {err.code} for {err.url}"

    def get(self, path: str) -> Any:
        return self._request(f"{API}/{path.lstrip('/')}")

    def graphql(self, query: str, variables: dict) -> dict:
        result = self._request(f"{API}/graphql", {"query": query, "variables": variables})
        if result.get("errors"):
            raise GitHubError(f"GraphQL error: {result['errors'][0].get('message', 'unknown')}")
        return result["data"]
