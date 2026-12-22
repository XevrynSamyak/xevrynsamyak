"""Draws the tech stack boxes, and the stats and languages cards from my GitHub repos.
Standard library only.

    GH_TOKEN=... python3 assets/stats.py      (or just run it where `gh` is signed in)
    python3 assets/stats.py --selftest
"""
import collections
import datetime as dt
import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.request

LOGIN, NAMES = "XevrynSamyak", {"samyak jain", "xevrynsamyak"}
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
# Second copies of another repo, and café pages that are mostly embedded images.
# Counting them would inflate the language shares.
NOT_LANGUAGES = {"quantum-4d-engine", "bite", "oblivion", "roblox-site", "cafe", "xevrynsamyak"}
# Its commits carry assigned dates, so it can't say which days I worked.
NOT_DAYS = {"100_days_of_codes"}
MAX_DAYS = 180

# Name and box colour. "|" starts a new row on a wide screen, "/" on a phone.
STACK = """C #e0479e, Python #3b82f6, TypeScript #f0652f, JavaScript #c29200, / HTML #0ea37a, CSS #8b5cf6, GLSL #12a8d8,
| React #5ce1ff, Next.js #566076, Vite #c9a7ff, / Three.js #c6f135, Tailwind #0b7f8a, FastAPI #0a7d4f,
| MongoDB #6cc24a, / PyTorch #d3202f, NumPy #8fa3ff, scikit-learn #ffb03b, Git #a3154f, Vercel #9db4ce"""
BOXES = [item.strip(" |/\n").rsplit(None, 1) for item in STACK.split(",")]

HISTORY = """history(first: 100, after: %s) { pageInfo { hasNextPage endCursor }
  nodes { oid authoredDate author { name user { login } } } }"""
REPOS = """{ user(login: "%s") { repositories(first: 100, ownerAffiliations: OWNER, isFork: false) { nodes {
  name isPrivate languages(first: 20) { edges { size node { name } } }
  defaultBranchRef { target { ... on Commit { %s } } } } } } }""" % (LOGIN, HISTORY % "null")
MORE = """{ repository(owner: "%s", name: "%s") { defaultBranchRef { target { ... on Commit { %s } } } } }"""


def ask(query, token):
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": query}).encode(),
                                 {"Authorization": f"Bearer {token}", "User-Agent": "profile-stats"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        sys.exit(f"GitHub said no: {body['errors'][0]['message']}")
    return body["data"]


def fetch(token):
    """-> ({commit id: day}, {commit id: repo}, {language: bytes})"""
    days, where, langs = {}, {}, collections.Counter()
    repos = ask(REPOS, token)["user"]["repositories"]["nodes"]
    if not any(repo["isPrivate"] for repo in repos):
        sys.exit("This token can't see private repos, so the numbers would be too low. Nothing was changed.")
    for repo in repos:
        if repo["name"] not in NOT_LANGUAGES:
            for e in repo["languages"]["edges"]:
                langs[e["node"]["name"]] += e["size"]
        ref = repo["defaultBranchRef"]
        while ref and repo["name"] not in NOT_DAYS:
            h = ref["target"]["history"]
            for c in h["nodes"]:
                user = (c["author"]["user"] or {}).get("login")
                if user == LOGIN or (c["author"]["name"] or "").lower() in NAMES:
                    when = dt.datetime.fromisoformat(c["authoredDate"].replace("Z", "+00:00"))
                    days[c["oid"]] = when.astimezone(IST).date()
                    where[c["oid"]] = repo["name"]
            if not h["pageInfo"]["hasNextPage"]:
                break
            after = json.dumps(h["pageInfo"]["endCursor"])
            ref = ask(MORE % (LOGIN, repo["name"], HISTORY % after), token)["repository"]["defaultBranchRef"]
    return days, where, langs


def shares(langs, top=6):
    total = sum(langs.values())
    return [(name, 100 * size / total) for name, size in langs.most_common(top)]


THEMES = {"dark": dict(ink="#f0f6fc", soft="#9198a1", rule="#3d444d", commits="#2f9bff"),
          "light": dict(ink="#0a0d1f", soft="#59636e", rule="#d1d9e0", commits="#0084c7")}
FONT = "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"


def svg(height, body, width=1000):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}"><style>text{{{FONT}}}</style>\n{body}\n</svg>\n'


def luminance(color):
    channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in channels]
    return .2126 * r + .7152 * g + .0722 * b


def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + .05) / (lo + .05)


def stack_card(width, new_row, size, box, gap):
    """Every row fills the full width, and longer names get wider boxes."""
    color, out = dict(BOXES), []
    rows = [[n for n, _ in BOXES if n in re.findall(r"([\w.-]+) #", row)] for row in STACK.split(new_row)]
    for j, row in enumerate(rows):
        need = [len(name) * size * .58 + size for name in row]
        spare = (width - gap * (len(row) - 1) - sum(need)) / len(row)
        x, y = 0, j * (box + gap)
        for name, n in zip(row, need):
            w = n + spare
            ink = max(("#0a0d1f", "#ffffff"), key=lambda i: contrast(i, color[name]))
            out.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{box}" rx="6" fill="{color[name]}"/>'
                       f'<text x="{x + w / 2:.1f}" y="{y + box / 2 + size * .35:.1f}" font-size="{size}" font-weight="700" text-anchor="middle" fill="{ink}">{name}</text>')
            x += w + gap
    return svg(len(rows) * (box + gap) - gap, "\n".join(out), width)


