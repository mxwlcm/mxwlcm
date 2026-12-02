#!/usr/bin/env python3
"""Generate GitHub stats SVG cards from the public GitHub API.

No third-party image service required. Runs locally or in GitHub Actions.
"""
import json
import os
import urllib.request
from collections import Counter
from pathlib import Path

USER = os.environ.get("GH_USER", "mxwlcm")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)

HEADERS = {"Accept": "application/vnd.github+json", "User-Agent": "stats-card"}
if TOKEN:
    HEADERS["Authorization"] = f"Bearer {TOKEN}"


def api(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def grade(stars, repos, followers):
    score = stars + repos * 2 + followers * 3
    if score >= 500:
        return "A+", "#2ea043"
    if score >= 100:
        return "A", "#2f81f7"
    if score >= 30:
        return "A-", "#388bfd"
    if score >= 10:
        return "B+", "#a371f7"
    if score >= 3:
        return "B", "#d29922"
    return "C+", "#8b949e"


def stats_card(stars, repos, forks, followers, langs):
    g, gc = grade(stars, repos, followers)
    top = langs.most_common(1)[0][0] if langs else "—"
    rows = [
        ("Total Stars Earned", stars, "#e3b341"),
        ("Total Repos", repos, "#388bfd"),
        ("Total Forks", forks, "#a371f7"),
        ("Followers", followers, "#2ea043"),
        ("Top Language", top, "#f778ba"),
    ]
    y0, dy = 58, 30
    h = 210
    w = 460
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" rx="12" fill="#0d1117"/>',
        '<rect x="0.5" y="0.5" width="459" height="%d" rx="12" fill="none" stroke="#30363d"/>' % (h - 1),
        f'<text x="24" y="34" fill="#58a6ff" font-family="Segoe UI,Arial,sans-serif" font-size="17" font-weight="600">{esc(USER)}&#39;s GitHub Stats</text>',
        '<line x1="24" y1="44" x2="436" y2="44" stroke="#30363d"/>',
    ]
    for i, (label, value, color) in enumerate(rows):
        y = y0 + i * dy
        parts.append(
            f'<circle cx="32" cy="{y - 5}" r="3.5" fill="{color}"/>'
            f'<text x="46" y="{y}" fill="#8b949e" font-family="Segoe UI,Arial,sans-serif" font-size="12.5">{label}</text>'
            f'<text x="330" y="{y}" fill="#e6edf3" font-family="Segoe UI,Arial,sans-serif" font-size="12.5" font-weight="600">{esc(value)}</text>'
        )
    cx, cy, r = 392, 118, 34
    parts.append(
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#30363d" stroke-width="6"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{gc}" stroke-width="6" '
        f'stroke-dasharray="{2 * 3.14159 * r * 0.82:.1f} {2 * 3.14159 * r:.1f}" '
        f'transform="rotate(-90 {cx} {cy})" stroke-linecap="round"/>'
        f'<text x="{cx}" y="{cy + 7}" text-anchor="middle" fill="{gc}" '
        f'font-family="Segoe UI,Arial,sans-serif" font-size="26" font-weight="700">{g}</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


def langs_card(langs):
    total = sum(langs.values()) or 1
    items = langs.most_common(5)
    w, h = 300, 210
    top = 58
    row_h = (h - top - 18) / max(len(items), 1)
    palette = ["#f778ba", "#58a6ff", "#3fb950", "#d29922", "#a371f7"]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" rx="12" fill="#0d1117"/>',
        '<rect x="0.5" y="0.5" width="%d" height="%d" rx="12" fill="none" stroke="#30363d"/>' % (w - 1, h - 1),
        '<text x="20" y="34" fill="#58a6ff" font-family="Segoe UI,Arial,sans-serif" font-size="16" font-weight="600">Top Languages</text>',
        '<line x1="20" y1="44" x2="280" y2="44" stroke="#30363d"/>',
    ]
    for i, (lang, count) in enumerate(items):
        y = top + i * row_h
        pct = count / total * 100
        parts.append(
            f'<text x="20" y="{y + 10:.0f}" fill="#c9d1d9" font-family="Segoe UI,Arial,sans-serif" font-size="12">{esc(lang)}</text>'
            f'<text x="280" y="{y + 10:.0f}" text-anchor="end" fill="#8b949e" font-family="Segoe UI,Arial,sans-serif" font-size="11">{pct:.0f}%</text>'
            f'<rect x="20" y="{y + 16:.0f}" width="260" height="5" rx="2.5" fill="#21262d"/>'
            f'<rect x="20" y="{y + 16:.0f}" width="{260 * pct / 100:.1f}" height="5" rx="2.5" fill="{palette[i % len(palette)]}"/>'
        )
    parts.append("</svg>")
    return "\n".join(parts)


def main():
    user = api(f"https://api.github.com/users/{USER}")
    repos = api(f"https://api.github.com/users/{USER}/repos?per_page=100")
    stars = sum(r["stargazers_count"] for r in repos)
    forks = sum(r["forks_count"] for r in repos)
    followers = user.get("followers", 0)
    langs = Counter(r["language"] for r in repos if r.get("language"))

    (ASSETS / "github-stats.svg").write_text(stats_card(stars, len(repos), forks, followers, langs), encoding="utf-8")
    (ASSETS / "top-langs.svg").write_text(langs_card(langs), encoding="utf-8")
    print(f"OK stars={stars} repos={len(repos)} forks={forks} followers={followers} langs={dict(langs)}")


if __name__ == "__main__":
    main()
