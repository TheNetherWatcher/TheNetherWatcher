"""Draws the README images. Standard library only; needs GITHUB_TOKEN."""

import json
import math
import os
import re
import urllib.request
from collections import deque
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

COUNTER = f"https://komarev.com/ghpvc/?username={USER}&style=flat-square"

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
    # Sunflower seed layout: each dot turns by the golden angle, and a pulse runs outwards.
    count, dots = 320, ""
    for i in range(count):
        radius, angle, t = 7.3 * math.sqrt(i + 0.5), i * math.radians(137.508), i / count
        dots += (
            f'<circle cx="{radius * math.cos(angle):.1f}" cy="{radius * math.sin(angle):.1f}" '
            f'r="{1.2 + 2.6 * t:.1f}" fill="{ramp(1 - t)}" style="animation-delay:{4 * t - 4:.2f}s"/>'
        )
    body = (
        text(56, 142, 68, INK, "Bharat Kaurav", weight=700, extra='letter-spacing="-2"')
        + text(58, 196, 25, SOFT, "I build infrastructure for AI agents,")
        + text(58, 230, 25, SOFT, "and make open-source software faster.")
        + text(58, 290, 18, LIME, "LLM Engineer @ Qure.ai", MONO)
        + f'<g transform="translate(815 180)"><g class="turn">{dots}</g></g>'
    )
    svg(
        "hero.svg", 1000, 360,
        "Bharat Kaurav, LLM Engineer at Qure.ai. I build infrastructure for AI agents, and make open-source software faster.",
        body,
        "@keyframes t{to{transform:rotate(360deg)}}.turn{animation:t 120s linear infinite}"
        "@keyframes p{50%{opacity:.25}}circle{animation:p 4s ease-in-out infinite}"
        "@media(prefers-reduced-motion:reduce){.turn,circle{animation:none}}",
    )


def views():
    # The README's invisible pixel does the counting; this only draws the total.
    try:
        with urllib.request.urlopen(COUNTER, timeout=20) as response:
            page = response.read(20_000).decode()
        total = int(re.findall(r">([\d,]+)</text>", page)[-1].replace(",", ""))
    except (OSError, ValueError, IndexError) as error:
        print(f"Kept the old view count: {error}")
        return
    digits, body = f"{total:,}", ""
    x = 152
    for i, digit in enumerate(digits):
        if digit == ",":
            body += text(x, 41, 24, MUTED, ",", MONO)
            x += 12
            continue
        body += (
            f'<rect x="{x}" y="13" width="26" height="34" rx="6" fill="#1b1826"/>'
            + text(x + 13, 38, 22, ramp(i / max(len(digits) - 1, 1)), digit, MONO, 700, 'text-anchor="middle"')
        )
        x += 31
    svg("views.svg", x + 13, 60, f"{total:,} profile views", text(24, 37, 18, SOFT, "Profile views") + body)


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


def route(food, columns, rows):
    """Plays the game: returns the head's cell at each step, and when each cell is eaten."""
    home = (-1, 3)
    path, eaten, left = [home], {}, set(food)

    def walk(goals):
        # Shortest way to the nearest goal, around the body if there is one.
        for body in (set(path[-longest(len(eaten)):]), set()):
            came, queue = {path[-1]: None}, deque([path[-1]])
            while queue:
                cell = queue.popleft()
                if cell in goals and came[cell]:
                    steps = []
                    while came[cell]:
                        steps.append(cell)
                        cell = came[cell]
                    return steps[::-1]
                x, y = cell
                for step in ((x + 1, y), (x, y + 1), (x, y - 1), (x - 1, y)):
                    inside = -1 <= step[0] <= columns and -1 <= step[1] <= rows
                    if inside and step not in came and step not in body:
                        came[step] = cell
                        queue.append(step)
        raise SystemExit("snake found no way forward")

    while left:
        for cell in walk(left):
            path.append(cell)
            if cell in left:
                left.remove(cell)
                eaten[cell] = len(path) - 1
    if path[-1] != home:
        path += walk({home})
    return path, eaten


