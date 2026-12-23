"""Shared SVG primitives: themes, escaping, frames, text wrapping, validation."""
from __future__ import annotations
import re
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape as _esc

FONT = "Ubuntu, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
MONO = "'Ubuntu Mono', ui-monospace, SFMono-Regular, Menlo, monospace"
CHAR_W = 0.56  # average glyph width / font-size for the font stack

THEMES = {
    "dark": dict(bg="#0B0D12", surface="#11141B", surface2="#161A23", border="#262C39", text="#E8EAF0",
                 muted="#98A1B3", accent="#8AA4FF", accent2="#4FD8B5", grid="#1B2030",
                 lv=["#161A23", "#2A3A78", "#4562C9", "#6F8CF5", "#A9BDFF"]),
    "light": dict(bg="#FFFFFF", surface="#F6F7FA", surface2="#EDEFF5", border="#D5DAE5", text="#12151C",
                  muted="#505A6E", accent="#3452D1", accent2="#0B8A72", grid="#E6E9F1",
                  lv=["#EDEFF5", "#C3CEF7", "#8DA1EE", "#556FDD", "#2A3FA8"]),
}

CSS = """
.f{font-family:%s}.m{font-family:%s}
@keyframes rise{from{opacity:0;transform:translateY(8px)}}
@keyframes fade{from{opacity:0}}
@keyframes draw{from{stroke-dashoffset:1}}
@keyframes flow{to{stroke-dashoffset:-1}}
@keyframes cell{from{opacity:0}}
@keyframes sweep{from{transform:translateX(-120px);opacity:0}25%%{opacity:.07}to{transform:translateX(880px);opacity:0}}
@keyframes grow{from{transform:scaleY(0)}}
.rise{animation:rise .8s cubic-bezier(.2,.7,.2,1) backwards}
.fade{animation:fade 1s ease backwards}
.draw{stroke-dasharray:1;animation:draw 1.8s ease-out backwards}
.flow{stroke-dasharray:.04 .06;animation:flow 6s linear 3}
.cell{animation:cell .5s ease backwards}
.sweep{animation:sweep 3.6s ease-in-out .6s 1 both}
.grow{transform-box:fill-box;transform-origin:bottom;animation:grow .9s cubic-bezier(.2,.7,.2,1) backwards}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
""" % (FONT, MONO)


def esc(s) -> str:
    """Escape untrusted text for use in SVG text/attributes."""
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(s))
    return _esc(s, {'"': "&quot;", "'": "&apos;"})


def tw(text: str, size: float) -> float:
    return len(text) * size * CHAR_W


def wrap(text: str, size: float, max_w: float) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if tw(t, size) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def text(x, y, s, size=14, fill="text", weight=400, anchor="start", cls="", extra="", T=None, mono=False):
    col = T[fill] if T and fill in T else fill
    size = size + (1.2 if size < 16 else 0)  # legibility bump for scaled-down (mobile) rendering
    c = ("m" if mono else "f") + (" " + cls if cls else "")
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{col}" '
            f'text-anchor="{anchor}" class="{c}" {extra}>{esc(s)}</text>')


def fmt(n) -> str:
    return f"{int(n):,}"


def frame(w, h, T, title, desc, body, radius=14):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-labelledby="t d"><title id="t">{esc(title)}</title><desc id="d">{esc(desc)}</desc>'
        f'<defs><pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse">'
        f'<path d="M24 0H0V24" fill="none" stroke="{T["grid"]}" stroke-width="1"/></pattern>'
        f'<linearGradient id="ac" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{T["accent"]}"/>'
        f'<stop offset="1" stop-color="{T["accent2"]}"/></linearGradient>'
        f'<radialGradient id="gl" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{T["accent"]}" stop-opacity=".22"/>'
        f'<stop offset="1" stop-color="{T["accent"]}" stop-opacity="0"/></radialGradient></defs>'
        f'<style>{CSS}</style>'
        + (f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="{radius}" fill="{T["bg"]}" stroke="{T["border"]}"/>' if radius else "")
        + f'{body}</svg>')


def panel(x, y, w, h, T, r=10, fill="surface"):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{T[fill]}" stroke="{T["border"]}"/>'


def icon(name, x, y, T, s=1.0, stroke="accent"):
    """Custom 24x24 line icons drawn at (x,y)."""
    p = {
        "build": '<path d="M12 3 3 8l9 5 9-5-9-5Z"/><path d="m3 13 9 5 9-5"/><path d="m3 17.5 9 5 9-5" opacity=".5"/>',
        "secure": '<path d="M12 2.5 4 6v6c0 5 3.4 8.4 8 9.5 4.6-1.1 8-4.5 8-9.5V6l-8-3.5Z"/><path d="m8.5 12 2.5 2.5 4.5-5"/>',
        "automate": '<circle cx="5" cy="12" r="2.2"/><circle cx="19" cy="6" r="2.2"/><circle cx="19" cy="18" r="2.2"/><path d="M7.2 12h4l3-6h2.6M11.2 12l3 6h2.6"/>',
        "scale": '<path d="M4 20V14M10 20V9M16 20V12M22 20V4" transform="translate(-1 0)"/><path d="M3 21h19"/>',
    }[name]
    return (f'<g transform="translate({x} {y}) scale({s})" fill="none" stroke="{T[stroke]}" stroke-width="1.6" '
            f'stroke-linecap="round" stroke-linejoin="round">{p}</g>')


def section_header(T, kicker, title):
    body = (text(4, 22, kicker.upper(), 12, "accent", 500, T=T, extra='letter-spacing="2.4"')
            + text(4, 52, title, 26, "text", 500, T=T)
            + f'<rect x="4" y="66" width="48" height="2" fill="url(#ac)"/>')
    return body


# ---------- validation ----------
FORBIDDEN_TAGS = {"script", "foreignobject", "image", "iframe", "a", "use", "link", "object", "embed", "audio", "video"}


def validate_svg(svg: str) -> list[str]:
    """Return list of problems (empty == OK)."""
    problems = []
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as e:
        return [f"invalid XML: {e}"]
    vb = root.get("viewBox", "").split()
    W = float(vb[2]) if len(vb) == 4 else 0
    if not W:
        problems.append("missing viewBox")
    for el in root.iter():
        tag = el.tag.split("}")[-1].lower()
        if tag in FORBIDDEN_TAGS:
            problems.append(f"forbidden element <{tag}>")
        for k, v in el.attrib.items():
            kk = k.split("}")[-1].lower()
            if kk.startswith("on"):
                problems.append(f"event handler {k}")
            if kk == "href" or re.search(r"url\(\s*['\"]?https?:", v) or v.strip().lower().startswith(("http:", "https:", "javascript:")):
                if k != "xmlns" and not k.startswith("xmlns"):
                    problems.append(f"external reference in {k}")
        if tag == "style" and re.search(r"@import|url\(\s*['\"]?(https?:|//)", el.text or ""):
            problems.append("external stylesheet reference")
        if tag == "text" and W:
            s = "".join(el.itertext())
            size = float(el.get("font-size", 14))
            x = float(el.get("x", 0))
            width = tw(s, size)
            anchor = el.get("text-anchor", "start")
            left = x if anchor == "start" else x - width if anchor == "end" else x - width / 2
            right = left + width
            if left < -1 or right > W + 1:
                problems.append(f"text overflows canvas: {s[:40]!r}")
            if size < 12:
                problems.append(f"font too small: {s[:30]!r}")
    return problems
