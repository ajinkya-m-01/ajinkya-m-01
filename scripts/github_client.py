"""Minimal GitHub REST/GraphQL client: timeouts, bounded retries, backoff, pagination."""
from __future__ import annotations
import json, time, urllib.request, urllib.error, os

API = "https://api.github.com"


class GitHubError(Exception):
    pass


class Client:
    def __init__(self, token: str | None = None, retries: int = 3, timeout: int = 20, sleep=time.sleep, opener=None):
        self.token = token if token is not None else os.environ.get("GITHUB_TOKEN")
        self.retries, self.timeout, self.sleep = retries, timeout, sleep
        self.opener = opener or urllib.request.urlopen

    def _req(self, url, data=None):
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-renderer",
                   "X-GitHub-Api-Version": "2022-11-28"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        body = json.dumps(data).encode() if data is not None else None
        last = None
        for attempt in range(self.retries + 1):
            try:
                req = urllib.request.Request(url, data=body, headers=headers)
                with self.opener(req, timeout=self.timeout) as r:
                    return json.loads(r.read().decode()), dict(r.headers)
            except urllib.error.HTTPError as e:
                last = e
                remaining = e.headers.get("X-RateLimit-Remaining") if e.headers else None
                if e.code in (403, 429) and remaining == "0":
                    raise GitHubError("rate limit exhausted") from e
                if e.code in (500, 502, 503, 504, 429) and attempt < self.retries:
                    self.sleep(2 ** attempt)
                    continue
                raise GitHubError(f"HTTP {e.code} for {url.split('?')[0]}") from e
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
                last = e
                if attempt < self.retries:
                    self.sleep(2 ** attempt)
                    continue
        raise GitHubError(f"request failed: {type(last).__name__}")

    def get(self, path):
        return self._req(API + path)[0]

    def paginate(self, path, per_page=100, max_pages=10):
        out = []
        sep = "&" if "?" in path else "?"
        for page in range(1, max_pages + 1):
            chunk = self.get(f"{path}{sep}per_page={per_page}&page={page}")
            if not isinstance(chunk, list):
                raise GitHubError("expected list response")
            out += chunk
            if len(chunk) < per_page:
                break
        return out

    def graphql(self, query, variables=None):
        res, _ = self._req(API + "/graphql", {"query": query, "variables": variables or {}})
        if "errors" in res or "data" not in res:
            raise GitHubError("GraphQL error")
        return res["data"]
