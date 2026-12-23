# Development

Stdlib-only Python (3.12+). Tests need `pytest`.

```bash
export GITHUB_TOKEN=$(gh auth token)      # optional locally; Actions supplies its own
python -m scripts.generate                 # fetch + render (falls back to data/github.json on failure)
python -m scripts.generate --offline       # render from cached snapshot
python -m pytest -q
python -m scripts.preview                  # writes preview/index.html and opens it
```

## Layout
`config/` content (profile, projects) · `scripts/svgkit.py` themes, escaping, validator · `scripts/renderers.py` cards · `scripts/readme.py` README builder · `scripts/metrics.py` · `scripts/github_client.py`
`scripts/renderers.py` cards · `scripts/metrics.py` calculations · `scripts/github_client.py` REST/GraphQL ·
`assets/generated/{light,dark}` output · `data/github.json` last valid public snapshot.

## Methodology
- Lifetime: public repos, stars/forks (non-fork repos), followers — REST.
- Rolling 365 days and current year: GraphQL `contributionsCollection` (public contributions for the token's viewer view; private contributions are not included unless the profile setting shows them).
- Streaks: consecutive days with ≥1 contribution; current streak may end today or yesterday.
- Levels 0–4: quartiles of non-zero days in the window (not GitHub's thresholds).
- Languages: bytes from `/languages` for non-fork, non-archived, non-excluded repos. Not a skill measure.
- Events: public events only, rendered as generic sentences (no commit messages).

## Animations
CSS keyframes inside SVG (rise/fade, stroke draw via `pathLength=1`, limited-iteration dash flow, bar grow, staggered cell fade). Static state is the final state; `prefers-reduced-motion` disables all. Numbers fade in (no digit-tick counters, which GitHub's sanitizer cannot do without JS).

## Activating (not done yet)
Workflow uses only `GITHUB_TOKEN` (`contents: write`). Actions are pinned to SHAs. Review, commit, push, then run the workflow manually once.
