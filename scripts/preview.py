"""Build preview/index.html (desktop, mobile, light, dark, per-card) and open it. python -m scripts.preview"""
import re, sys, webbrowser
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent


def md(src):
    src = re.sub(r"(?m)^### (.*)$", r"<h3>\1</h3>", src)
    return src.replace("\n---\n", "<hr>")


def main():
    readme = (ROOT / "README.md").read_text()
    body = re.sub(r"\]\(([^)]+)\)", r"](\1)", readme)
    cards = sorted(p.stem for p in (ROOT / "assets/generated/light").glob("*.svg"))
    prof = md(readme).replace('srcset="assets', 'srcset="../assets').replace('src="assets', 'src="../assets')
    html = f"""<!doctype html><meta charset=utf-8><title>Profile preview</title>
<style>body{{font:14px system-ui;margin:0;padding:16px;background:#888}}.row{{display:flex;gap:16px;flex-wrap:wrap;align-items:flex-start}}
.frame{{background:#fff;color:#111;padding:16px;overflow:auto;border:1px solid #444}}.dark{{background:#0d1117;color:#e6edf3}}
.d{{width:900px}}.m{{width:375px}}h3{{margin:8px 0}}img{{max-width:100%}}</style>
<h3>Complete profile — desktop / mobile, light / dark</h3><div class=row>
<div class="frame d">{prof}</div><div class="frame m">{prof}</div>
<div class="frame d dark" style="color-scheme:dark">{prof}</div><div class="frame m dark" style="color-scheme:dark">{prof}</div></div>
<h3>Individual cards</h3>""" + "".join(
        f'<div class=row><div class=frame><b>{c} light</b><br><img src="../assets/generated/light/{c}.svg"></div>'
        f'<div class="frame dark"><b>{c} dark</b><br><img src="../assets/generated/dark/{c}.svg"></div></div>' for c in cards)
    out = ROOT / "preview" / "index.html"; out.parent.mkdir(exist_ok=True); out.write_text(html)
    print(out)
    if "--no-open" not in sys.argv:
        webbrowser.open(out.as_uri())


if __name__ == "__main__":
    main()
