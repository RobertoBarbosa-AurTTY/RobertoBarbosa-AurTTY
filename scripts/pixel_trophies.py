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

# --- Sprites (20x20) ------------------------------------------------------
# O outline, H highlight, M main, S shade, P plinth, Q plinth top

CUP = [
    "....................",
    ".....OOOOOOOOOO.....",
    "....OHHHHHHHHHHO....",
    ".OOOOHMMMMMMMMSOOOO.",
    "O..OHHMMMMMMMMSSO..O",
    "O..OHHMMMMMMMMSSO..O",
    "O..OHHMMMMMMMMSSO..O",
    ".O.OHHMMMMMMMMSSO.O.",
    "..OOOHHMMMMMMSSOOO..",
    "....OOHMMMMMMSOO....",
    ".....OOHMMMMSOO.....",
    "......OOOMSOOO......",
    "........OMSO........",
    "........OMSO........",
    ".......OHMMSO.......",
    "......OOOOOOOO......",
    ".....OQQQQQQQQO.....",
    ".....OPPPPPPPPO.....",
    ".....OPPPPPPPPO.....",
    ".....OOOOOOOOOO.....",
]

# laurel wreath around the cup (SS and SSS)
LAUREL_MASK = [
    "....................",
    "....................",
    "....................",
    "....................",
    "....................",
    "L..................L",
    "DL................LD",
    "L.................L.",
    "DL...............LD.",
    ".L................L.",
    ".DL..............LD.",
    "..L..............L..",
    "..DL............LD..",
    "...LL..........LL...",
    "....DL........LD....",
    "....................",
    "....................",
    "....................",
    "....................",
    "....................",
]

SPARKLES = [(1, 0), (17, 1), (0, 14), (18, 16)]  # grid cells, SSS only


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

CARD_W, CARD_H = 232, 216
PX = 4  # sprite pixel size


def rank_for(value, thresholds):
    idx = -1
    for i, t in enumerate(thresholds):
        if value >= t:
            idx = i
    return idx


# handles are drawn in the shade color so they read on the dark card
CUP = [
    "".join("S" if ch == "O" and 3 <= ry <= 8 and (rx < 4 or rx > 15) else ch
            for rx, ch in enumerate(row))
    for ry, row in enumerate(CUP)
]


def card(x, y, n, name, value, thresholds, titles):
    idx = rank_for(value, thresholds)
    rank = RANKS[idx] if idx >= 0 else "?"
    main, light, shade = RANK_COLORS[rank]
    locked = idx < 0
    out = [f'<g transform="translate({x},{y})">']

    # body + neon pixel border with notched corners
    out.append(rect(0, 0, CARD_W, CARD_H, shade if not locked else MUTED))
    out.append(rect(2, 2, CARD_W - 4, CARD_H - 4, OUTLINE))
    out.append(rect(4, 4, CARD_W - 8, CARD_H - 8, CARD))
    for cx_, cy_ in [(0, 0), (CARD_W - 4, 0), (0, CARD_H - 4), (CARD_W - 4, CARD_H - 4)]:
        out.append(rect(cx_, cy_, 4, 4, BG))
    # bright corner ticks
    if not locked:
        for cx_, cy_ in [(4, 4), (CARD_W - 12, 4), (4, CARD_H - 6), (CARD_W - 12, CARD_H - 6)]:
            out.append(rect(cx_, cy_, 8, 2, main))

    # starfield
    r = rng(n * 7919 + 17)
    for _ in range(14):
        sx_ = 8 + next(r) % (CARD_W - 16)
        sy_ = 30 + next(r) % 90
        op = (1 + next(r) % 3) / 10
        out.append(rect(sx_ // 2 * 2, sy_ // 2 * 2, 2, 2, STAR, f' opacity="{op}"'))

    cx = CARD_W // 2

    # header: category left, rank badge right
    out += text(name, 14, 14, 2, DIM)
    badge = rank
    bw = text_width(badge, 3)
    out += text(badge, CARD_W - 14 - bw, 12, 3, main if not locked else MUTED, OUTLINE)

    # dithered aura behind the cup
    sx = cx - len(CUP[0]) * PX // 2
    sy = 42
    acx, acy = cx, sy + 40
    if not locked:
        aura = []
        for gy in range(-14, 15):
            for gx in range(-14, 15):
                d = (gx * gx + gy * gy) ** 0.5
                if d < 7 or (d < 11 and (gx + gy) % 2 == 0) or (d < 14 and gx % 2 == 0 and gy % 2 == 0):
                    aura.append(rect(acx + gx * PX - 2, acy + gy * PX - 2, PX, PX, main))
        pulse = ' class="pulse"' if idx >= 3 else ""
        out.append(f'<g opacity="0.13"{pulse}>' + "".join(aura) + "</g>")

    # cup
    colors = {"O": OUTLINE, "H": light, "M": main, "S": shade,
              "P": PLINTH[0], "Q": PLINTH[1]}
    out += sprite(CUP, sx, sy, PX, colors)
    if rank in ("SS", "SSS"):
        out += sprite(LAUREL_MASK, sx, sy, PX, {"L": LAUREL[0], "D": LAUREL[1]})
    # shine on the cup
    if not locked:
        out.append(rect(sx + 6 * PX, sy + 4 * PX, PX, PX, "#ffffff", ' opacity="0.9"'))
        out.append(rect(sx + 6 * PX, sy + 5 * PX, PX, PX * 2, "#ffffff", ' opacity="0.5"'))
    else:
        out += bitmap(FONT["?"], cx - 5, sy + 4 * PX, 2, OUTLINE)

    if rank == "SSS":
        for i, (gx, gy) in enumerate(SPARKLES):
            px_, py_ = sx + gx * PX, sy + gy * PX
            out.append(f'<g class="tw" style="animation-delay:{i * 0.4}s">'
                       + rect(px_ + PX, py_, PX, PX * 3, "#ffffff")
                       + rect(px_, py_ + PX, PX * 3, PX, "#ffffff") + "</g>")

    # title, value
    title = titles[idx] if not locked else "LOCKED"
    out += text_center(title, cx, 140, 2, TEXT if not locked else MUTED, OUTLINE)

    if idx + 1 < len(thresholds):
        goal = thresholds[idx + 1]
        prev = thresholds[idx] if not locked else 0
        frac = (value - prev) / (goal - prev)
        label = f"{value} / {goal}"
        nxt = RANKS[idx + 1]
    else:
        frac, label, nxt = 1.0, f"{value}", "MAX"
    out += text(label, 18, 166, 2, main if not locked else DIM)
    tag = f"NEXT {nxt}" if nxt != "MAX" else "MAX"
    out += text(tag, CARD_W - 18 - text_width(tag, 1) * 1, 172, 1, DIM)

    # segmented progress bar with a highlight row
    segs, seg_w, gap = 20, 8, 2
    bwid = segs * (seg_w + gap) - gap
    bx = cx - bwid // 2
    filled = int(max(0.0, min(1.0, frac)) * segs)
    for i in range(segs):
        sxx = bx + i * (seg_w + gap)
        if i < filled:
            out.append(rect(sxx, 188, seg_w, 10, main))
            out.append(rect(sxx, 188, seg_w, 2, light))
            out.append(rect(sxx, 196, seg_w, 2, shade))
        else:
            out.append(rect(sxx, 188, seg_w, 10, BAR_BG))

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
        "@keyframes pulse{0%{opacity:.08}100%{opacity:.22}}"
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
