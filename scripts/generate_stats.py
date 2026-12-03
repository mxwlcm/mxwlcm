#!/usr/bin/env python3
"""Generate light + dark GitHub stats SVG cards from the public GitHub API.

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

THEMES = {
    "dark": {
        "bg": "#0d1117", "border": "#30363d", "title": "#58a6ff",
        "text": "#e6edf3", "muted": "#8b949e", "track": "#21262d",
        "rows": ["#e3b341", "#388bfd", "#a371f7", "#2ea043", "#f778ba"],
        "grade": {"A+": "#2ea043", "A": "#2f81f7", "A-": "#388bfd",
                  "B+": "#a371f7", "B": "#d29922", "C+": "#8b949e"},
    },
    "light": {
        "bg": "#ffffff", "border": "#d0d7de", "title": "#0969da",
        "text": "#1f2328", "muted": "#59636e", "track": "#eaeef2",
        "rows": ["#9a6700", "#0969da", "#8250df", "#1a7f37", "#bf3989"],
        "grade": {"A+": "#1a7f37", "A": "#0969da", "A-": "#218bff",
                  "B+": "#8250df", "B": "#9a6700", "C+": "#59636e"},
    },
}
FONT = "-apple-system,Segoe UI,Arial,sans-serif"


def api(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def grade_of(stars, repos, followers):
    score = stars + repos * 2 + followers * 3
    if score >= 500:
        return "A+"
    if score >= 100:
        return "A"
    if score >= 30:
        return "A-"
    if score >= 10:
        return "B+"
    if score >= 3:
        return "B"
    return "C+"


def stats_card(stars, repos, forks, followers, langs, theme):
    t = THEMES[theme]
    g = grade_of(stars, repos, followers)
    top = langs.most_common(1)[0][0] if langs else "—"
    rows = [
        ("Total Stars Earned", stars),
        ("Total Repos", repos),
        ("Total Forks", forks),
        ("Followers", followers),
        ("Top Language", top),
    ]
    w, h = 460, 210
    y0, dy = 58, 30
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        f'<rect width="100%" height="100%" rx="12" fill="{t["bg"]}"/>',
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="none" stroke="{t["border"]}"/>',
        f'<text x="24" y="34" fill="{t["title"]}" font-family="{FONT}" font-size="17" font-weight="600">{esc(USER)}&#39;s GitHub Stats</text>',
        f'<line x1="24" y1="44" x2="{w - 24}" y2="44" stroke="{t["border"]}"/>',
    ]
    for i, (label, value) in enumerate(rows):
        y = y0 + i * dy
        p.append(
            f'<circle cx="32" cy="{y - 5}" r="3.5" fill="{t["rows"][i]}"/>'
            f'<text x="46" y="{y}" fill="{t["muted"]}" font-family="{FONT}" font-size="12.5">{label}</text>'
            f'<text x="330" y="{y}" fill="{t["text"]}" font-family="{FONT}" font-size="12.5" font-weight="600">{esc(value)}</text>'
        )
    cx, cy, r = 392, 118, 34
    gc = t["grade"][g]
    circ = 2 * 3.14159 * r
    p.append(
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{t["track"]}" stroke-width="6"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{gc}" stroke-width="6" '
        f'stroke-dasharray="{circ * 0.82:.1f} {circ:.1f}" transform="rotate(-90 {cx} {cy})" stroke-linecap="round"/>'
        f'<text x="{cx}" y="{cy + 7}" text-anchor="middle" fill="{gc}" font-family="{FONT}" font-size="26" font-weight="700">{g}</text>'
    )
    p.append("</svg>")
    return "\n".join(p)


def langs_card(langs, theme):
    t = THEMES[theme]
    total = sum(langs.values()) or 1
    items = langs.most_common(5)
    w, h, top = 300, 210, 58
    row_h = (h - top - 18) / max(len(items), 1)
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        f'<rect width="100%" height="100%" rx="12" fill="{t["bg"]}"/>',
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="none" stroke="{t["border"]}"/>',
        f'<text x="20" y="34" fill="{t["title"]}" font-family="{FONT}" font-size="16" font-weight="600">Top Languages</text>',
        f'<line x1="20" y1="44" x2="{w - 20}" y2="44" stroke="{t["border"]}"/>',
    ]
    for i, (lang, count) in enumerate(items):
        y = top + i * row_h
        pct = count / total * 100
        p.append(
            f'<text x="20" y="{y + 10:.0f}" fill="{t["text"]}" font-family="{FONT}" font-size="12">{esc(lang)}</text>'
            f'<text x="{w - 20}" y="{y + 10:.0f}" text-anchor="end" fill="{t["muted"]}" font-family="{FONT}" font-size="11">{pct:.0f}%</text>'
            f'<rect x="20" y="{y + 16:.0f}" width="{w - 40}" height="5" rx="2.5" fill="{t["track"]}"/>'
            f'<rect x="20" y="{y + 16:.0f}" width="{(w - 40) * pct / 100:.1f}" height="5" rx="2.5" fill="{t["rows"][i % len(t["rows"])]}"/>'
        )
    p.append("</svg>")
    return "\n".join(p)


def main():
    user = api(f"https://api.github.com/users/{USER}")
    repos = api(f"https://api.github.com/users/{USER}/repos?per_page=100")
    stars = sum(r["stargazers_count"] for r in repos)
    forks = sum(r["forks_count"] for r in repos)
    followers = user.get("followers", 0)
    langs = Counter(r["language"] for r in repos if r.get("language"))

    for theme in ("light", "dark"):
        (ASSETS / f"github-stats-{theme}.svg").write_text(
            stats_card(stars, len(repos), forks, followers, langs, theme), encoding="utf-8")
        (ASSETS / f"top-langs-{theme}.svg").write_text(
            langs_card(langs, theme), encoding="utf-8")
    print(f"OK stars={stars} repos={len(repos)} forks={forks} followers={followers} langs={dict(langs)}")


if __name__ == "__main__":
    main()
