"""Card renderers. Each takes (T, cfg, D) and returns (name, svg) or None when the card should be hidden.
Modular cards are CW wide so they flow two-per-row on desktop and stack on mobile."""
from __future__ import annotations
from datetime import date
from . import metrics as M
from .svgkit import frame, panel, text, esc, tw, wrap, fmt, icon

W, CW = 800, 400
BUMP = 1.2  # svgkit.text adds this to sizes < 16


def label(x, y, s, T):
    return text(x, y, s.upper(), 11, "accent", 500, T=T, extra='letter-spacing="1.6"')


def has_contrib(D):
    return D["rolling"]["total"] > 0


# ---------------- hero ----------------
def monogram(x, y, T, s=1.0, delay=0):
    return (f'<g transform="translate({x} {y}) scale({s})" fill="none" stroke-linecap="round" stroke-linejoin="round">'
            f'<path pathLength="1" class="draw" d="M0-34 29.4-17V17L0 34-29.4 17V-17Z" stroke="{T["border"]}" stroke-width="1.5" style="animation-delay:{delay}s"/>'
            f'<path pathLength="1" class="draw" d="M-17 15V-13L0 4 17-13V15" stroke="url(#ac)" stroke-width="3" style="animation-delay:{delay+.3}s"/>'
            f'<path pathLength="1" class="draw" d="M-7 15 0 5 7 15" stroke="{T["text"]}" stroke-width="1.6" style="animation-delay:{delay+.7}s"/></g>')


