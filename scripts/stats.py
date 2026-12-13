"""Render assets/stats.svg: a small numbers strip for the profile README.

Reads public GitHub data for GH_USER and writes plain SVG (no dependencies).
Run by .github/workflows/stats.yml every morning, or locally:

    $env:GH_USER="UnknowG999"; python scripts/stats.py
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import urllib.request

USER = os.environ.get("GH_USER", "UnknowG999")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "stats.svg")

W, H = 1200, 150
CELLS = 4
LABEL = "#5E7CA3"
VALUE = "#E6EDF7"
SUB = "#46648A"
MONO = "ui-monospace, 'Cascadia Mono', 'SF Mono', Consolas, monospace"
SANS = "Inter, -apple-system, 'Segoe UI', Roboto, sans-serif"


def api(path: str):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-stats"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    request = urllib.request.Request("https://api.github.com" + path, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def compact(number: int) -> str:
    if number >= 1000:
        return f"{number / 1000:.1f}k".replace(".0k", "k")
    return str(number)


def ago(iso: str) -> str:
    when = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    delta = dt.datetime.now(dt.timezone.utc) - when
    minutes = delta.total_seconds() / 60
    if minutes < 60:
        return "just now" if minutes < 5 else f"{int(minutes)}m ago"
    if minutes < 60 * 24:
        return f"{int(minutes // 60)}h ago"
    if minutes < 60 * 24 * 30:
        return f"{int(minutes // 1440)}d ago"
    return when.strftime("%d %b %Y")


def cell(x: float, label: str, value: str, sub: str, value_size: int = 34) -> str:
    return (
        f'  <g>\n'
        f'    <text x="{x:.0f}" y="54" text-anchor="middle" font-family="{MONO}" font-size="12"'
        f' fill="{LABEL}" letter-spacing="0.4">{html.escape(label)}</text>\n'
        f'    <text x="{x:.0f}" y="97" text-anchor="middle" font-family="{SANS}" font-weight="800"'
        f' font-size="{value_size}" letter-spacing="-1" fill="{VALUE}">{html.escape(value)}</text>\n'
        f'    <text x="{x:.0f}" y="121" text-anchor="middle" font-family="{MONO}" font-size="11.5"'
        f' fill="{SUB}">{html.escape(sub)}</text>\n'
        f"  </g>"
    )


def main() -> None:
    user = api(f"/users/{USER}")
    repos = api(f"/users/{USER}/repos?per_page=100&type=owner")
    owned = [repo for repo in repos if not repo["fork"]]
    stars = sum(repo["stargazers_count"] for repo in owned)
    # The action itself commits to this profile repo every morning, so it would
    # otherwise always read "just now".
    work = [repo for repo in repos if repo["name"].lower() != USER.lower()]
    latest = max(work, key=lambda repo: repo["pushed_at"]) if work else None

    numbers = [
        ("public repos", compact(user["public_repos"]), "including forks"),
        ("followers", compact(user["followers"]), f"@{user['login']}"),
        ("stars earned", compact(stars), "on my own repos"),
        ("last push", ago(latest["pushed_at"]) if latest else "—", latest["name"] if latest else ""),
    ]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"'
        f' role="img" aria-label="'
        + html.escape(", ".join(f"{label}: {value}" for label, value, _ in numbers))
        + '">',
        "  <defs>",
        '    <linearGradient id="bg" x1="0" y1="0" x2="0.6" y2="1">',
        '      <stop offset="0" stop-color="#0C1730"/>',
        '      <stop offset="1" stop-color="#080F1E"/>',
        "    </linearGradient>",
        '    <linearGradient id="edge" x1="0" y1="0" x2="1" y2="0">',
        '      <stop offset="0" stop-color="#2E6BFF" stop-opacity="0"/>',
        '      <stop offset="0.5" stop-color="#46D9F5" stop-opacity="0.55"/>',
        '      <stop offset="1" stop-color="#2E6BFF" stop-opacity="0"/>',
        "    </linearGradient>",
        "  </defs>",
        f'  <rect x="0.6" y="0.6" width="{W - 1.2}" height="{H - 1.2}" rx="14" fill="url(#bg)"'
        ' stroke="#1B3358" stroke-width="1.2"/>',
        f'  <rect x="40" y="0.6" width="{W - 80}" height="2" fill="url(#edge)"/>',
    ]

    step = W / CELLS
    for index, (label, value, sub) in enumerate(numbers):
        parts.append(cell(step * (index + 0.5), label, value, sub, 34 if index < 3 else 26))
        if index:
            parts.append(
                f'  <path d="M{step * index:.0f} 40 V110" stroke="#14243D" stroke-width="1"/>'
            )

    parts.append("</svg>")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(parts) + "\n")
    print(f"wrote {OUT}: " + ", ".join(f"{label}={value}" for label, value, _ in numbers))


if __name__ == "__main__":
    main()
