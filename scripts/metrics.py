"""Pure calculations over normalized GitHub data. No I/O."""
from __future__ import annotations
from datetime import date, timedelta
from collections import defaultdict

CAL_QUERY = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){contributionsCollection(from:$from,to:$to){
totalCommitContributions totalPullRequestContributions totalIssueContributions totalRepositoryContributions
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def parse_calendar(data) -> dict:
    """Normalize GraphQL contributionsCollection -> {days:{iso:count}, totals}."""
    try:
        c = data["user"]["contributionsCollection"]
        days = {}
        for w in c["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]:
                days[d["date"]] = int(d["contributionCount"])
    except (KeyError, TypeError) as e:
        raise ValueError("malformed calendar response") from e
    return {"days": dict(sorted(days.items())), "commits": c["totalCommitContributions"],
            "prs": c["totalPullRequestContributions"], "issues": c["totalIssueContributions"],
            "repos": c["totalRepositoryContributions"], "total": c["contributionCalendar"]["totalContributions"]}


def streaks(days: dict, today: date) -> tuple[int, int]:
    """(current, longest). Current streak may end today or yesterday (today not over yet)."""
    longest = run = 0
    prev = None
    for iso in sorted(days):
        d = date.fromisoformat(iso)
        if days[iso] > 0:
            run = run + 1 if prev and (d - prev).days == 1 else 1
            longest = max(longest, run)
            prev = d
        else:
            run, prev = 0, None
    cur, d = 0, today
    if days.get(d.isoformat(), 0) == 0:
        d -= timedelta(days=1)
    while days.get(d.isoformat(), 0) > 0:
        cur += 1
        d -= timedelta(days=1)
    return cur, longest


def monthly(days: dict) -> list[tuple[str, int]]:
    m = defaultdict(int)
    for iso, n in days.items():
        m[iso[:7]] += n
    return sorted(m.items())


def weekly(days: dict) -> list[int]:
    """Totals per 7-day block, oldest first (aligned to first day present)."""
    keys = sorted(days)
    return [sum(days[k] for k in keys[i:i + 7]) for i in range(0, len(keys), 7)]


def levels(days: dict) -> dict:
    """Map each date -> level 0..4 using quartiles of non-zero counts (deterministic)."""
    nz = sorted(v for v in days.values() if v > 0)
    if not nz:
        return {k: 0 for k in days}
    q = [nz[min(len(nz) - 1, int(len(nz) * f))] for f in (0.25, 0.5, 0.75)]
    out = {}
    for k, v in days.items():
        out[k] = 0 if v == 0 else 1 if v <= q[0] else 2 if v <= q[1] else 3 if v <= q[2] else 4
    return out


def languages(repos: list, lang_bytes: dict, excluded=()) -> list[tuple[str, int, float]]:
    """Aggregate language bytes over eligible repos. Excludes forks, archived, excluded; skips empties."""
    tot = defaultdict(int)
    for r in repos:
        if r.get("fork") or r.get("archived") or r["name"] in excluded:
            continue
        for lang, b in (lang_bytes.get(r["name"]) or {}).items():
            tot[lang] += int(b)
    s = sum(tot.values())
    if not s:
        return []
    return [(k, v, v / s * 100) for k, v in sorted(tot.items(), key=lambda kv: (-kv[1], kv[0]))]


def describe_event(ev: dict) -> str | None:
    """Human-readable line for a *public* event, or None if unsuitable. Never includes commit messages."""
    repo = ev.get("repo", {}).get("name", "").split("/")[-1]
    t, p = ev.get("type"), ev.get("payload", {})
    if not ev.get("public", True) or not repo:
        return None
    if t == "PushEvent":
        n = p.get("size") or len(p.get("commits", []))
        return f"Pushed {n} commit{'s' if n != 1 else ''} to {repo}" if n else f"Pushed to {repo}"
    if t == "PullRequestEvent" and p.get("action") in ("opened", "closed"):
        merged = p.get("pull_request", {}).get("merged")
        return f"{'Merged' if merged else p['action'].capitalize()} a pull request in {repo}"
    if t == "ReleaseEvent":
        return f"Published a release in {repo}"
    if t == "CreateEvent" and p.get("ref_type") == "repository":
        return f"Created repository {repo}"
    return None