def stats_card(days, where, today, c):
    per = collections.Counter(days.values())
    span = min(MAX_DAYS, (today - min(per)).days + 1)
    window = [today - dt.timedelta(days=span - 1 - i) for i in range(span)]
    counts = [per[d] for d in window]
    repos = len({where[o] for o, d in days.items() if d >= window[0]})
    top, base, step = max(counts), 440, 1000 / span
    peak = counts.index(top)
    out = [f'<text x="0" y="78" font-size="92" font-weight="800" letter-spacing="-3" fill="{c["ink"]}">{sum(counts)} commits</text>',
           f'<text x="2" y="132" font-size="33" fill="{c["ink"]}">on {sum(n > 0 for n in counts)} of the last {span} days, across {repos} repos</text>']
    for i, n in enumerate(counts):
        if n:
            h, w = 230 * n / top, step - 2
            r = min(4, w / 2, h)
            out.append(f'<path fill="{c["commits"]}" d="M{i * step:.1f} {base}v{r - h:.1f}q0 {-r:.1f} {r:.1f} {-r:.1f}h{w - 2 * r:.1f}q{r:.1f} 0 {r:.1f} {r:.1f}v{h - r:.1f}z"/>')
    x, side = (peak * step + step + 8, "start") if peak < span * .6 else (peak * step - 8, "end")
    out.append(f'<text x="{x:.0f}" y="{base - 208}" font-size="26" text-anchor="{side}" fill="{c["ink"]}">{top} on {window[peak].day} {window[peak]:%B}</text>')
    out.append(f'<path stroke="{c["rule"]}" stroke-width="2" d="M0 {base + 1}H1000"/>')
    for i, d in enumerate(window):
        if d.day == 1 and i * step < 930:
            out.append(f'<text x="{i * step:.0f}" y="{base + 38}" font-size="26" fill="{c["soft"]}">{d:%b}</text>')
    return svg(490, "\n".join(out))


def language_card(top, c):
    """One band cut on a slant. Every cut has the same slant, so widths still read as exact shares."""
    slant, tall, gap, color, out, x = 22, 64, 5, dict(BOXES), [], 0
    for i, (name, pct) in enumerate(top):
        fill, w = color.get(name, c["soft"]), (800 - slant) * pct / 100
        out.append(f'<path fill="{fill}" d="M{x + slant:.1f} 0H{x + slant + w - gap:.1f}L{x + w - gap:.1f} {tall}H{x:.1f}z"/>')
        x += w
        left, y = 272 * (i % 3), tall + 82 + 104 * (i // 3)
        out.append(f'<path fill="{fill}" d="M{left + 12} {y - 33}h12l-12 34h-12z"/>'
                   f'<text x="{left + 36}" y="{y}" font-size="46" font-weight="700" letter-spacing="-1.5" fill="{c["ink"]}">{pct:.0f}%</text>'
                   f'<text x="{left + 37}" y="{y + 34}" font-size="25" fill="{c["soft"]}">{name}</text>')
    return svg(tall + 82 + 104 * ((len(top) - 1) // 3) + 58, "\n".join(out), 800)


WIDE, PHONE = (1000, "|", 25, 50, 10), (500, "/", 18, 38, 7)


def selftest():
    assert shares(collections.Counter(C=3, Python=1)) == [("C", 75.0), ("Python", 25.0)]
    day = dt.date(2026, 1, 31)
    card = stats_card({"a": day, "b": day, "c": day - dt.timedelta(days=3)}, dict(a="x", b="x", c="y"), day, THEMES["dark"])
    assert "3 commits" in card and "on 2 of the last 4 days, across 2 repos" in card and "2 on 31 January" in card
    old = stats_card({"a": day - dt.timedelta(days=999), "b": day}, dict(a="x", b="y"), day, THEMES["dark"])
    assert ">1 commits" in old and f"of the last {MAX_DAYS} days, across 1 repos" in old
    assert len({color for _, color in BOXES}) == len(BOXES), "two boxes share a colour"
    for name, color in BOXES:
        assert max(contrast(color, "#0a0d1f"), contrast(color, "#ffffff")) >= 4.5, f"{name} is hard to read"
    for layout in WIDE, PHONE:
        assert stack_card(*layout).count("<rect") == len(BOXES)
    print("ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    token = os.environ.get("GH_TOKEN") or subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    days, where, langs = fetch(token)
    here, today = pathlib.Path(__file__).parent, dt.datetime.now(IST).date()
    (here / "stack.svg").write_text(stack_card(*WIDE), encoding="utf-8")
    (here / "stack-phone.svg").write_text(stack_card(*PHONE), encoding="utf-8")
    for theme, c in THEMES.items():
        (here / f"stats-{theme}.svg").write_text(stats_card(days, where, today, c), encoding="utf-8")
        (here / f"languages-{theme}.svg").write_text(language_card(shares(langs), c), encoding="utf-8")
    print(len(days), "commits;", ", ".join(f"{n} {p:.1f}%" for n, p in shares(langs, 8)))
