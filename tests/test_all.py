import json, re, subprocess, sys
from datetime import date
from pathlib import Path
from xml.etree import ElementTree as ET
import urllib.error, pytest
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts import metrics as M, generate as G
from scripts.github_client import Client, GitHubError
from scripts.svgkit import esc, validate_svg, THEMES, frame

ROOT = Path(__file__).resolve().parent.parent


def test_streaks_and_boundaries():
    days = {"2026-01-01": 1, "2026-01-02": 2, "2026-01-03": 0, "2026-01-04": 1, "2026-01-05": 1}
    assert M.streaks(days, date(2026, 1, 5)) == (2, 2)
    assert M.streaks(days, date(2026, 1, 6)) == (2, 2)   # yesterday counts
    assert M.streaks(days, date(2026, 1, 7)) == (0, 2)
    assert M.streaks({}, date(2026, 1, 1)) == (0, 0)


def test_monthly_weekly_levels():
    d = {"2026-01-31": 2, "2026-02-01": 4}
    assert M.monthly(d) == [("2026-01", 2), ("2026-02", 4)]
    assert M.weekly(d) == [6]
    assert set(M.levels({"a": 0, "b": 0}).values()) == {0}
    lv = M.levels({str(i): i for i in range(1, 21)}); assert lv["20"] == 4 and lv["1"] == 1


def test_parse_calendar_and_missing():
    ok = {"user": {"contributionsCollection": {"totalCommitContributions": 1, "totalPullRequestContributions": 0,
          "totalIssueContributions": 0, "totalRepositoryContributions": 0,
          "contributionCalendar": {"totalContributions": 3, "weeks": [{"contributionDays": [{"date": "2026-01-01", "contributionCount": 3}]}]}}}}
    assert M.parse_calendar(ok)["days"] == {"2026-01-01": 3}
    with pytest.raises(ValueError):
        M.parse_calendar({"user": None})


def test_languages():
    repos = [{"name": "a", "fork": False, "archived": False}, {"name": "f", "fork": True, "archived": False},
             {"name": "z", "fork": False, "archived": True}, {"name": "e", "fork": False, "archived": False}, {"name": "x", "fork": False, "archived": False}]
    lb = {"a": {"Py": 75, "JS": 25}, "f": {"C": 999}, "z": {"C": 999}, "e": {}, "x": {"Py": 1000}}
    r = M.languages(repos, lb, excluded=["x"])
    assert [n for n, _, _ in r] == ["Py", "JS"] and round(r[0][2]) == 75
    assert M.languages([], {}) == []


def test_event_description_has_no_commit_messages():
    ev = {"type": "PushEvent", "public": True, "repo": {"name": "u/r"}, "payload": {"size": 2, "commits": [{"message": "secret"}]}}
    assert M.describe_event(ev) == "Pushed 2 commits to r"
    assert M.describe_event({"type": "WatchEvent", "repo": {"name": "u/r"}, "payload": {}}) is None


class Resp:
    def __init__(self, body, headers=None): self.b, self.headers = body, headers or {}
    def read(self): return self.b.encode()
    def __enter__(self): return self
    def __exit__(self, *a): pass


def test_pagination_retry_and_ratelimit():
    calls = []
    def opener(req, timeout):
        calls.append(req.full_url)
        if len(calls) == 1:
            raise urllib.error.URLError("net")
        return Resp(json.dumps([1] * 100 if req.full_url.endswith("page=1") else [2]))
    c = Client("t", sleep=lambda s: None, opener=opener)
    assert len(c.paginate("/x")) == 101
    def rl(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 403, "x", {"X-RateLimit-Remaining": "0"}, None)
    with pytest.raises(GitHubError, match="rate limit"):
        Client("t", sleep=lambda s: None, opener=rl).get("/x")
    def down(req, timeout): raise urllib.error.URLError("down")
    with pytest.raises(GitHubError):
        Client("t", retries=2, sleep=lambda s: None, opener=down).get("/x")


