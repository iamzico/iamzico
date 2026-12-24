#!/usr/bin/env python3
"""Write the SIGNAL panel for github.com/iamzico.

Reads the public contribution calendar, then draws it as a dot matrix in the
same language as the AFTER HOURS scene: every mark is a circle. Two files come
out, activity-dots.svg (dark) and activity-dots-light.svg, so the README can
pick one with <picture>.

Run by .github/workflows/activity.yml, once a day.
"""
import os
import re
import sys
import urllib.request
from datetime import date, datetime

USER = "iamzico"
HERE = os.path.dirname(os.path.abspath(__file__))

DARK = dict(
    label="#8fa8d4", big="#f2f7ff", sub="#5d729e",
    dot=["#1a2338", "#1b2740", "#2c4370", "#7f9bd0", "#ffcf8a"],
    rule="#1b2740",
)
LIGHT = dict(
    label="#6b5a58", big="#1f171c", sub="#8d7767",
    dot=["#e9e2d6", "#d3c8b6", "#b3a086", "#7d6a52", "#c9803a"],
    rule="#d3c8b6",
)

W, H = 830, 196
PAD = 14
GRID_X, GRID_Y = 252, 62
CELL = 9.4
R = 3.15


def fetch():
    path = os.environ.get("CONTRIB_HTML")
    if path:
        return open(path, encoding="utf-8", errors="ignore").read()
    req = urllib.request.Request(
        "https://github.com/users/%s/contributions" % USER,
        headers={"User-Agent": "Mozilla/5.0 (profile-panel)"},
    )
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")


def parse(html):
    """[(date, level, count)] from the calendar cells."""
    # pair each cell with the tooltip text that follows it, in document order
    order = list(re.finditer(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*?data-level="(\d)"|(\d+) contributions? on', html))
    cur = None
    out = {}
    for m in order:
        if m.group(1):
            cur = m.group(1)
            out[cur] = (int(m.group(2)), 0)
        elif cur:
            lvl, _ = out[cur]
            out[cur] = (lvl, int(m.group(3)))
    days = [(d, lvl, c) for d, (lvl, c) in out.items()]
    seen, clean = set(), []
    for d, lvl, c in sorted(days):
        if d in seen:
            continue
        seen.add(d)
        clean.append((d, lvl, c or 0))
    return clean


def streaks(days):
    best = cur = 0
    run = 0
    for d, _, c in days:
        if c > 0:
            run += 1
            best = max(best, run)
        else:
            run = 0
    for d, _, c in reversed(days):
        if c > 0:
            cur += 1
        else:
            break
    return cur, best


def build(days, pal, out_path):
    total = sum(c for _, _, c in days)
    cur, best = streaks(days)
    peak = max([c for _, _, c in days] or [0])
    # weeks as columns, Sunday first
    cols = [days[i:i + 7] for i in range(0, len(days), 7)]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img">' % (W, H, W, H),
        "<title>SIGNAL - %d contributions in the last year</title>" % total,
        "<desc>Every mark is a circle placed by a script from the public contribution calendar. Regenerated daily by a GitHub Action.</desc>" % (),
        '<g font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace">',
        '<text x="%d" y="26" font-size="12.5" letter-spacing="4.6" fill="%s">SIGNAL</text>' % (PAD, pal["label"]),
        '<text x="%d" y="92" font-size="58" fill="%s" font-weight="600">%d</text>' % (PAD, pal["big"], total),
        '<text x="%d" y="114" font-size="11.5" letter-spacing="2.6" fill="%s">CONTRIBUTIONS / 12 MONTHS</text>' % (PAD, pal["sub"]),
        '<text x="%d" y="150" font-size="12" fill="%s">streak now %d</text>' % (PAD, pal["sub"], cur),
        '<text x="%d" y="168" font-size="12" fill="%s">longest %d &#183; best day %d</text>' % (PAD, pal["sub"], best, peak),
        '<line x1="%d" y1="40" x2="%d" y2="40" stroke="%s" stroke-width="1"/>' % (GRID_X, int(GRID_X + 52 * CELL + R), pal["rule"]),
        '<text x="%d" y="30" font-size="11" letter-spacing="2.4" fill="%s">THE LAST 53 WEEKS</text>' % (GRID_X, pal["sub"]),
    ]
    for ci, col in enumerate(cols):
        for ri, (d, lvl, c) in enumerate(col):
            cx = GRID_X + ci * CELL
            cy = GRID_Y + ri * CELL
            lv = max(0, min(4, lvl))
            r = 2.05 if lv == 0 else R
            parts.append('<circle cx="%.1f" cy="%.1f" r="%.2f" fill="%s"/>' % (cx, cy, r, pal["dot"][lv]))
    parts.append("</g></svg>")
    open(out_path, "w", encoding="utf-8").write("\n".join(parts) + "\n")
    return total, cur, best, len(cols)


def main():
    days = parse(fetch())
    if len(days) < 300:
        sys.exit("calendar parse failed: %d days" % len(days))
    t, cur, best, cols = build(days, DARK, os.path.join(HERE, "activity-dots.svg"))
    build(days, LIGHT, os.path.join(HERE, "activity-dots-light.svg"))
    print("days=%d cols=%d total=%d streak=%d longest=%d" % (len(days), cols, t, cur, best))


if __name__ == "__main__":
    main()
