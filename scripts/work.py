"""Render assets/work.svg: four hand-written project cards with live numbers.

Blurbs are written by hand in PROJECTS below; stars, language and "last touched"
are fetched from the GitHub API on every run. Add or reorder entries, then let
.github/workflows/stats.yml redraw the file.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import textwrap
import urllib.request

USER = os.environ.get("GH_USER", "UnknowG999")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "work.svg")

PROJECTS = [
    {
        "repo": "gold-10y",
        "title": "Gold, ten years back",
        "kind": "TypeScript · finance · data",
        "blurb": "Enter an amount and a horizon, then see what the same money became in gold, "
        "gold miners and ten other assets — lump sum or DCA, in USD or THB, "
        "with a month-by-month bar race.",
    },
    {
        "repo": "UnknowG999.github.io",
        "title": "The portfolio",
        "kind": "HTML · CSS · design",
        "blurb": "A card-deck portfolio: a filterable table of every project, a one-page "
        "résumé exported to PDF, and static demos of five projects.",
    },
    {
        "repo": "project-soft-frontend",
        "title": "Food ordering, end to end",
        "kind": "Angular · C# / .NET",
        "blurb": "A canteen order flow in Angular on top of an ASP.NET Core API, "
        "with the data model built to match what the screens need.",
    },
    {
        "repo": "PokerG",
        "title": "Hold'em, two to six",
        "kind": "TypeScript · Bun",
        "blurb": "A Texas Hold'em table you open in the browser: lobby, seats, chips, "
        "and a bot you can drop in to fill the last chair.",
    },
]

W, CARD_W, CARD_H, GAP = 1200, 576, 212, 24
MONO = "ui-monospace, 'Cascadia Mono', 'SF Mono', Consolas, monospace"
SANS = "Inter, -apple-system, 'Segoe UI', Roboto, sans-serif"
LANG_COLOR = {
    "TypeScript": "#3178C6",
    "JavaScript": "#F1E05A",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "C#": "#178600",
    "C++": "#F34B7D",
    "Python": "#3572A5",
    "Dockerfile": "#384D54",
}


def api(path: str):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-work"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    request = urllib.request.Request("https://api.github.com" + path, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def ago(iso: str) -> str:
    when = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    days = (dt.datetime.now(dt.timezone.utc) - when).days
    if days == 0:
        return "today"
    if days == 1:
        return "yesterday"
    if days < 30:
        return f"{days}d ago"
    return when.strftime("%b %Y")


def card(project: dict, x: float, y: float) -> str:
    repo = api(f"/repos/{USER}/{project['repo']}")
    language = repo.get("language") or "—"
    dot = LANG_COLOR.get(language, "#46D9F5")
    stars = repo["stargazers_count"]
    updated = ago(repo["pushed_at"])

    lines = textwrap.wrap(project["blurb"], 62)[:3]
    body = "\n".join(
        f'    <text x="{x + 28:.0f}" y="{y + 128 + index * 20:.0f}" font-family="{SANS}" font-size="13.5"'
        f' fill="#93A7C4">{html.escape(line)}</text>'
        for index, line in enumerate(lines)
    )

    return f"""  <g>
    <rect x="{x:.0f}" y="{y:.0f}" width="{CARD_W}" height="{CARD_H}" rx="14" fill="url(#card)" stroke="#1B3358" stroke-width="1.2"/>
    <rect x="{x + 28:.0f}" y="{y + 22:.0f}" width="34" height="2" rx="1" fill="#2E6BFF"/>
    <text x="{x + 28:.0f}" y="{y + 48:.0f}" font-family="{MONO}" font-size="11.5" fill="#4C6B94">{html.escape(USER.lower())}/{html.escape(repo['name'])}</text>
    <text x="{x + 28:.0f}" y="{y + 82:.0f}" font-family="{SANS}" font-size="22" font-weight="700" fill="#E6EDF7">{html.escape(project['title'])}</text>
    <text x="{x + 28:.0f}" y="{y + 104:.0f}" font-family="{MONO}" font-size="11.5" fill="#6E8CB4">{html.escape(project['kind'])}</text>
{body}
    <circle cx="{x + 33:.0f}" cy="{y + 182:.0f}" r="4" fill="{dot}"/>
    <text x="{x + 44:.0f}" y="{y + 186:.0f}" font-family="{MONO}" font-size="11.5" fill="#6E8CB4">{html.escape(language)}{f' · {stars} stars' if stars else ''}</text>
    <text x="{x + CARD_W - 28:.0f}" y="{y + 186:.0f}" text-anchor="end" font-family="{MONO}" font-size="11.5" fill="#46648A">updated {updated}</text>
  </g>"""


def main() -> None:
    height = CARD_H * 2 + GAP
    cards = []
    for index, project in enumerate(PROJECTS[:4]):
        column, row = index % 2, index // 2
        cards.append(card(project, column * (CARD_W + GAP), row * (CARD_H + GAP)))

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img" aria-label="Selected work: {'; '.join(project['title'] + ', ' + project['kind'] for project in PROJECTS)}">
  <defs>
    <linearGradient id="card" x1="0" y1="0" x2="0.45" y2="1">
      <stop offset="0" stop-color="#0C1730"/>
      <stop offset="1" stop-color="#080F1E"/>
    </linearGradient>
  </defs>
{chr(10).join(cards)}
</svg>"""

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(svg + "\n")
    print(f"wrote {OUT}: {len(cards)} cards")


if __name__ == "__main__":
    main()