def test_escape_and_validator():
    assert "<" not in esc("<script>") and "&quot;" in esc('"')
    assert validate_svg("<svg") and validate_svg('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><script/></svg>')
    bad = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><rect fill="url(https://x.io/a)"/></svg>'
    assert validate_svg(bad)
    assert validate_svg('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50"><text x="0" y="5" font-size="14">' + "w" * 50 + "</text></svg>")


def test_invalid_config(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "ROOT", tmp_path)
    (tmp_path / "config").mkdir()
    (tmp_path / "config/profile.json").write_text("{}")
    (tmp_path / "config/projects.json").write_text("[]")
    with pytest.raises(ValueError):
        G.load_config()


def test_project_url_validation(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "ROOT", tmp_path)
    (tmp_path / "config").mkdir()
    (tmp_path / "config/profile.json").write_text((ROOT / "config/profile.json").read_text())
    (tmp_path / "config/projects.json").write_text('[{"url":"javascript:alert(1)"}]')
    with pytest.raises(ValueError):
        G.load_config()


@pytest.fixture(scope="module")
def rendered():
    cfg, projects = G.load_config()
    D = json.loads((ROOT / "data/github.json").read_text()) if (ROOT / "data/github.json").exists() else G.empty_data()
    return G.render_all(cfg, projects, D, ROOT / "assets/generated"), cfg, projects, D


def test_all_svgs_valid_and_themes_consistent(rendered):
    res = rendered[0]
    names = {n for t, n in res}
    for n in names:
        assert ("light", n) in res and ("dark", n) in res
    for (t, n), svg in res.items():
        assert validate_svg(svg) == [], (t, n)
        assert "<script" not in svg and "http://" not in svg.replace("http://www.w3.org/2000/svg", "")


def test_deterministic(rendered):
    cfg, projects, D = rendered[1:]
    again = G.render_all(cfg, projects, D, ROOT / "assets/generated")
    assert again == rendered[0]


def test_empty_contributions_hidden_and_data_shows_cards():
    cfg, projects = G.load_config()
    res = G.render_all(cfg, projects, G.empty_data(), ROOT / "assets/generated")
    names = {n for _, n in res}
    assert not names & {"contrib-summary", "contrib-trend", "timeline"}
    D = G.empty_data()
    D["rolling"] = {"days": {"2026-01-01": 2, "2026-01-02": 1, "2026-01-03": 0}, "total": 3}
    D["today"] = "2026-01-03"
    res = G.render_all(cfg, projects, D, ROOT / "assets/generated")
    assert {"contrib-summary", "contrib-trend", "timeline"} <= {n for _, n in res}
    from scripts.readme import build
    assert "contrib-summary" in build(cfg, projects, D, {n for _, n in res})
    assert "contrib-summary" not in build(cfg, projects, G.empty_data(), names)


def test_generated_assets_exist_and_readme_refs():
    readme = (ROOT / "README.md").read_text()
    refs = re.findall(r'(?:src|srcset)="(assets/[^"]+)"', readme)
    assert refs
    for r in refs:
        assert (ROOT / r).exists(), r
    for url in re.findall(r"\]\((https?://[^)]+)\)|href=\"(https?://[^\"]+)\"", readme):
        assert all(c not in "".join(url) for c in " <>\"'")
    assert re.search(r"!\[|<img [^>]*alt=\"[^\"]+\"", readme)


def test_no_secrets_in_repo():
    pat = re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}")
    for p in ROOT.rglob("*"):
        if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts and p.suffix in {".svg", ".json", ".md", ".py", ".yml", ".html"}:
            assert not pat.search(p.read_text(errors="ignore")), p


def test_no_private_contact_published():
    assert "9665248981" not in (ROOT / "README.md").read_text()


def test_workflow_yaml_basics():
    t = (ROOT / ".github/workflows/update-profile.yml").read_text()
    for need in ("schedule:", "workflow_dispatch:", "permissions:", "contents: write", "concurrency:", "timeout-minutes:", "cron: '30 0 * * *'"):
        assert need in t
    assert "pull_request" not in t
    assert not re.search(r"uses: [^@\s]+@(v\d|main|master)\s", t), "actions must be pinned to SHAs"
