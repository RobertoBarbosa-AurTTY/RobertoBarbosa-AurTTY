#!/usr/bin/env python3
"""Pixel-art GitHub trophies.

Fetches a user's public GitHub numbers and draws a grid of pixel-art
trophies as a single SVG. Everything (cups, text, borders) is drawn with
rects, so there are no fonts or external services involved.

Usage:
    GITHUB_TOKEN=... python3 pixel_trophies.py USER -o assets/trophies.svg
    python3 pixel_trophies.py --demo -o demo.svg   # every rank, no network
"""

import argparse
import datetime as dt
import json
import os
import sys
import urllib.request

# --- Palette (dark, Tokyo Night based) ------------------------------------

BG = "#07070c"
CARD = "#0d0e15"
OUTLINE = "#05050a"
TEXT = "#c0caf5"
MUTED = "#3b4261"
DIM = "#565f89"
BAR_BG = "#1a1b26"
PLINTH = ("#2a2e42", "#414868")  # base, top highlight
LAUREL = ("#ffc777", "#a8782f")
STAR = "#c0caf5"

# rank -> (main, highlight, shade)
RANK_COLORS = {
    "?": ("#2a2e42", "#3b4261", "#1c1f2e"),
    "C": ("#737aa2", "#c0caf5", "#3b4261"),
    "B": ("#ff9e64", "#ffd2b0", "#b3592b"),
    "A": ("#7dcfff", "#e0f5ff", "#2f7fb8"),
    "S": ("#ffc777", "#fff6d0", "#c7872f"),
    "SS": ("#ff757f", "#ffc8cc", "#b8323f"),
    "SSS": ("#c099ff", "#f3e8ff", "#6f42c9"),
}
RANKS = ["C", "B", "A", "S", "SS", "SSS"]

# --- Categories -------------------------------------------------------------
# name, stat key, thresholds for C..SSS, titles for C..SSS

CATEGORIES = [
    ("COMMITS", "commits", [1, 100, 300, 800, 2000, 5000],
     ["FIRST COMMIT", "COMMITTER", "CODE SMITH", "COMMIT MACHINE",
      "COMMIT LEGEND", "KEYBOARD GOD"]),
    ("PULL REQUESTS", "prs", [1, 5, 20, 50, 100, 250],
     ["FIRST PR", "CONTRIBUTOR", "PR CRAFTER", "MERGE MASTER",
      "PR CHAMPION", "PR LEGEND"]),
    ("REPOSITORIES", "repos", [1, 5, 10, 20, 40, 80],
     ["FIRST REPO", "BUILDER", "ARCHITECT", "REPO FACTORY",
      "REPO EMPIRE", "REPO LEGEND"]),
    ("STARS", "stars", [1, 5, 20, 50, 100, 500],
     ["FIRST STAR", "RISING STAR", "SHINING STAR", "SUPERSTAR",
      "CONSTELLATION", "GALAXY"]),
    ("LANGUAGES", "languages", [1, 3, 5, 8, 12, 16],
     ["SPEAKER", "BILINGUAL", "POLYGLOT", "HYPERPOLYGLOT",
      "BABEL MASTER", "OMNILINGUAL"]),
    ("FOLLOWERS", "followers", [1, 5, 20, 50, 100, 500],
     ["FIRST FRIEND", "NETWORKER", "INFLUENCER", "CELEBRITY",
      "ICON", "LIVING LEGEND"]),
]

# --- 5x7 bitmap font --------------------------------------------------------

FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
}

# 3x5 font for the rank letter on the cup
MINI = {
    "S": ["###", "#..", "###", "..#", "###"],
    "A": [".#.", "#.#", "###", "#.#", "#.#"],
    "B": ["##.", "#.#", "##.", "#.#", "##."],
    "C": ["###", "#..", "#..", "#..", "###"],
    "?": ["##.", "..#", ".#.", "...", ".#."],
}

# --- Sprites ----------------------------------------------------------------
# O outline, H highlight, M main, S shade

