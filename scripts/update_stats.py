"""Generate an SVG from real, public GitHub REST API values (standard library only)."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote
from xml.sax.saxutils import escape
import json
import os

def starfield(w, h):
    import random
    rng = random.Random(51)
    return "".join(f'<circle cx="{rng.randrange(8,w-8)}" cy="{rng.randrange(8,h-8)}" r="{rng.choice([.5,.8,1])}" fill="#e2c1ff" opacity="{rng.uniform(.12,.42):.2f}"/>' for _ in range(60))

def get(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-readme-updater"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = "Bearer " + token
    with urlopen(Request("https://api.github.com" + path, headers=headers), timeout=30) as response:
        return json.load(response)

def render(user, repos, updated):
    metrics = [
        ("Public repositories", user["public_repos"]),
        ("Stars on public repos", sum(r["stargazers_count"] for r in repos if not r["private"])),
        ("Followers", user["followers"]),
        ("Following", user["following"]),
    ]
    blocks = []
    for i, (label, value) in enumerate(metrics):
        x = 20 + i * 217
        blocks.append(f'<rect x="{x}" y="56" width="209" height="94" rx="10" fill="#21143a" stroke="#7650af"/>'
                      f'<text x="{x+14}" y="82" font-size="13" fill="#d8c7ee">{escape(label)}</text>'
                      f'<text x="{x+14}" y="124" font-size="34" font-weight="700" fill="#e4c1ff">{int(value):,}</text>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="900" height="195" viewBox="0 0 900 195">'
            '<rect x="1" y="1" width="898" height="193" rx="18" fill="#120c23" stroke="#7852ae"/>'
            + starfield(900, 195) + '<g font-family="Arial, Helvetica, sans-serif"><text x="20" y="34" font-size="22" fill="#fff" font-weight="700">GitHub analytics</text>'
            + "".join(blocks) + f'<text x="20" y="178" font-size="12" fill="#b8a4d3">Public GitHub data • Updated {escape(updated)} UTC</text></g></svg>')


def render_languages(language_bytes, updated=None):
    """Render a measured code-language distribution, never synthetic percentages."""
    from math import pi
    rows = sorted(((name, n) for name, n in language_bytes.items() if n > 0),
                  key=lambda item: (-item[1], item[0]))
    total = sum(n for _, n in rows)
    shown = rows[:5]
    if len(rows) > 5:
        shown.append(("Other languages", sum(n for _, n in rows[5:])))
    colors = ["#AC70FF", "#5EBBFF", "#E69BF9", "#7DE3D2", "#FFBA83", "#9788CD"]
    circumference = 2 * pi * 91
    arcs = []
    labels = []
    offset = 0.0
    for i, (name, count) in enumerate(shown):
        part = count / total
        length = circumference * part
        arcs.append(f'<circle cx="166" cy="178" r="91" fill="none" stroke="{colors[i]}" stroke-width="31" '
                    f'stroke-dasharray="{length:.6f} {max(0,circumference-length):.6f}" stroke-dashoffset="{-offset:.6f}" '
                    'transform="rotate(-90 166 178)"/>')
        y = 92 + i * 29
        labels.append(f'<circle cx="352" cy="{y-4}" r="6" fill="{colors[i]}"/>'
                      f'<text x="368" y="{y}" font-size="18" fill="#e9defa">{escape(name[:40])}</text>'
                      f'<text x="846" y="{y}" text-anchor="end" font-size="18" font-weight="700" fill="#f4e6ff">{part:.1%}</text>')
        offset += length
    if not rows:
        if updated is None:
            heading, detail = "Chart awaiting its first update", "Run the Update profile analytics workflow."
        else:
            heading, detail = "No public project code yet", "Upload a project repository to start filling the ring."
        labels = [f'<text x="352" y="137" font-size="24" font-weight="700" fill="#ffffff">{heading}</text>',
                  f'<text x="352" y="174" font-size="17" fill="#d4c3e9">{detail}</text>']
    center = str(len(rows)) if updated is not None else "—"
    stamp = "Awaiting first GitHub Actions run" if not updated else f"Updated {escape(updated)} UTC"
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="340" viewBox="0 0 900 340">'
        '<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#10081d"/><stop offset="1" stop-color="#1e0b37"/></linearGradient></defs>'
        '<rect x="1" y="1" width="898" height="338" rx="16" fill="url(#bg)" stroke="#7852ae"/>'
        + starfield(900, 340) + '<g font-family="Arial, Helvetica, sans-serif">'
        '<text x="26" y="38" font-size="23" font-weight="700" fill="#fff">Code language distribution</text>'
        '<circle cx="166" cy="178" r="91" fill="none" stroke="#30204c" stroke-width="31"/>'
        + "".join(arcs)
        + f'<text x="166" y="177" text-anchor="middle" font-size="39" font-weight="700" fill="#f4e6ff">{center}</text>'
        '<text x="166" y="202" text-anchor="middle" font-size="13" fill="#c9addf">LANGUAGES</text>'
        '<path d="M309 72V278" stroke="#593680"/>'
        + "".join(labels)
        + f'<text x="27" y="308" font-size="12" fill="#c8b2df">Public non-fork project repositories · Share of code bytes · Excludes profile README repository</text>'
        + f'<text x="27" y="326" font-size="12" fill="#c8b2df">{stamp}</text></g></svg>'
    )


def main():
    username = os.environ.get("PROFILE_USER", "chaudharyabhay516-png")
    slug = quote(username, safe="")
    user = get(f"/users/{slug}")
    repos = []
    page = 1
    while True:
        batch = get(f"/users/{slug}/repos?type=owner&per_page=100&page={page}")
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    language_bytes = {}
    for repo in repos:
        if repo["private"] or repo.get("fork") or repo["name"].casefold() == username.casefold():
            continue
        languages = get(f"/repos/{slug}/{quote(repo['name'], safe='')}/languages")
        for lang, count in languages.items():
            language_bytes[lang] = language_bytes.get(lang, 0) + count
    Path("assets/stats.svg").write_text(render(user, repos, updated), encoding="utf-8")
    Path("assets/languages.svg").write_text(render_languages(language_bytes, updated), encoding="utf-8")

if __name__ == "__main__":
    main()
