"""Draws the animated profile cards and writes README.md. Needs only Python 3.9 or newer.

    python profile/build.py            sample numbers, labelled "Sample data"
    GITHUB_TOKEN=... python profile/build.py    real numbers from GitHub

Edit profile/config.json, not this file. GitHub runs this script once a day.
"""
import json
import os
import random
import sys
import textwrap
import urllib.request
from datetime import date, timedelta
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
CARDS = HERE / "cards"
CONFIG = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
# On GitHub the owner of the repo is always the right username.
CONFIG["username"] = os.environ.get("GITHUB_REPOSITORY_OWNER") or CONFIG["username"]
ICONS = json.loads((HERE / "icons.json").read_text(encoding="utf-8"))
AVATAR = json.loads((HERE / "avatar.json").read_text(encoding="utf-8"))

WIDTH = 840
LOOP = 16  # seconds: build, hold, clear, build again
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"

THEMES = {
    "dark": {
        "bg": "#0d1117", "border": "#30363d", "text": "#f0f6fc", "muted": "#9198a1", "empty": "#1b2129",
        "ramp": ["#5a2c19", "#96492a", "#d3763f", "#f7b27a"], "accent": "#f0955a",
        "face": ["#35191a", "#54281f", "#7f3f26", "#ad5f33", "#d18650", "#eab07c", "#f8d0a6", "#ffe8d0"],
        "series": ["#e76624", "#338ced", "#00a888", "#d28e05", "#e24d8b"], "other": "#656c76",
    },
    "light": {
        "bg": "#ffffff", "border": "#d1d9e0", "text": "#1f2328", "muted": "#59636e", "empty": "#ebedf0",
        "ramp": ["#f9cfa9", "#eb9a62", "#c9632c", "#86391a"], "accent": "#b2501f",
        "face": ["#35150f", "#57261a", "#843f22", "#b1602f", "#d4874d", "#ebb07a", "#f6cda3", "#fce3ca"],
        "series": ["#f47230", "#257de0", "#00b894", "#f2a600", "#ee7fac"], "other": "#818b98",
    },
}

# 5x7 letters, one number per row, five bits each
FONT = {
    "A": "14 17 17 31 17 17 17", "B": "30 17 17 30 17 17 30", "C": "14 17 16 16 16 17 14", "D": "30 17 17 17 17 17 30",
    "E": "31 16 16 30 16 16 31", "F": "31 16 16 30 16 16 16", "G": "14 17 16 23 17 17 14", "H": "17 17 17 31 17 17 17",
    "I": "31 4 4 4 4 4 31", "J": "7 2 2 2 2 18 12", "K": "17 18 20 24 20 18 17", "L": "16 16 16 16 16 16 31",
    "M": "17 27 21 21 17 17 17", "N": "17 25 21 19 17 17 17", "O": "14 17 17 17 17 17 14", "P": "30 17 17 30 16 16 16",
    "Q": "14 17 17 17 21 18 13", "R": "30 17 17 30 20 18 17", "S": "15 16 16 14 1 1 30", "T": "31 4 4 4 4 4 4",
    "U": "17 17 17 17 17 17 14", "V": "17 17 17 17 17 10 4", "W": "17 17 17 21 21 27 17", "X": "17 17 10 4 10 17 17",
    "Y": "17 17 10 4 4 4 4", "Z": "31 1 2 4 8 16 31", "-": "0 0 0 14 0 0 0", ".": "0 0 0 0 0 0 4", " ": "0 0 0 0 0 0 0",
}

QUERY = """query($login: String!) { user(login: $login) {
  contributionsCollection { totalCommitContributions contributionCalendar { totalContributions
    weeks { contributionDays { date contributionCount contributionLevel } } } }
  pullRequests { totalCount }
  issues { totalCount }
  repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) { totalCount nodes {
    stargazerCount languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } } } }
} }"""


# ---------------------------------------------------------------- numbers