CUP = [
    "......OOOOOOOOOO......",
    ".....OHHHHHHHHHHO.....",
    ".....OOOOOOOOOOOO.....",
    ".SSSSOHHMMMMMMSSOSSSS.",
    "S....OHHMMMMMMSSO....S",
    "S....OHHMMMMMMSSO....S",
    "S....OHHMMMMMMSSO....S",
    ".S...OHHMMMMMMSSO...S.",
    "..S..OHHMMMMMMSSO..S..",
    "...SSOOHMMMMMMSOOSS...",
    "......OOHMMMMSOO......",
    ".......OOHMMSOO.......",
    ".........OMSO.........",
    ".........OMSO.........",
    "........OOMSOO........",
    ".........OMSO.........",
    ".......OOHMMSOO.......",
    "......OHHMMMMMSO......",
    "......OOOOOOOOOO......",
]

# 5-point star emblem on the cup body (S and up)
EMBLEM = [
    "..#..",
    "#####",
    ".###.",
    ".#.#.",
]

# two-frame torch flame (S and up). R outer, Y middle, W core
FLAME = [
    ["...R..", "..RR..", ".RYR..", ".RYYR.", "RYWYRR", "RYWWYR", ".RYYR."],
    ["..R...", "..RR..", "..RYR.", ".RYYR.", "RRYWYR", "RYWWYR", ".RYYR."],
]
FLAME_COLORS = {"R": "#ff757f", "Y": "#ffc777", "W": "#fff6d0"}

CONFETTI = ["#ff757f", "#ffc777", "#9ece6a", "#7dcfff", "#c099ff", "#ff9e64"]


# --- SVG helpers ------------------------------------------------------------