def hero(T, cfg, D):
    H = 346
    b = f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14" fill="url(#grid)" opacity=".7"/>'
    b += '<ellipse cx="660" cy="110" rx="280" ry="190" fill="url(#gl)" class="fade"/>'
    for i, r in enumerate((170, 126, 82)):
        b += (f'<rect x="{660-r/2}" y="{170-r/2}" width="{r}" height="{r}" fill="none" stroke="{T["border"]}" '
              f'transform="rotate({45 if i%2==0 else 0} 660 170)" class="fade" style="animation-delay:{.2*i}s"/>')
    sig = [("M610 330V292H690V250H746V212H780", (780, 212)), ("M590 190H650V150H724", (724, 150)),
           ("M640 40V74H710V30H770", (770, 30))]
    for i, (d, (cx, cy)) in enumerate(sig):
        b += f'<path pathLength="1" class="draw" d="{d}" fill="none" stroke="url(#ac)" stroke-width="1.6" style="animation-delay:{.4+.25*i}s"/>'
        b += f'<path pathLength="1" class="flow" d="{d}" fill="none" stroke="{T["text"]}" stroke-width="1.5" opacity=".35"/>'
        b += f'<circle cx="{cx}" cy="{cy}" r="4" fill="{T["bg"]}" stroke="{T["accent"]}" stroke-width="1.6" class="fade" style="animation-delay:1.4s"/>'
    b += f'<rect x="0" y="0" width="90" height="{H}" fill="url(#ac)" opacity="0" class="sweep"/>'
    b += monogram(86, 84, T, 1.0)
    b += text(52, 164, "SOFTWARE DEVELOPER  ·  CYBERSECURITY", 13, "accent", 500, T=T, cls="rise", extra='letter-spacing="2.8" style="animation-delay:.2s"')
    b += f'<rect x="52" y="176" width="64" height="2" fill="url(#ac)" class="rise" style="animation-delay:.3s"/>'
    b += text(48, 238, cfg["name"], 60, "text", 600, T=T, cls="rise", extra='letter-spacing="-1.2" style="animation-delay:.35s"')
    b += text(52, 278, "Building intelligent software.", 24, "text", 400, T=T, cls="rise", extra='style="animation-delay:.55s"')
    b += text(52, 312, "Engineering secure systems.", 24, "url(#ac)", 500, T=T, cls="rise", extra='style="animation-delay:.7s"')
    return "hero", frame(W, H, T, f'{cfg["name"]} — {cfg["headline"]}', cfg["statement"], b)


# ---------------- pillars ----------------
def pillar_card(i):
    def r(T, cfg, D):
        p = cfg["pillars"][i]; h = 132
        b = panel(14, 14, 56, 56, T, 12, "surface") + icon(p["icon"], 26, 26, T, 1.4)
        b += text(88, 34, p["n"], 11, "accent", 500, T=T, mono=True, extra='letter-spacing="1.5"')
        b += text(88, 58, p["title"], 20, "text", 500, T=T)
        for j, ln in enumerate(wrap(p["text"], 14.2, CW - 88 - 16)[:3]):
            b += text(88, 80 + j * 19, ln, 13, "muted", T=T)
        return f"pillar-{i+1}", frame(CW, 132, T, f'{p["n"]} {p["title"]}', p["text"], f'<g class="rise" style="animation-delay:{i*.1}s">{b}</g>')
    return r


# ---------------- chips cards (stack / security / AI) ----------------
def _layout(its):
    rows, row, cur = [], [], 0
    for it in its:
        w = tw(it, 13.7) + 18
        if cur + w > CW - 32 and row:
            rows.append(row); row, cur = [], 0
        row.append((it, w, cur)); cur += w + 6
    rows.append(row)
    return rows, 56 + len(rows) * 34 + 6


def chips_card(name, title, items, group=None):
    def r(T, cfg, D):
        its = items(cfg) if callable(items) else items
        ttl = title
        rows, h = _layout(its)
        if group:  # equalise heights across a row of cards
            h = max(_layout(g(cfg) if callable(g) else g)[1] for g in group)
        b = f'<circle cx="22" cy="26" r="3.5" fill="url(#ac)"/>' + text(34, 31, ttl, 15, "text", 500, T=T)
        for ri, rw in enumerate(rows):
            for it, w, off in rw:
                px, py = 16 + off, 46 + ri * 34
                b += f'<rect x="{px}" y="{py}" width="{w:.0f}" height="26" rx="13" fill="{T["surface2"]}" stroke="{T["border"]}"/>'
                b += text(px + 9, py + 18, it, 12.5, "text", T=T)
        return name, frame(CW, h, T, ttl, ", ".join(its), f'<g class="rise">{b}</g>')
    return r


def tech_cards(cfg):
    items = list(cfg["technologies"].items())
    return [chips_card(f"stack-{i+1}", k, v, group=[items[i - i % 2][1], items[i - i % 2 + 1][1]]) for i, (k, v) in enumerate(items)]


# ---------------- projects ----------------
def _visual(kind, ox, oy, T):
    a, a2, t, bd = T["accent"], T["accent2"], T["text"], T["muted"]
    s = f'<g fill="none" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" class="fade">'
    if kind == "trak":
        for r in range(3):
            y = oy + 14 + r * 18
            s += f'<rect x="{ox+10}" y="{y}" width="11" height="11" rx="3" stroke="{a}"/>'
            if r < 2:
                s += f'<path d="M{ox+13} {y+5.5}l2.5 2.5 4-5" stroke="{a2}"/>'
            s += f'<path d="M{ox+28} {y+5.5}H{ox+[56,50,40][r]}" stroke="{bd}"/>'
    elif kind == "jobs":
        s += f'<circle cx="{ox+28}" cy="{oy+24}" r="9" stroke="{a}"/><path d="M{ox+10} {oy+56}q18-26 36 0" stroke="{a}"/>'
        s += f'<circle cx="{ox+46}" cy="{oy+42}" r="10" stroke="{a2}" fill="{T["surface"]}"/><path d="M{ox+53} {oy+49}l8 8" stroke="{a2}"/>'
    elif kind == "fixly":
        s += f'<path d="M{ox+8} {oy+34}L{ox+34} {oy+10}L{ox+60} {oy+34}M{ox+15} {oy+29}V{oy+58}H{ox+53}V{oy+29}" stroke="{a}"/>'
        s += f'<path d="M{ox+26} {oy+50}L{ox+40} {oy+36}" stroke="{a2}"/><circle cx="{ox+43}" cy="{oy+33}" r="5" stroke="{a2}"/>'
    elif kind == "shift":
        s += f'<circle cx="{ox+30}" cy="{oy+30}" r="20" stroke="{a}"/><path d="M{ox+30} {oy+18}V{oy+30}L{ox+39} {oy+35}" stroke="{a}"/>'
        s += f'<circle cx="{ox+50}" cy="{oy+50}" r="11" stroke="{a2}" fill="{T["surface"]}"/><path d="M{ox+50} {oy+44}V{oy+56}M{ox+46} {oy+47}h6M{ox+48} {oy+53}h6" stroke="{a2}" stroke-width="1.5"/>'
    elif kind == "echelon":
        for i, hh in enumerate((16, 26, 20, 38, 48)):
            s += f'<rect x="{ox+8+i*11}" y="{oy+58-hh}" width="7" height="{hh}" rx="2" stroke="{a}"/>'
        s += f'<path d="M{ox+8} {oy+36}L{ox+30} {oy+26}L{ox+42} {oy+30}L{ox+62} {oy+10}" stroke="{a2}"/>'
    else:
        s += f'<rect x="{ox+6}" y="{oy+12}" width="56" height="44" rx="6" stroke="{a}"/><path d="M{ox+6} {oy+24}H{ox+62}" stroke="{a}"/>'
        s += f'<path d="M{ox+20} {oy+50}V{oy+34}L{ox+34} {oy+44}L{ox+48} {oy+34}V{oy+50}" stroke="{a2}"/>'
    return s + "</g>"


def project_card(p, i):
    def r(T, cfg, D):
        h = 138
        b = panel(16, 28, 72, 72, T, 14) + _visual(p.get("visual", ""), 18, 30, T)
        b += text(106, 38, p["category"].upper(), 11, "accent", 500, T=T, extra='letter-spacing="1.6"')
        b += text(106, 62, p["name"], 21, "text", 500, T=T)
        for j, ln in enumerate(wrap(p["description"], 14.2, CW - 106 - 16)[:2]):
            b += text(106, 84 + j * 18, ln, 13, "muted", T=T)
        host = p["url"].split("//")[1].rstrip("/")
        b += text(106, 126, host, 12, "accent", 500, T=T, mono=True)
        if p.get("stack"):
            b += text(CW - 16, 126, " · ".join(p["stack"]), 12, "muted", anchor="end", T=T)
        b += text(CW - 16, 38, "↗", 16, "muted", anchor="end", T=T)
        slug = f"project-{i+1}"
        return slug, frame(CW, h, T, f'{p["name"]} — {p["category"]}', p["description"], f'<g class="rise" style="animation-delay:{i*.08}s">{b}</g>')
    return r


# ---------------- GitHub ----------------
def _tile(x, y, w, lab, val, T, delay=0):
    s = panel(x, y, w, 58, T, 8)
    s += text(x + 12, y + 20, lab.upper(), 11, "muted", 500, T=T, extra='letter-spacing="1.2"')
    s += text(x + 12, y + 47, val, 24, "text", 500, T=T, cls="rise", extra=f'style="animation-delay:{delay}s"')
    return s


def repo_stats(T, cfg, D):
    u = D["user"]
    since = u["created_at"][:4] or "—"
    items = [("Repositories", fmt(u["public_repos"])), ("Stars", fmt(D["stars"])), ("Forks", fmt(D["forks"])),
             ("Followers", fmt(u["followers"])), ("Following", fmt(u["following"])), ("Member since", since)]
    b = label(16, 28, "Public repositories", T)
    for i, (l, v) in enumerate(items):
        r, c = divmod(i, 2)
        b += _tile(16 + c * 190, 44 + r * 68, 178, l, v, T, i * .06)
    return "repo-stats", frame(CW, 270, T, "Public GitHub statistics",
                               ", ".join(f"{l} {v}" for l, v in items), b)


def languages(T, cfg, D):
    langs = M.languages(D["repos"], D["lang_bytes"], cfg["excluded_repos"])
    top = langs[:5]; rest = sum(p for _, _, p in langs[5:])
    rows = [(n, p) for n, _, p in top] + ([("Other", rest)] if rest >= 0.1 else [])
    b = label(16, 28, "Languages · by repository bytes", T)
    if not rows:
        b += text(16, 70, "No language data available.", 14, "muted", T=T)
    for i, (n, p) in enumerate(rows):
        y = 46 + i * 30
        b += text(16, y + 14, n, 14, "text", T=T)
        b += f'<rect x="116" y="{y+3}" width="206" height="12" rx="6" fill="{T["surface2"]}"/>'
        b += f'<rect class="fade" x="116" y="{y+3}" width="{max(4, p/100*206):.1f}" height="12" rx="6" fill="url(#ac)" style="animation-delay:{i*.1}s"/>'
        b += text(CW - 16, y + 14, f"{p:.1f}%" if p >= .1 else "<0.1%", 13, "muted", anchor="end", T=T, mono=True)
    b += text(16, 254, "Share of bytes, not a measure of expertise.", 11, "muted", T=T)
    return "languages", frame(CW, 270, T, "Language distribution",
                             ", ".join(f"{n} {p:.1f}%" for n, p in rows) or "No data", b)


def _act_h(D):
    return 52 + max(len(D.get("events", [])[:5]), 3) * 44 + 40


def activity(T, cfg, D):
    ev = D.get("events", [])[:5]; H = _act_h(D)
    b = label(16, 28, "Recent public activity", T)
    if not ev:
        b += text(16, 70, "No recent public events.", 14, "muted", T=T)
    for i, e in enumerate(ev):
        y = 52 + i * 44
        b += f'<circle cx="22" cy="{y+9}" r="3.5" fill="none" stroke="{T["accent"]}" stroke-width="1.5"/>'
        b += text(36, y + 14, e["text"], 14, "text", T=T)
        b += text(36, y + 32, e["date"], 11, "muted", T=T, mono=True)
    ts = D["fetched_at"].replace("T", " ")[:16] + " UTC"
    b += text(16, H - 14, f"Generated {ts} · not live", 11, "muted", T=T)
    return "activity", frame(CW, H, T, "Recent public activity", f"{len(ev)} recent public events. Generated {ts}.", b)


def contrib_summary(T, cfg, D):
    if not has_contrib(D):
        return None
    r, y, H = D["rolling"], D["year"], _act_h(D)
    cur, lng = M.streaks(r["days"], date.fromisoformat(D["today"]))
    active = sum(1 for v in r["days"].values() if v)
    items = [("Contributions", fmt(r["total"])), ("Active days", f"{active}"), ("Current streak", f"{cur} d"), ("Longest streak", f"{lng} d")]
    b = label(16, 28, "Contributions · rolling 365 days", T)
    for i, (l, v) in enumerate(items):
        rr, c = divmod(i, 2)
        b += _tile(16 + c * 190, 44 + rr * 68, 178, l, v, T, i * .06)
    b += text(16, 196, f'{y["year"] if "year" in y else D["today"][:4]}: {fmt(y["total"])} contributions', 13, "text", T=T)
    b += text(16, 216, f'{y["commits"]} commits · {y["prs"]} PRs · {y["issues"]} issues', 12, "muted", T=T)
    return "contrib-summary", frame(CW, H, T, "Contribution summary",
                                    f'{r["total"]} public contributions in 365 days; current streak {cur} days; longest {lng} days.', b)


def contrib_trend(T, cfg, D):
    if not has_contrib(D):
        return None
    days = D["rolling"]["days"]; wk = M.weekly(days); mx = max(wk) or 1
    b = label(16, 28, "Weekly trend", T) + panel(16, 38, 368, 70, T, 8)
    pts = " ".join(f"{28+i*(344)/max(1,len(wk)-1):.1f},{98-(v/mx)*50:.1f}" for i, v in enumerate(wk))
    b += f'<polyline pathLength="1" class="draw" points="{pts}" fill="none" stroke="url(#ac)" stroke-width="2" stroke-linejoin="round"/>'
    b += label(16, 134, "Monthly · last 12 months", T)
    mo = M.monthly(days)[-12:]; mx2 = max([v for _, v in mo] + [1])
    for i, (mk, v) in enumerate(mo):
        hh = max(2, v / mx2 * 56) if v else 2; x = 18 + i * 31
        b += f'<rect class="grow" x="{x}" y="{204-hh:.1f}" width="20" height="{hh:.1f}" rx="3" fill="{T["accent"] if v else T["border"]}" style="animation-delay:{i*.05}s"/>'
        b += text(x + 10, 222, mk[5:], 11, "muted", anchor="middle", T=T, mono=True)
    return "contrib-trend", frame(CW, 236, T, "Contribution trend", f"Weekly and monthly contributions; peak week {mx}.", b)


def timeline(T, cfg, D):
    if not has_contrib(D):
        return None
    days = D["rolling"]["days"]; lv = M.levels(days); keys = sorted(days)
    b = label(12, 22, "Contribution timeline · rolling 365 days", T)
    x0, y0, cs, g = 40, 62, 11, 3
    first = date.fromisoformat(keys[0]); off = (first.weekday() + 1) % 7; last_m = None
    for i, k in enumerate(keys):
        d = date.fromisoformat(k); col, row = divmod(i + off, 7)
        x, y = x0 + col * (cs + g), y0 + row * (cs + g)
        if d.day <= 7 and row == 0 and last_m != d.month:
            b += text(x, 52, d.strftime("%b"), 11, "muted", T=T); last_m = d.month
        n, l = days[k], lv[k]
        stroke = '' if l else ' stroke="' + T['border'] + '"'
        b += (f'<rect class="cell" x="{x}" y="{y}" width="{cs}" height="{cs}" rx="2.5" fill="{T["lv"][l]}"{stroke} '
              f'style="animation-delay:{col*.018:.2f}s"><title>{esc(k)}: {n}</title></rect>')
    for r_, nm in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        b += text(10, y0 + r_ * (cs + g) + 10, nm, 11, "muted", T=T)
    ly = 166
    b += text(12, ly + 10, "Less", 11, "muted", T=T)
    for i in range(5):
        b += f'<rect x="{52+i*18}" y="{ly}" width="13" height="13" rx="3" fill="{T["lv"][i]}" stroke="{T["border"]}"/>'
        b += text(58.5 + i * 18, ly + 27, str(i), 11, "muted", anchor="middle", T=T, mono=True)
    b += text(148, ly + 10, "More", 11, "muted", T=T)
    return "timeline", frame(W, 206, T, "Contribution timeline", f'Daily public contributions, last 365 days; total {D["rolling"]["total"]}.', b)


# ---------------- security & AI ----------------
def _flow_card(name, title, steps, T, loop=False, numbered=True, desc=""):
    H = 276; b = ""
    for i, n in enumerate(steps):
        y = 24 + i * 44
        b += f'<g class="rise" style="animation-delay:{i*.1}s">' + panel(16, y, 318, 34, T, 8)
        b += text(30, y + 22, f"0{i+1}", 11, "accent", 500, T=T, mono=True) + text(62, y + 23, n, 15, "text", 500, T=T) + "</g>"
        if i < len(steps) - 1:
            d = f"M175 {y+34}V{y+44}"
            b += f'<path d="{d}" stroke="{T["accent"]}" stroke-width="1.6"/>'
            if loop:
                b += f'<path pathLength="1" class="flow" d="{d}" stroke="{T["text"]}" stroke-width="1.6" opacity=".6"/>'
    if loop:
        y4, y2 = 24 + 3 * 44 + 17, 24 + 1 * 44 + 17
        b += f'<path d="M334 {y4}H372V{y2}H336" fill="none" stroke="{T["accent2"]}" stroke-width="1.5" stroke-dasharray="3 4"/>'
        b += text(CW - 8, H - 14, "Human review loop", 12, "muted", anchor="end", T=T)
    else:
        b += f'<rect x="350" y="24" width="34" height="210" rx="10" fill="none" stroke="url(#ac)" stroke-dasharray="4 5"/>'
        for i in range(len(steps)):
            b += f'<path d="M334 {41+i*44}H350" stroke="{T["accent"]}" stroke-width="1.2" opacity=".6"/>'
        b += text(16, H - 14, "Controls span every layer", 12, "muted", T=T)
    return name, frame(CW, H, T, title, desc, b)


def security_layers(T, cfg, D):
    return _flow_card("security-layers", "Security architecture", cfg["security_layers"], T,
                      desc="Layered model: " + " to ".join(cfg["security_layers"]))


def ai_pipeline(T, cfg, D):
    return _flow_card("ai-pipeline", "AI system pipeline", cfg["ai_stages"], T, loop=True,
                      desc="Pipeline: " + " to ".join(cfg["ai_stages"]) + " with a human review loop")


GRP = [lambda c: c['security_capabilities'], lambda c: c['ai_highlights']]
RENDERERS = [hero] + [pillar_card(i) for i in range(4)]
# stack/security/AI chip cards and project cards are built in build_renderers()


def build_renderers(cfg, projects):
    out = [hero] + [pillar_card(i) for i in range(4)] + tech_cards(cfg)
    out += [project_card(p, i) for i, p in enumerate(projects)]
    out += [repo_stats, languages, activity, contrib_summary, contrib_trend, timeline, security_layers, ai_pipeline,
            chips_card("security-capabilities", "Security capabilities", lambda c: c["security_capabilities"], group=GRP),
            chips_card("ai-capabilities", "AI capabilities", lambda c: c["ai_highlights"], group=GRP)]
    return out
