"""Draws the README images. Standard library only; needs GITHUB_TOKEN."""

import json
import math
import os
import urllib.request
from datetime import date
from pathlib import Path

USER = "TheNetherWatcher"
OUT = Path(__file__).resolve().parent.parent / "profile"

# Course projects and work repos are not open-source contributions.
NOT_OSS = (
    f"-user:{USER} -org:qureai "
    "-repo:arnavjain2710/Criminal-Database-Project "
    "-repo:Gourav-Ahlawat/CS1_CyberChef_Clone"
)

BG, LINE, INK, SOFT, MUTED = "#07060b", "#2a2735", "#f5f3fa", "#bdb8c9", "#8d889b"
LIME, CYAN, VIOLET = "#e9ff3d", "#38eaff", "#8257ff"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

QUERY = """
query($user: String!, $prs: String!, $after: String) {
  user(login: $user) {
    contributionsCollection { contributionCalendar {
      totalContributions
      weeks { contributionDays { date contributionCount weekday } }
    } }
  }
  search(query: $prs, type: ISSUE, first: 100, after: $after) {
    issueCount
    pageInfo { hasNextPage endCursor }
    nodes { ... on PullRequest { repository { nameWithOwner } } }
  }
}
"""


def fetch():
    prs = f"author:{USER} is:pr is:merged is:public {NOT_OSS}"
    after, repos = None, set()
    while True:
        variables = {"user": USER, "prs": prs, "after": after}
        request = urllib.request.Request(
            "https://api.github.com/graphql",
            json.dumps({"query": QUERY, "variables": variables}).encode(),
            {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            body = json.load(response)
        # Fail the job rather than publish an error as an image.
        if body.get("errors"):
            raise SystemExit(f"GitHub API error: {body['errors']}")
        search = body["data"]["search"]
        repos |= {node["repository"]["nameWithOwner"] for node in search["nodes"]}
        if not search["pageInfo"]["hasNextPage"]:
            break
        after = search["pageInfo"]["endCursor"]
    calendar = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return search["issueCount"], len(repos), calendar


def mix(a, b, t):
    pair = [(int(a[i : i + 2], 16), int(b[i : i + 2], 16)) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in pair)


def ramp(t):
    # Via cyan, because violet and lime mix to grey.
    return mix(VIOLET, CYAN, t * 2) if t < 0.5 else mix(CYAN, LIME, t * 2 - 1)


def svg(name, width, height, label, body, style=""):
    (OUT / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="{label}">'
        f"<style>{style}</style>"
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="14" '
        f'fill="{BG}" stroke="{LINE}"/>{body}</svg>\n'
    )


def text(x, y, size, fill, content, font=SANS, weight=400, extra=""):
    return (
        f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" {extra}>{content}</text>'
    )


def hero():
    # Nested squares, each turned a little further than the one around it.
    count, squares = 22, ""
    for i in range(count):
        half = 122 * 0.885**i
        squares += (
            f'<rect x="{-half:.1f}" y="{-half:.1f}" width="{2 * half:.1f}" '
            f'height="{2 * half:.1f}" transform="rotate({i * 7})" '
            f'stroke="{ramp(i / (count - 1))}"/>'
        )
    body = (
        text(56, 142, 68, INK, "Bharat Kaurav", weight=700, extra='letter-spacing="-2"')
        + text(58, 196, 25, SOFT, "I build infrastructure for AI agents,")
        + text(58, 230, 25, SOFT, "and make open-source software faster.")
        + text(58, 290, 18, LIME, "LLM Engineer @ Qure.ai", MONO)
        + f'<g transform="translate(810 180)"><g class="turn" fill="none" stroke-width="1.4">{squares}</g></g>'
    )
    svg(
        "hero.svg", 1000, 360,
        "Bharat Kaurav, LLM Engineer at Qure.ai. I build infrastructure for AI agents, and make open-source software faster.",
        body,
        "@keyframes t{to{transform:rotate(360deg)}}.turn{animation:t 180s linear infinite}"
        "@media(prefers-reduced-motion:reduce){.turn{animation:none}}",
    )


def longest_streak(days):
    best = run = 0
    for day in days:
        run = run + 1 if day["contributionCount"] else 0
        best = max(best, run)
    return best


def stats(merged, projects, calendar):
    days = [day for week in calendar["weeks"] for day in week["contributionDays"]]
    cells = [
        (f"{merged:,}", "merged open-source PRs"),
        (f"{projects:,}", "projects contributed to"),
        (f"{calendar['totalContributions']:,}", "contributions, past year"),
        (f"{longest_streak(days):,}", "days, longest streak"),
    ]
    body = ""
    for i, (value, label) in enumerate(cells):
        x = 250 * i + 28
        if i:
            body += f'<path d="M{250 * i} 34v72" stroke="{LINE}"/>'
        body += text(x, 74, 52, LIME if i == 0 else INK, value, weight=700, extra='letter-spacing="-1"')
        body += text(x, 108, 18, MUTED, label)
    svg("stats.svg", 1000, 140, ", ".join(f"{v} {l}" for v, l in cells), body)


def skyline(calendar):
    weeks = calendar["weeks"]
    peak = max(d["contributionCount"] for w in weeks for d in w["contributionDays"]) or 1
    dx, dy, tall = 15, 5.6, 130
    left, top = 50 + 7 * dx, 96
    body = ""
    for w, week in enumerate(weeks):
        for day in week["contributionDays"]:
            d, n = day["weekday"], day["contributionCount"]
            x, y = left + (w - d) * dx, top + (w + d) * dy
            # Square root keeps quiet days visible next to the busiest one.
            h = 2 + tall * math.sqrt(n / peak) if n else 2
            color = ramp(w / (len(weeks) - 1)) if n else "#1b1826"
            a, b = dx - 1.2, dy - 0.45
            t = y - h
            body += (
                f'<path fill="{color}" d="M{x:.1f} {t - b:.1f}l{a:.1f} {b:.2f}l{-a:.1f} {b:.2f}l{-a:.1f} {-b:.2f}z"/>'
                f'<path fill="{mix(color, BG, 0.35)}" d="M{x - a:.1f} {t:.1f}l{a:.1f} {b:.2f}v{h:.1f}l{-a:.1f} {-b:.2f}z"/>'
                f'<path fill="{mix(color, BG, 0.6)}" d="M{x + a:.1f} {t:.1f}l{-a:.1f} {b:.2f}v{h:.1f}l{a:.1f} {-b:.2f}z"/>'
            )
    first = date.fromisoformat(weeks[0]["contributionDays"][0]["date"])
    last = date.fromisoformat(weeks[-1]["contributionDays"][-1]["date"])
    body += text(36, 400, 20, INK, "A year of contributions", weight=600)
    body += text(36, 426, 15, MUTED, f"{first:%b %Y} to {last:%b %Y}, one tower per day", MONO)
    svg(
        "skyline.svg", 1000, 460,
        f"{calendar['totalContributions']:,} contributions in the past year, drawn as a 3D skyline",
        body,
    )


if __name__ == "__main__":
    merged, projects, calendar = fetch()
    OUT.mkdir(exist_ok=True)
    hero()
    stats(merged, projects, calendar)
    skyline(calendar)
    print(f"{merged} merged PRs in {projects} projects, {calendar['totalContributions']} contributions")