def fetch(login, token):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-cards"})
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    user = (body.get("data") or {}).get("user")
    if not user:
        sys.exit(f"GitHub returned no data for '{login}': {body.get('errors')}")

    activity, repos = user["contributionsCollection"], user["repositories"]
    levels = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
    sizes = {}
    for repo in repos["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            if name not in CONFIG.get("hide_languages", []):
                sizes[name] = sizes.get(name, 0) + edge["size"]
    return {
        "sample": False,
        "stats": {"Yearly commits": activity["totalCommitContributions"], "Pull requests": user["pullRequests"]["totalCount"],
                  "Issues": user["issues"]["totalCount"], "Stars": sum(r["stargazerCount"] for r in repos["nodes"]),
                  "Repositories": repos["totalCount"]},
        "languages": sizes,
        "total": activity["contributionCalendar"]["totalContributions"],
        "weeks": [[(d["date"], d["contributionCount"], levels[d["contributionLevel"]]) for d in week["contributionDays"]]
                  for week in activity["contributionCalendar"]["weeks"]],
    }


def sample():
    rng, start = random.Random(7), date(2026, 1, 4)
    weeks, total = [], 0
    for w in range(53):
        week = []
        for d in range(7):
            busy = 22 <= w <= 25 or rng.random() < (.62 if d not in (0, 6) else .25)
            count = rng.randint(1, 9) if busy else 0
            total += count
            week.append(((start + timedelta(days=w * 7 + d)).isoformat(), count, min(4, (count + 2) // 2) if count else 0))
        weeks.append(week)
    return {"sample": True, "total": total, "weeks": weeks,
            "stats": {"Yearly commits": 320, "Pull requests": 18, "Issues": 12, "Stars": 9, "Repositories": 14},
            "languages": {"Python": 46, "Jupyter Notebook": 28, "SQL": 14, "HTML": 8, "Shell": 4}}


def streaks(weeks):
    """Longest run as a set of dates, its length, and the current run."""
    best, run = [], []
    days = [day for week in weeks for day in week]
    for day, count, _ in days:
        run = run + [day] if count else []
        if len(run) > len(best):
            best = run
    current = len(run)
    if not current and len(days) > 1 and days[-1][1] == 0:  # today may simply not have started yet
        for _, count, _ in reversed(days[:-1]):
            if not count:
                break
            current += 1
    return set(best), len(best), current


# ---------------------------------------------------------------- drawing

def pct(seconds):
    return f"{seconds / LOOP * 100:.2f}%"


BASE_CSS = f"""
text{{font-family:{SANS}}}
.m{{font-family:{MONO}}}
.in,.drop,.flip,.wipe{{animation:in {LOOP}s linear infinite both}}
.drop{{animation-name:drop;animation-timing-function:cubic-bezier(.2,.9,.3,1)}}
.flip{{animation-name:flip;transform-box:fill-box;transform-origin:center}}
.wipe{{animation-name:wipe}}
@keyframes in{{0%{{opacity:0}}2.5%,78%{{opacity:1}}82%,100%{{opacity:0}}}}
@keyframes drop{{0%{{opacity:0;transform:translateY(-46px)}}3%,78%{{opacity:1;transform:none}}82%,100%{{opacity:0;transform:none}}}}
@keyframes flip{{0%{{opacity:0;transform:scaleX(0)}}3%,78%{{opacity:1;transform:none}}81%,100%{{opacity:0;transform:scaleX(0)}}}}
@keyframes wipe{{0%{{clip-path:inset(0 100% 0 0)}}7%,78%{{clip-path:inset(0 0 0 0);opacity:1}}82%,100%{{clip-path:inset(0 0 0 0);opacity:0}}}}
"""
# Last, so it wins: people who ask for less motion see the finished card.
STILL_CSS = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def delay(seconds):
    return f'style="animation-delay:{seconds:.2f}s"'


def rect(x, y, size, fill, extra="", height=None, radius=2):
    return f'<rect x="{x:.5g}" y="{y:.5g}" width="{size:.5g}" height="{height or size:.5g}" rx="{radius}" fill="{fill}" {extra}/>'


def text(x, y, value, size, fill, extra=""):
    return f'<text x="{x:.5g}" y="{y:.5g}" font-size="{size}" fill="{fill}" {extra}>{escape(str(value))}</text>'


def card(name, theme, height, body, label, css="", width=WIDTH):
    t = THEMES[theme]
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" '
           f'aria-label="{escape(label)}"><title>{escape(label)}</title><style>{BASE_CSS}{css}{STILL_CSS}</style>'
           f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="14" fill="{t["bg"]}" stroke="{t["border"]}"/>{body}</svg>')
    (CARDS / f"{name}-{theme}.svg").write_text(svg, encoding="utf-8")


def heading(t, title, data=None):
    out = text(32, 44, title, 20, t["text"], 'font-weight="600"')
    if data and data["sample"]:
        out += text(WIDTH - 32, 44, "Sample data", 15, t["accent"], 'text-anchor="end" font-weight="600"')
    return out


def header(theme, t):
    rng = random.Random(3)
    out, pitch, size, left, top = [], 5.5, 4.6, 30, 28
    paths = {}
    for r, row in enumerate(AVATAR):
        for c, level in enumerate(row):
            x, y = left + c * pitch, top + r * pitch
            key = ("bg", 0) if level == "0" else (int(level), rng.randrange(14))
            paths.setdefault(key, []).append(f"M{x:.5g} {y:.5g}h{size}v{size}h-{size}z")
    out.append(f'<path fill="{t["empty"]}" d="{"".join(paths.pop(("bg", 0), []))}"/>')
    for (level, bucket), parts in paths.items():
        out.append(f'<path class="in" {delay(.2 + bucket * .13)} fill="{t["face"][level - 1]}" d="{"".join(parts)}"/>')

    lines = CONFIG["name"]
    columns = max(len(line) for line in lines) * 6 + 1
    rows = len(lines) * 9
    x0 = left + len(AVATAR[0]) * pitch + 34
    step = min((WIDTH - 32 - x0) / columns, 11.4)
    lit = {(1 + i * 9 + r, 1 + n * 6 + c)
           for i, line in enumerate(lines) for n, letter in enumerate(line.upper())
           for r, bits in enumerate(FONT.get(letter, FONT[" "]).split()) for c in range(5) if int(bits) >> (4 - c) & 1}
    y0 = 34
    for r in range(rows):
        for c in range(columns):
            x, y, start = x0 + c * step, y0 + r * step, 1.6 + c * .045 + rng.random() * .5
            out.append(rect(x, y, step - 2, t["empty"]))
            noise = rng.choice([0, 0, 1, 2, 3])
            if noise:
                out.append(rect(x, y, step - 2, t["ramp"][noise - 1], f'class="noise" {delay(start)}'))
            if (r, c) in lit:
                fill = t["ramp"][3] if theme == "dark" else t["ramp"][2]
                out.append(rect(x, y, step - 2, fill, f'class="in" {delay(start)}'))
    base = y0 + rows * step
    out.append(text(x0, base + 34, CONFIG["role"], 24, t["text"], 'font-weight="600"'))
    out.append(text(x0, base + 62, CONFIG["tagline"], 17, t["muted"]))
    css = f".noise{{opacity:0;animation:noise {LOOP}s linear infinite both}}@keyframes noise{{0%{{opacity:1}}3%,79%{{opacity:0}}84%,100%{{opacity:1}}}}"
    card("header", theme, round(top * 2 + len(AVATAR) * pitch), "".join(out), f'{CONFIG["full_name"]}, {CONFIG["role"]}. {CONFIG["tagline"]}', css)


def about(theme, t):
    facts, y, at = CONFIG["about"], 46, .3
    out = []

    def code(parts):
        nonlocal y, at
        spans = "".join(f'<tspan fill="{color}">{escape(value)}</tspan>' for value, color in parts)
        out.append(f'<text class="m wipe" {delay(at)} x="32" y="{y}" font-size="17" xml:space="preserve">{spans}</text>')
        y, at = y + 27, at + .8

    code([("SELECT ", t["accent"]), (", ".join(facts), t["text"])])
    code([("FROM   ", t["accent"]), ("people", t["text"])])
    code([("WHERE  ", t["accent"]), ("name = ", t["text"]), (f"'{CONFIG['full_name']}'", t["accent"]), (";", t["text"])])
    y += 8
    for key, value in facts.items():
        lines = textwrap.wrap(value, 62) or [""]
        out.append(f'<g class="in" {delay(at)}><path d="M32 {y - 13}H{WIDTH - 32}" stroke="{t["border"]}"/>')
        out.append(text(32, y + 12, key, 16, t["muted"], 'class="m"'))
        for i, line in enumerate(lines):
            out.append(text(190, y + 12 + i * 24, line, 17, t["text"]))
        out.append("</g>")
        y, at = y + 24 * len(lines) + 16, at + .35
    out.append(f'<g class="in" {delay(at)}>' + text(32, y + 10, "1 row returned", 15, t["muted"], 'class="m"') + "</g>")
    label = "About " + CONFIG["full_name"] + ". " + ". ".join(f"{k.replace('_', ' ')}: {v}" for k, v in facts.items())
    card("about", theme, y + 32, "".join(out), label)


def method(theme, t):
    """The same squares go from a mess, to a clean grid, to a chart, to one clear answer."""
    rng = random.Random(11)
    bars, step, size = [3, 4, 6, 5, 8, 7, 11], 16, 13
    total = sum(bars)
    left, floor = 48, 268
    targets = [(left + b * 52 + (n % 2) * step, floor - (n // 2) * step, b) for b, height in enumerate(bars) for n in range(height * 2)]
    order = list(range(len(targets)))
    rng.shuffle(order)
    out, css = [heading(t, "How I work with data")], []
    for i, (x, y, bar) in enumerate(targets):
        slot = order[i]
        gx, gy = left + 24 + (slot % 18) * 18, 130 + (slot // 18) * 18
        mx, my, turn = left + rng.random() * 350, 84 + rng.random() * 186, rng.randint(-70, 70)
        answer = bar == len(bars) - 1
        resting = t["accent"] if answer else t["ramp"][1 if theme == "dark" else 0]
        before = t["ramp"][slot % 3]
        lag = slot / total * 1.2
        css.append(f"@keyframes q{i}{{0%,{pct(2.2 + lag * .5)},100%{{transform:translate({mx - x:.0f}px,{my - y:.0f}px) rotate({turn}deg);fill:{before}}}"
                   f"{pct(3.4 + lag * .5)},{pct(5.2 + lag * .5)}{{transform:translate({gx - x:.0f}px,{gy - y:.0f}px);fill:{before}}}"
                   f"{pct(6.6 + lag * .5)},{pct(8.4)}{{transform:none;fill:{t['ramp'][1 if theme == 'dark' else 0]}}}"
                   f"{pct(9)},{pct(14.4)}{{transform:none;fill:{resting}}}}}")
        out.append(rect(x, y, size, resting, f'class="q" style="animation-name:q{i}"'))
    out.append(f'<path d="M{left - 6} {floor + 17}H{left + 372}" stroke="{t["border"]}" stroke-width="1.5"/>')
    stages = [("Collect", "Pull raw data from every source", 0, 2.6), ("Clean", "Fix gaps, duplicates and types", 2.6, 5.6),
              ("Analyse", "Group, compare and test", 5.6, 8.6), ("Explain", "Point to the answer that matters", 8.6, 15)]
    for i, (name, note, start, end) in enumerate(stages):
        y = 92 + i * 54
        rest = 1 if i == 3 else .7
        css.append(f"@keyframes g{i}{{0%,{pct(max(start - .3, 0))}{{opacity:{1 if i == 0 else .7}}}{pct(start + .01)},{pct(end)}{{opacity:1}}{pct(min(end + .3, LOOP))},100%{{opacity:.7}}}}")
        out.append(f'<g opacity="{rest}" style="animation:g{i} {LOOP}s linear infinite">{rect(472, y - 13, 14, t["accent"])}'
                   + text(500, y, name, 19, t["text"], 'font-weight="600"') + text(500, y + 23, note, 16, t["muted"]) + "</g>")
    css.append(f".q{{transform-box:fill-box;transform-origin:center;animation:{LOOP}s cubic-bezier(.4,0,.2,1) infinite both}}")
    card("method", theme, 310, "".join(out), "How I work with data: collect, clean, analyse, explain", "".join(css))


def stack(theme, t):
    items = CONFIG["stack"]
    out, w, h, gap, per_row = [heading(t, "Tools I use")], 122, 94, 8.8, 6
    for i, item in enumerate(items):
        x, y = 32 + (i % per_row) * (w + gap), 68 + (i // per_row) * (h + gap)
        icon = ICONS.get(item["icon"], ICONS["chart"])
        out.append(f'<g class="flip" {delay(.2 + i * .16)}>' + rect(x, y, w, t["empty"], height=h, radius=8)
                   + f'<path transform="translate({x + w / 2 - 16:.5g} {y + 17:.5g}) scale(1.3333)" fill="{t["accent"]}" d="{icon}"/>'
                   + text(x + w / 2, y + 77, item["name"], 16, t["text"], 'text-anchor="middle"') + "</g>")
    rows = -(-len(items) // per_row)
    card("stack", theme, round(68 + rows * (h + gap) + 22), "".join(out), "Tools I use: " + ", ".join(i["name"] for i in items))


def stats(theme, t, data):
    goals = [10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 25000, 50000, 100000]
    out, column = [heading(t, "GitHub activity", data)], (WIDTH - 64) / 5
    for i, (name, value) in enumerate(data["stats"].items()):
        x = 32 + i * column
        goal = next((g for g in goals if g > value), value)
        filled = min(10, -(-value * 10 // goal)) if value else 0
        for block in range(10):
            y = 220 - block * 15
            out.append(rect(x, y, 76, t["empty"], height=12))
            if block < filled:
                out.append(rect(x, y, 76, t["ramp"][min(3, block // 3)], f'class="drop" {delay(.3 + i * .25 + block * .13)}', height=12))
        out.append(text(x, 270, f"{value:,}", 28, t["text"], 'font-weight="600"'))
        out.append(text(x, 293, name, 15, t["muted"]))
        out.append(text(x + 84, 95, f"{goal:,}", 13, t["muted"]))
    out.append(text(32, 326, "Each tower fills toward the next milestone, shown beside it.", 14, t["muted"]))
    card("stats", theme, 348, "".join(out), "GitHub activity. " + ", ".join(f"{k}: {v}" for k, v in data["stats"].items())
         + (" (sample data)" if data["sample"] else ""))


def languages(theme, t, data):
    ranked = sorted(data["languages"].items(), key=lambda item: -item[1])
    total = sum(size for _, size in ranked)
    out = [heading(t, "Languages in my code", data)]
    shares = []
    if total:
        top, rest = ranked[:5], sum(size for _, size in ranked[5:])
        shares = [(name, size / total * 100, t["series"][i]) for i, (name, size) in enumerate(top)]
        if rest:
            shares.append(("Other", rest / total * 100, t["other"]))
    # Largest remainder, so the squares always add up to exactly 100
    counts = [int(share) for _, share, _ in shares]
    for i in sorted(range(len(shares)), key=lambda i: counts[i] - shares[i][1])[:100 - sum(counts) if shares else 0]:
        counts[i] += 1
    fills = [color for (_, _, color), count in zip(shares, counts) for _ in range(count)]
    for n in range(100):
        x, y = 32 + (n // 5) * 23, 70 + (n % 5) * 23
        out.append(rect(x, y, 19, t["empty"], radius=3))
        if n < len(fills):
            out.append(rect(x, y, 19, fills[n], f'class="in" {delay(.2 + n * .03)}', radius=3))
    labels = [f"{count}%" if count else "<1%" for count in counts]
    for i, (name, _, color) in enumerate(shares):
        y = 84 + i * 22.5
        out.append(rect(530, y - 12, 13, color, radius=3) + text(554, y, name, 16, t["text"])
                   + text(WIDTH - 32, y, labels[i], 16, t["muted"], 'text-anchor="end"'))
    out.append(text(32, 214, "One square is 1% of my public code." if shares else "Languages show up here after the first public project.", 14, t["muted"]))
    card("languages", theme, 238, "".join(out), "Languages: " + (", ".join(f"{name} {label}" for (name, _, _), label in zip(shares, labels)) or "none yet")
         + (" (sample data)" if data["sample"] else ""))


def streak(theme, t, data):
    best, longest, current = streaks(data["weeks"])
    out, pitch = [heading(t, "A year of contributions", data)], (WIDTH - 64 + 3) / max(len(data["weeks"]), 1)
    size, order = pitch - 3, sorted(best)
    for w, week in enumerate(data["weeks"]):
        for day, _, level in week:
            weekday = (date.fromisoformat(day).weekday() + 1) % 7
            x, y = 32 + w * pitch, 68 + weekday * pitch
            fill = t["ramp"][level - 1] if level else t["empty"]
            out.append(rect(x, y, size, t["empty"]))
            if level:
                out.append(rect(x, y, size, fill, f'class="in" {delay(.2 + w * .04)}'))
            if day in best:
                wait = 3 + order.index(day) * min(.16, 5 / len(order))
                out.append(f'<rect class="in" {delay(wait)} x="{x - 1:.5g}" y="{y - 1:.5g}" width="{size + 2:.5g}" height="{size + 2:.5g}" rx="3" fill="none" stroke="{t["text"]}" stroke-width="2"/>')
    y = 68 + 7 * pitch + 38
    plural = lambda n: f"{n} day" if n == 1 else f"{n} days"
    for x, value, name in ((32, f'{data["total"]:,}', "Contributions"), (250, plural(longest), "Longest streak, outlined above"), (560, plural(current), "Current streak")):
        out.append(text(x, y, value, 26, t["text"], 'font-weight="600"') + text(x, y + 24, name, 15, t["muted"]))
    card("streak", theme, round(y + 48), "".join(out), f'{data["total"]} contributions this year, longest streak {plural(longest)}, current streak {plural(current)}'
         + (" (sample data)" if data["sample"] else ""))


def project(theme, t, index, item, wide):
    width = WIDTH if wide else 412
    lines = textwrap.wrap(item["description"], 66 if wide else 44)
    out = [text(32, 46, item["name"], 21, t["text"], 'font-weight="600"')]
    for i, line in enumerate(lines):
        out.append(text(32, 78 + i * 25, line, 17, t["muted"]))
    y = 78 + (len(lines) if wide else max(len(lines), 3)) * 25 + 14
    out.append(text(32, y, ", ".join(item.get("tools", [])), 16, t["accent"], 'font-weight="600"'))
    height = y + 28
    rng, columns = random.Random(index + 20), 10 if wide else 5
    if wide:  # a small bar chart that builds itself
        for c in range(columns):
            tall = rng.randint(2, 4) + c // 4
            for r in range(tall):
                out.append(rect(width - 32 - (columns - c) * 17 + 3, height - 42 - r * 17, 14, t["ramp"][min(r, 3)], f'class="drop" {delay(.4 + c * .12 + r * .1)}'))
    card(f"project-{index + 1}", theme, height, "".join(out), f'{item["name"]}: {item["description"]}', width=width)


def button(theme, t, key, label):
    width = 64 + round(len(label) * 9.6)
    icon = {"email": "gmail"}.get(key, key)
    body = (f'<path transform="translate(20 14) scale(.8333)" fill="{t["accent"]}" d="{ICONS[icon]}"/>'
            + text(50, 30, label, 17, t["text"], 'font-weight="600"'))
    card(f"link-{key}", theme, 48, body, label, width=width)


def footer(theme, t):
    out = [text(32, 42, "$ git push origin main", 17, t["text"], 'class="m"')]
    for i in range(48):
        x = 32 + i * 16.2
        out.append(rect(x, 60, 13, t["empty"]))
        out.append(rect(x, 60, 13, t["ramp"][min(3, i // 12)], f'class="in" {delay(.4 + i * .07)}'))
    out.append(f'<g class="in" {delay(4.2)}>' + text(32, 104, "Everything up-to-date", 17, t["muted"], 'class="m"') + "</g>")
    card("footer", theme, 126, "".join(out), "git push origin main. Everything up-to-date.")


# ---------------------------------------------------------------- README

def picture(name, alt, width="100%"):
    return (f'<picture><source media="(prefers-color-scheme: light)" srcset="profile/cards/{name}-light.svg">'
            f'<img src="profile/cards/{name}-dark.svg" width="{width}" alt="{escape(alt)}"></picture>')


def links():
    found = [("linkedin", "LinkedIn", CONFIG["links"].get("linkedin")),
             ("github", "GitHub", f'https://github.com/{CONFIG["username"]}'),
             ("email", "Email", CONFIG["links"].get("email") and f'mailto:{CONFIG["links"]["email"]}')]
    return [item for item in found if item[2]]


def write_readme():
    projects = CONFIG["projects"][:4]
    about_text = ". ".join(CONFIG["about"].values())
    parts = [picture("header", f'{CONFIG["full_name"]}, {CONFIG["role"]}'), picture("about", about_text),
             picture("method", "How I work with data: collect, clean, analyse, explain"),
             picture("stack", "Tools I use: " + ", ".join(i["name"] for i in CONFIG["stack"]))]
    row = []
    for i, item in enumerate(projects):
        wide = len(projects) % 2 == 1 and i == len(projects) - 1
        row.append(f'<a href="{escape(item["url"])}">{picture(f"project-{i + 1}", item["name"], "100%" if wide else "49%")}</a>')
        if wide or len(row) == 2:
            parts.append("\n".join(row))
            row = []
    parts += [picture("stats", "GitHub activity"), picture("languages", "Languages in my code"), picture("streak", "A year of contributions")]
    parts.append("\n".join(f'<a href="{escape(url)}">{picture(f"link-{key}", label, "")}</a>'.replace(' width=""', "") for key, label, url in links()))
    parts.append(picture("footer", "git push origin main"))
    body = "\n\n".join(f'<p align="center">\n{part}\n</p>' for part in parts)
    (HERE.parent / "README.md").write_text(f"<!-- Made by profile/build.py. Edit profile/config.json instead. -->\n\n{body}\n", encoding="utf-8")


def main():
    token = os.environ.get("GITHUB_TOKEN")
    data = fetch(CONFIG["username"], token) if token else sample()
    CARDS.mkdir(exist_ok=True)
    for old in CARDS.glob("*.svg"):
        old.unlink()
    projects = CONFIG["projects"][:4]
    for theme, t in THEMES.items():
        header(theme, t), about(theme, t), method(theme, t), stack(theme, t)
        stats(theme, t, data), languages(theme, t, data), streak(theme, t, data), footer(theme, t)
        for i, item in enumerate(projects):
            project(theme, t, i, item, len(projects) % 2 == 1 and i == len(projects) - 1)
        for key, label, _ in links():
            button(theme, t, key, label)
    write_readme()
    print(f"Built {len(list(CARDS.glob('*.svg')))} cards with {'sample' if data['sample'] else 'real'} numbers.")


if __name__ == "__main__":
    main()
