"""Generate an SVG from real, public GitHub REST API values (standard library only)."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote
from xml.sax.saxutils import escape
import json
import os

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
            '<g font-family="Arial, Helvetica, sans-serif"><text x="20" y="34" font-size="22" fill="#fff" font-weight="700">GitHub analytics</text>'
            + "".join(blocks) + f'<text x="20" y="178" font-size="12" fill="#b8a4d3">Public GitHub data • Updated {escape(updated)} UTC</text></g></svg>')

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
    result = render(user, repos, datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    Path("assets/stats.svg").write_text(result, encoding="utf-8")

if __name__ == "__main__":
    main()
