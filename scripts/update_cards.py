#!/usr/bin/env python3
"""Auto-rotating stats card generator (light + dark variants).

Strategy A: try a list of github-readme-stats mirror endpoints.
Strategy B: if all mirrors fail, generate SVG locally from the GitHub API.

README uses <picture> with prefers-color-scheme so the card follows the
viewer's GitHub theme. Images live in the repo, so they always load.
"""
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

USER = os.environ.get("GH_USER", "mxwlcm")
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)

# Strategy A mirrors — first reachable one wins. Add more URLs here.
MIRRORS = [
    "https://github-readme-stats.vercel.app/api",
    "https://github-readme-stats-sigma-five.vercel.app/api",
    "https://github-readme-stats-git-master-rsgk.vercel.app/api",
    "https://github-readme-stats.anuraghazra.dev/api",
    "https://github-readme-stats.zeabur.app/api",
    "https://github-readme-stats.cncfstack.com/api",
    "https://github-readme-stats.deno.dev/api",
]

# label -> (filename, theme param)
CARDS = {
    "stats-light": ("github-stats-light.svg", "default"),
    "stats-dark": ("github-stats-dark.svg", "github_dark"),
    "langs-light": ("top-langs-light.svg", "default"),
    "langs-dark": ("top-langs-dark.svg", "github_dark"),
}


def fetch(url, timeout=8):
    req = urllib.request.Request(url, headers={"User-Agent": "stats-card-rotator"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
    text = data.decode("utf-8", "ignore").lstrip()
    if "<svg" not in text[:200] or "404" in text[:60]:
        raise ValueError("not an SVG card")
    return data


def build(base, key, theme):
    if key.startswith("langs"):
        return f"{base}/top-langs/?username={USER}&layout=compact&theme={theme}"
    return f"{base}?username={USER}&show_icons=true&theme={theme}"


def try_strategy_a():
    for base in MIRRORS:
        try:
            blobs = {name: fetch(build(base, key, theme)) for key, (name, theme) in CARDS.items()}
        except Exception as exc:
            print(f"[A] {base} -> FAIL ({exc})", file=sys.stderr)
            continue
        for name, data in blobs.items():
            (ASSETS / name).write_bytes(data)
        (ASSETS / "source.txt").write_text(f"A:{base}\n", encoding="utf-8")
        print(f"[A] using mirror: {base}")
        return True
    return False


def try_strategy_b():
    print("[B] all mirrors failed -> generating locally from GitHub API", file=sys.stderr)
    subprocess.run([sys.executable, str(ROOT / "scripts" / "generate_stats.py")], check=True)
    (ASSETS / "source.txt").write_text("B:local-generator\n", encoding="utf-8")
    print("[B] local cards generated")


def main():
    if not try_strategy_a():
        try_strategy_b()


if __name__ == "__main__":
    main()