def rect(x, y, w, h, color, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"{extra}/>'


def bitmap(rows, x, y, scale, color):
    """Draw a bitmap, merging horizontal runs of pixels into one rect."""
    out = []
    for ry, row in enumerate(rows):
        rx = 0
        while rx < len(row):
            if row[rx] == "#":
                start = rx
                while rx < len(row) and row[rx] == "#":
                    rx += 1
                out.append(rect(x + start * scale, y + ry * scale,
                                (rx - start) * scale, scale, color))
            else:
                rx += 1
    return out


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def text(s, x, y, scale, color, shadow=None):
    out = []
    if shadow:
        out += text(s, x + scale, y + scale, scale, shadow)
    for i, ch in enumerate(s.upper()):
        out += bitmap(FONT.get(ch, FONT["?"]), x + i * 6 * scale, y, scale, color)
    return out


def text_center(s, cx, y, scale, color, shadow=None):
    return text(s, cx - text_width(s, scale) // 2, y, scale, color, shadow)


def sprite(grid, x, y, scale, colors):
    out = []
    for ry, row in enumerate(grid):
        rx = 0
        while rx < len(row):
            ch = row[rx]
            if ch in colors:
                start = rx
                while rx < len(row) and row[rx] == ch:
                    rx += 1
                out.append(rect(x + start * scale, y + ry * scale,
                                (rx - start) * scale, scale, colors[ch]))
            else:
                rx += 1
    return out


def rng(seed):
    """Tiny deterministic PRNG, so the SVG only changes when stats change."""
    state = seed & 0xFFFFFFFF
    while True:
        state = (1103515245 * state + 12345) & 0x7FFFFFFF
        yield state


# --- Trophy card ------------------------------------------------------------

CARD_W, CARD_H = 232, 244
PX = 4  # sprite pixel size


def rank_for(value, thresholds):
    idx = -1
    for i, t in enumerate(thresholds):
        if value >= t:
            idx = i
    return idx


def rays(cx, cy, radius, color, count=14):
    """Sunburst behind the trophy, alternate wedges filled."""
    import math
    out = []
    step = 2 * math.pi / count
    for i in range(0, count, 2):
        a0, a1 = i * step - math.pi / 2, (i + 1) * step - math.pi / 2
        pts = [(cx, cy),
               (cx + radius * math.cos(a0), cy + radius * math.sin(a0)),
               (cx + radius * math.cos(a1), cy + radius * math.sin(a1))]
        out.append('<polygon points="%s" fill="%s"/>'
                   % (" ".join(f"{x:.0f},{y:.0f}" for x, y in pts), color))
    return out


def wreath(cx, cy, radius, light, dark):
    """Laurel branches on both sides, leaves snapped to the pixel grid."""
    import math
    out = []
    for side in (-1, 1):
        for k, deg in enumerate(range(130, 242, 8)):
            a = math.radians(deg)
            x = cx + side * radius * math.cos(a) * -1
            y = cy - radius * math.sin(a)
            gx, gy = int(x // PX) * PX, int(y // PX) * PX
            out.append(rect(gx, gy, PX, PX, light))
            # leaf points outward, alternating up and down
            ox = side * PX
            oy = -PX if k % 2 == 0 else PX
            out.append(rect(gx + ox, gy + oy, PX, PX, dark if k % 2 else light))
            out.append(rect(gx - ox, gy, PX, PX, dark))
    return out


def card(x, y, n, name, value, thresholds, titles):
    idx = rank_for(value, thresholds)
    rank = RANKS[idx] if idx >= 0 else "?"
    main, light, shade = RANK_COLORS[rank]
    locked = idx < 0
    out = [f'<g transform="translate({x},{y})">']
    clip = f"c{n}"
    out.append(f'<clipPath id="{clip}"><rect x="4" y="4" width="{CARD_W - 8}" '
               f'height="{CARD_H - 8}"/></clipPath>')

    # body + neon pixel border with notched corners
    out.append(rect(0, 0, CARD_W, CARD_H, shade if not locked else MUTED))
    out.append(rect(2, 2, CARD_W - 4, CARD_H - 4, OUTLINE))
    out.append(rect(4, 4, CARD_W - 8, CARD_H - 8, CARD))
    for cx_, cy_ in [(0, 0), (CARD_W - 4, 0), (0, CARD_H - 4), (CARD_W - 4, CARD_H - 4)]:
        out.append(rect(cx_, cy_, 4, 4, BG))
    if not locked:
        for cx_, cy_ in [(4, 4), (CARD_W - 12, 4), (4, CARD_H - 6), (CARD_W - 12, CARD_H - 6)]:
            out.append(rect(cx_, cy_, 8, 2, main))

    cx = CARD_W // 2
    sx = cx - len(CUP[0]) * PX // 2
    sy = 70                       # cup top
    body_cy = sy + 6 * PX         # middle of the cup body
    cup_bottom = sy + len(CUP) * PX

    out.append(f'<g clip-path="url(#{clip})">')
    # sunburst
    if not locked:
        pulse = ' class="pulse"' if idx >= 3 else ""
        out.append(f'<g opacity="0.12"{pulse}>'
                   + "".join(rays(cx, body_cy, 170, main)) + "</g>")
    # starfield
    r = rng(n * 7919 + 17)
    for _ in range(16):
        sx_ = 8 + next(r) % (CARD_W - 16)
        sy_ = 40 + next(r) % 110
        op = (1 + next(r) % 3) / 10
        out.append(rect(sx_ // 2 * 2, sy_ // 2 * 2, 2, 2, STAR, f' opacity="{op}"'))
    # confetti (SS and up)
    if idx >= 4:
        for k in range(18):
            cx2 = 10 + next(r) % (CARD_W - 20)
            cy2 = 30 + next(r) % 120
            col = CONFETTI[next(r) % len(CONFETTI)]
            w = 4 if k % 3 else 2
            delay = (next(r) % 20) / 10
            out.append(f'<g class="fall" style="animation-delay:-{delay}s">'
                       + rect(cx2 // 2 * 2, cy2 // 2 * 2, w, 2 if w == 4 else 4, col)
                       + "</g>")
    out.append("</g>")

    # header: category left, rank badge right
    out += text(name, 14, 14, 2, DIM)
    bw = text_width(rank, 3)
    out += text(rank, CARD_W - 14 - bw, 12, 3, main if not locked else MUTED, OUTLINE)

    # laurel wreath: green for B/A, gold from S up
    if idx >= 1:
        leaves = LAUREL if idx >= 3 else ("#9ece6a", "#4f7a2a")
        out += wreath(cx, body_cy + 4, 15 * PX, *leaves)

    # cup
    out += sprite(CUP, sx, sy, PX, {"O": OUTLINE, "H": light, "M": main, "S": shade})
    if not locked:
        out.append(rect(sx + 7 * PX, sy + 4 * PX, PX, PX, "#ffffff", ' opacity="0.9"'))
        out.append(rect(sx + 7 * PX, sy + 5 * PX, PX, PX * 2, "#ffffff", ' opacity="0.5"'))
    else:
        out += bitmap(FONT["?"], cx - 5, sy + 4 * PX, 2, OUTLINE)
    if idx >= 3:
        out += bitmap(EMBLEM, cx - 5 * 2 // 2 * 2 + 1, sy + 5 * PX, 2, light)

    # torch flame on the rim (S and up), two frames swapping
    if idx >= 3:
        fx = cx - 3 * PX
        fy = sy - 6 * PX
        for f, frame in enumerate(FLAME):
            out.append(f'<g class="fl{f}">' + "".join(
                sprite(frame, fx, fy, PX, FLAME_COLORS)) + "</g>")

    # sparkles (SSS)
    if rank == "SSS":
        for i, (gx, gy) in enumerate([(-2, 1), (21, 0), (-1, 12), (22, 13)]):
            px_, py_ = sx + gx * PX, sy + gy * PX
            out.append(f'<g class="tw" style="animation-delay:{i * 0.4}s">'
                       + rect(px_ + PX, py_, PX, PX * 3, "#ffffff")
                       + rect(px_, py_ + PX, PX * 3, PX, "#ffffff") + "</g>")

    # title, value
    ty = cup_bottom + 22
    title = titles[idx] if not locked else "LOCKED"
    out += text_center(title, cx, ty, 2, TEXT if not locked else MUTED, OUTLINE)

    if idx + 1 < len(thresholds):
        goal = thresholds[idx + 1]
        prev = thresholds[idx] if not locked else 0
        frac = (value - prev) / (goal - prev)
        label, tag = f"{value} / {goal}", f"NEXT {RANKS[idx + 1]}"
    else:
        frac, label, tag = 1.0, f"{value}", "MAX"
    out += text(label, 18, ty + 24, 2, main if not locked else DIM)
    out += text(tag, CARD_W - 18 - text_width(tag, 1), ty + 30, 1, DIM)

    # segmented progress bar with a highlight row
    segs, seg_w, gap = 20, 8, 2
    bwid = segs * (seg_w + gap) - gap
    bx = cx - bwid // 2
    by = ty + 46
    filled = int(max(0.0, min(1.0, frac)) * segs)
    for i in range(segs):
        sxx = bx + i * (seg_w + gap)
        if i < filled:
            out.append(rect(sxx, by, seg_w, 10, main))
            out.append(rect(sxx, by, seg_w, 2, light))
            out.append(rect(sxx, by + 8, seg_w, 2, shade))
        else:
            out.append(rect(sxx, by, seg_w, 10, BAR_BG))

    out.append("</g>")
    return out


def render(stats):
    cols, gap = 3, 12
    rows = (len(CATEGORIES) + cols - 1) // cols
    width = cols * CARD_W + (cols - 1) * gap
    height = rows * CARD_H + (rows - 1) * gap
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" shape-rendering="crispEdges">',
        "<style>"
        ".tw{animation:tw 1.6s steps(2,end) infinite}"
        "@keyframes tw{0%{opacity:1}100%{opacity:0}}"
        ".pulse{animation:pulse 2.4s steps(3,end) infinite alternate}"
        "@keyframes pulse{0%{opacity:.08}100%{opacity:.2}}"
        ".fl0{animation:fl .5s steps(1,end) infinite}"
        ".fl1{animation:fl .5s steps(1,end) infinite -.25s}"
        "@keyframes fl{0%{opacity:1}50%{opacity:0}}"
        ".fall{animation:fall 3s steps(15,end) infinite}"
        "@keyframes fall{0%{transform:translateY(-30px);opacity:0}"
        "10%{opacity:1}100%{transform:translateY(60px);opacity:0}}"
        "</style>",
    ]
    for i, (name, key, thresholds, titles) in enumerate(CATEGORIES):
        x = (i % cols) * (CARD_W + gap)
        y = (i // cols) * (CARD_H + gap)
        out += card(x, y, i, name, stats[key], thresholds, titles)
    # CRT scanlines over everything
    out.append(f'<g opacity="0.05">' + "".join(
        rect(0, yy, width, 1, "#000000") for yy in range(0, height, 3)) + "</g>")
    out.append("</svg>")
    return "\n".join(out) + "\n"


# --- GitHub data ------------------------------------------------------------

def graphql(token, query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "pixel-trophies"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = json.load(resp)
    if body.get("errors"):
        sys.exit(f"GraphQL error: {body['errors']}")
    return body["data"]


def fetch_stats(user, token):
    data = graphql(token, """
      query($login: String!, $prs: String!) {
        prs: search(query: $prs, type: ISSUE) { issueCount }
        user(login: $login) {
          createdAt
          followers { totalCount }
          repositories(first: 100, ownerAffiliations: OWNER, isFork: false,
                       privacy: PUBLIC) {
            totalCount
            nodes { stargazerCount languages(first: 20) { nodes { name } } }
          }
        }
      }""", {"login": user, "prs": f"is:pr is:public author:{user}"})
    public_prs = data["prs"]["issueCount"]
    data = data["user"]

    repos = data["repositories"]
    languages = {lang["name"] for r in repos["nodes"] for lang in r["languages"]["nodes"]}

    # Commits: GitHub only answers one year per contributionsCollection.
    first_year = int(data["createdAt"][:4])
    this_year = dt.date.today().year
    parts = []
    for year in range(first_year, this_year + 1):
        parts.append(
            f'y{year}: contributionsCollection(from: "{year}-01-01T00:00:00Z", '
            f'to: "{year}-12-31T23:59:59Z") '
            "{ totalCommitContributions restrictedContributionsCount }")
    years = graphql(token, "query($login: String!) { user(login: $login) { %s } }"
                    % " ".join(parts), {"login": user})["user"]
    commits = sum(y["totalCommitContributions"] + y["restrictedContributionsCount"]
                  for y in years.values())

    return {
        "commits": commits,
        "prs": public_prs,  # public only, so the count does not depend on the token
        "repos": repos["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos["nodes"]),
        "languages": len(languages),
        "followers": data["followers"]["totalCount"],
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("user", nargs="?")
    ap.add_argument("-o", "--output", default="trophies.svg")
    ap.add_argument("--demo", action="store_true",
                    help="render one card per rank instead of real stats")
    args = ap.parse_args()

    if args.demo:
        # one category per rank: C, B, A, S, SS, SSS
        stats = {}
        for i, (_, key, thresholds, _) in enumerate(CATEGORIES):
            nxt = thresholds[i + 1] if i + 1 < len(thresholds) else thresholds[i]
            stats[key] = (thresholds[i] + nxt) // 2
    else:
        if not args.user:
            ap.error("user is required unless --demo is given")
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            sys.exit("GITHUB_TOKEN is not set")
        stats = fetch_stats(args.user, token)
        print(json.dumps(stats), file=sys.stderr)

    with open(args.output, "w") as f:
        f.write(render(stats))


if __name__ == "__main__":
    main()