def longest(meals):
    return min(4 + meals // 12, 16)


def snake(calendar):
    weeks = calendar["weeks"]
    days = {
        (w, day["weekday"]): day["contributionCount"]
        for w, week in enumerate(weeks)
        for day in week["contributionDays"]
    }
    peak = max(days.values()) or 1
    path, eaten = route([c for c, n in days.items() if n], len(weeks), 7)
    steps, pitch, size = max(len(path) - 1, 1), 17.2, 13.6
    pace = 0.11
    seconds = steps * pace
    left, top = (1000 - pitch * len(weeks) + pitch - size) / 2, 44
    empty = "#1b1826"

    def at(step):
        return f"{100 * step / steps:.2f}%"

    # Only the turns are needed; the browser fills in the straight runs.
    turns = [
        i for i in range(len(path))
        if i in (0, len(path) - 1)
        or (path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1])
        != (path[i + 1][0] - path[i][0], path[i + 1][1] - path[i][1])
    ]
    style = "@keyframes go{" + "".join(
        f"{at(i)}{{transform:translate({path[i][0] * pitch:.1f}px,{path[i][1] * pitch:.1f}px)}}"
        for i in turns
    ) + "}"
    style += f".s{{animation:go {seconds:.2f}s linear infinite}}.c,.g{{animation-duration:{seconds:.2f}s;animation-iteration-count:infinite}}"

    body = f'<g transform="translate({left:.1f} {top})">'
    for index, (cell, n) in enumerate(days.items()):
        fill = ramp(math.sqrt(n / peak)) if n else empty
        extra = ""
        if n:
            bite = eaten[cell]
            style += (
                f"@keyframes c{index}{{0%,{at(bite - 0.3)}{{fill:{fill}}}"
                f"{at(bite)},99%{{fill:{empty}}}to{{fill:{fill}}}}}"
            )
            extra = f' class="c" style="animation-name:c{index}"'
        body += (
            f'<rect x="{cell[0] * pitch:.1f}" y="{cell[1] * pitch:.1f}" width="{size}" '
            f'height="{size}" rx="3" fill="{fill}"{extra}/>'
        )

    meals = sorted(eaten.values())
    full = longest(len(meals))
    for k in reversed(range(full)):
        inset = 0 if k == 0 else 0.5 + 1.8 * k / full
        side = size - 2 * inset
        part = (
            f'<rect x="{inset:.1f}" y="{inset:.1f}" width="{side:.1f}" height="{side:.1f}" '
            f'rx="4" fill="{mix(INK, "#b9a4ff", k / full)}"/>'
        )
        if k == 0:
            part += f'<circle cx="4.4" cy="5" r="1.5" fill="{BG}"/><circle cx="9.2" cy="5" r="1.5" fill="{BG}"/>'
        if k >= 4:
            # Joins the tail once enough squares are eaten, and goes before the next round.
            grown = meals[(k - 3) * 12 - 1] + k
            style += (
                f"@keyframes g{k}{{0%,{at(min(grown, steps - 3))}{{opacity:0}}"
                f"{at(min(grown + 1, steps - 2))},{at(steps - 1)}{{opacity:1}}to{{opacity:0}}}}"
            )
            part = f'<g class="g" opacity="0" style="animation-name:g{k}">{part}</g>'
        # Each part runs the same route, k steps behind the head.
        delay = (k - steps) * pace if k else 0
        body += f'<g class="s" style="animation-delay:{delay:.2f}s" transform="translate({-pitch} {3 * pitch:.1f})">{part}</g>'
    body += "</g>"
    first = date.fromisoformat(weeks[0]["contributionDays"][0]["date"])
    last = date.fromisoformat(weeks[-1]["contributionDays"][-1]["date"])
    body += text(left, 210, 18, INK, "A year of contributions", weight=600)
    body += text(1000 - left, 210, 15, MUTED, f"{first:%b %Y} to {last:%b %Y}", MONO, extra='text-anchor="end"')
    style += "@media(prefers-reduced-motion:reduce){.s,.c,.g{animation:none}}"
    svg(
        "snake.svg", 1000, 238,
        f"A snake eating {calendar['totalContributions']:,} contributions from the past year",
        body, style,
    )


if __name__ == "__main__":
    merged, projects, calendar = fetch()
    OUT.mkdir(exist_ok=True)
    hero()
    views()
    stats(merged, projects, calendar)
    snake(calendar)
    print(f"{merged} merged PRs in {projects} projects, {calendar['totalContributions']} contributions")
