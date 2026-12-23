"""Build README.md from config + data. Cards hidden by the renderers are omitted automatically."""
from __future__ import annotations


def pic(name, alt, width=392, link=None):
    img = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/generated/dark/{name}.svg">'
           f'<img src="assets/generated/light/{name}.svg" alt="{alt}" width="{width}"></picture>')
    return f'<a href="{link}">{img}</a>' if link else img


def flow(items):
    return '<p align="center">\n' + "\n".join(items) + "\n</p>\n"


def build(cfg, projects, D, names):
    has = lambda n: n in names
    o = [f'<p align="center">{pic("hero", "Ajinkya Mehetre — Software Developer | Cybersecurity. Building intelligent software. Engineering secure systems.", "100%")}</p>\n',
         f'<p align="center"><b>{cfg["name"]}</b> · {cfg["education"]} · {cfg["location"]}<br>'
         f'<a href="{cfg["portfolio"]}">Portfolio</a> · <a href="{cfg["linkedin"]}">LinkedIn</a> · <a href="https://github.com/{cfg["username"]}">GitHub</a></p>\n']
    o.append("### Engineering\n")
    o.append(flow(pic(f"pillar-{i+1}", f'{p["n"]} {p["title"]}: {p["text"]}') for i, p in enumerate(cfg["pillars"])))
    o.append("### Stack\n")
    o.append(flow(pic(f"stack-{i+1}", f"{k}: {', '.join(v)}") for i, (k, v) in enumerate(cfg["technologies"].items())))
    o.append("<sub>Technologies are self-declared; public repositories here evidence HTML, CSS, JavaScript, TypeScript, Java and SQL.</sub>\n")
    o.append("### Work\n")
    o.append(flow(pic(f"project-{i+1}", f'{p["name"]} — {p["description"]} ({p["url"].split("//")[1]})', link=p["url"]) for i, p in enumerate(projects)))
    o.append("### GitHub\n")
    cards = [("repo-stats", "Public repositories, stars, forks, followers"), ("languages", "Language distribution by repository bytes"),
             ("activity", "Recent public activity"), ("contrib-summary", "Contribution summary for the last 365 days"),
             ("contrib-trend", "Weekly and monthly contribution trend")]
    o.append(flow(pic(n, a) for n, a in cards if has(n)))
    if has("timeline"):
        o.append(f'<p align="center">{pic("timeline", "Contribution timeline, last 365 days", "100%")}</p>\n')
    o.append("<sub>Public data from the GitHub API, regenerated daily (not live). Contribution cards appear once public activity is attributed to this account.</sub>\n")
    o.append("### Security & intelligent systems\n")
    o.append(flow(pic(n, a) for n, a in [("security-layers", "Security layers: " + " → ".join(cfg["security_layers"])),
                                         ("ai-pipeline", "AI pipeline: " + " → ".join(cfg["ai_stages"])),
                                         ("security-capabilities", "Security: " + ", ".join(cfg["security_capabilities"])),
                                         ("ai-capabilities", "AI: " + ", ".join(cfg["ai_highlights"]))]))
    o.append(f'---\n\n<p align="center">Open to meaningful collaborations in software engineering, cybersecurity and intelligent systems.<br>'
             f'<a href="{cfg["portfolio"]}">ajinkyaspace.online</a> · <a href="{cfg["linkedin"]}">LinkedIn</a></p>\n')
    return "\n".join(o)
