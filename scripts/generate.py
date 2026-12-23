"""Generate all SVG assets. Usage: python -m scripts.generate [--offline]"""
from __future__ import annotations
import json, os, sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from . import metrics as M
from .github_client import Client, GitHubError
from .svgkit import THEMES, validate_svg
from . import renderers as R

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "github.json"


def load_config():
    cfg = json.loads((ROOT / "config" / "profile.json").read_text())
    projects = json.loads((ROOT / "config" / "projects.json").read_text())
    for p in projects:
        if not p["url"].startswith("https://") or any(c in p["url"] for c in " \"'<>"):
            raise ValueError(f"invalid project url: {p['url']}")
    for k in ("name", "username", "statement", "headline", "technologies", "pillars"):
        if k not in cfg:
            raise ValueError(f"missing config key: {k}")
    return cfg, projects


def calendar(client, login, start: date, end: date):
    q = lambda a, b: M.parse_calendar(client.graphql(M.CAL_QUERY, {
        "login": login, "from": f"{a}T00:00:00Z", "to": f"{b}T23:59:59Z"}))
    return q(start, end)


def fetch(client: Client, cfg) -> dict:
    login, now = cfg["username"], datetime.now(timezone.utc)
    today = now.date()
    u = client.get(f"/users/{login}")
    repos = client.paginate(f"/users/{login}/repos?type=owner")
    repos = [{"name": r["name"], "fork": r["fork"], "archived": r["archived"], "stars": r["stargazers_count"],
              "forks": r["forks_count"]} for r in repos]
    elig = [r for r in repos if not r["fork"] and not r["archived"] and r["name"] not in cfg["excluded_repos"]]
    lang = {}
    for r in elig:
        try:
            lang[r["name"]] = client.get(f"/repos/{login}/{r['name']}/languages")
        except GitHubError:
            lang[r["name"]] = {}
    roll = calendar(client, login, today - timedelta(days=364), today)
    roll["days"] = {k: v for k, v in roll["days"].items() if (today - timedelta(days=364)).isoformat() <= k <= today.isoformat()}
    roll["total"] = sum(roll["days"].values())
    year = calendar(client, login, date(today.year, 1, 1), today)
    events = []
    try:
        for e in client.get(f"/users/{login}/events/public?per_page=50"):
            t = M.describe_event(e)
            if t and t not in [x["text"] for x in events]:
                events.append({"text": t, "date": e["created_at"][:10]})
    except GitHubError:
        pass
    return {"fetched_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "today": today.isoformat(),
            "user": {k: u[k] for k in ("public_repos", "followers", "following", "created_at")},
            "stars": sum(r["stars"] for r in repos if not r["fork"]), "forks": sum(r["forks"] for r in repos if not r["fork"]),
            "repos": [{k: r[k] for k in ("name", "fork", "archived")} for r in repos], "lang_bytes": lang,
            "rolling": roll, "year": {k: year[k] for k in ("total", "commits", "prs", "issues", "repos")},
            "events": events[:8]}


def empty_data():
    return {"fetched_at": "1970-01-01T00:00:00Z", "today": "1970-01-01", "user": {"public_repos": 0, "followers": 0, "following": 0, "created_at": ""},
            "stars": 0, "forks": 0, "repos": [], "lang_bytes": {}, "rolling": {"days": {}, "total": 0}, "year": {"total": 0, "commits": 0, "prs": 0, "issues": 0, "repos": 0}, "events": []}


def get_data(cfg, offline=False):
    if not offline:
        try:
            d = fetch(Client(), cfg)
            CACHE.write_text(json.dumps(d, indent=1, sort_keys=True))
            print("data: fetched live from GitHub API")
            return d, True
        except (GitHubError, ValueError, KeyError) as e:
            print(f"data: fetch failed ({e}); using last valid cache", file=sys.stderr)
    if CACHE.exists():
        print("data: using cached snapshot", CACHE.name)
        return json.loads(CACHE.read_text()), False
    print("data: no cache; rendering empty states", file=sys.stderr)
    return empty_data(), False


def render_all(cfg, projects, D, out: Path):
    results = {}
    cards = R.build_renderers(cfg, projects)
    for theme, T in THEMES.items():
        (out / theme).mkdir(parents=True, exist_ok=True)
        for fn in cards:
            out_ = fn(T, cfg, D)
            if out_ is None:
                continue
            name, svg = out_
            probs = validate_svg(svg)
            if probs:
                raise SystemExit(f"{theme}/{name}.svg invalid: {probs}")
            results[(theme, name)] = svg
    return results


def main(argv):
    cfg, projects = load_config()
    D, live = get_data(cfg, "--offline" in argv)
    out = ROOT / "assets" / "generated"
    res = render_all(cfg, projects, D, out)
    names = {n for _, n in res}
    for theme in THEMES:  # drop stale/hidden cards
        for old in (out / theme).glob("*.svg"):
            if old.stem not in names:
                old.unlink()
    for (theme, name), svg in sorted(res.items()):
        p = out / theme / f"{name}.svg"
        if not p.exists() or p.read_text() != svg:
            p.write_text(svg)
    from .readme import build
    (ROOT / "README.md").write_text(build(cfg, projects, D, names))
    total = 0
    for (theme, name), svg in sorted(res.items()):
        n = len(svg.encode()); total += n
        print(f"{theme}/{name}.svg {n/1024:.1f} KB")
    print(f"total {total/1024:.1f} KB across {len(res)} files")


if __name__ == "__main__":
    main(sys.argv[1:])
