#!/usr/bin/env python3
"""Render a self-hosted GitHub activity card (dark + light SVG).

Usage:  GITHUB_TOKEN=... python scripts/build_stats.py <output-dir>

Reads only what GitHub already shows on the public profile:
  * the contribution calendar (daily totals; GitHub folds private work in as
    anonymous counts only if the owner enabled that on their profile),
  * the number of public repositories and the account creation date.
No repository names, descriptions, commits or branches are fetched or written.
Exits non-zero on any API error so the workflow fails loudly and the previous
card stays in place.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_assets import THEMES, Fonts, card_bg, svg, text  # noqa: E402

QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    repositories(privacy: PUBLIC, ownerAffiliations: OWNER, isFork: false) { totalCount }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalPullRequestReviewContributions
      totalRepositoryContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def fetch(login: str, token: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-stats-card"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if payload.get("errors") or not payload.get("data", {}).get("user"):
        raise SystemExit(f"GraphQL error: {payload.get('errors')}")
    return payload["data"]["user"]


MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def _months(days: list[dict]) -> list[tuple[str, int]]:
    agg: dict[str, int] = {}
    for d in days:
        agg[d["date"][:7]] = agg.get(d["date"][:7], 0) + d["contributionCount"]
    keys = sorted(agg)[-12:]
    return [(MONTHS[int(k[5:7]) - 1], agg[k]) for k in keys]


def _weekdays(days: list[dict]) -> list[int]:
    out = [0] * 7  # Mon..Sun
    for d in days:
        out[date.fromisoformat(d["date"]).weekday()] += d["contributionCount"]
    return out


def _mix(cc: dict) -> list[tuple[str, int]]:
    return [
        ("Commits", cc["totalCommitContributions"]),
        ("Pull requests", cc["totalPullRequestContributions"]),
        ("Issues", cc["totalIssueContributions"]),
        ("Reviews", cc["totalPullRequestReviewContributions"]),
        ("New repos", cc["totalRepositoryContributions"]),
        ("Private work", cc["restrictedContributionsCount"]),
    ]


def summarize(user: dict) -> dict:
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    days.sort(key=lambda d: d["date"])
    today = datetime.now(timezone.utc).date()
    days = [d for d in days if date.fromisoformat(d["date"]) <= today]
    counts = [d["contributionCount"] for d in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    current = 0
    # today may still be empty; a streak counts if it reached yesterday
    idx = len(counts) - 1
    if idx >= 0 and counts[idx] == 0:
        idx -= 1
    while idx >= 0 and counts[idx]:
        current += 1
        idx -= 1
    weeks = []
    for i in range(0, len(counts), 7):
        weeks.append(sum(counts[i:i + 7]))
    return dict(
        total=cal["totalContributions"],
        active=sum(1 for c in counts if c),
        current=current,
        longest=longest,
        repos=user["repositories"]["totalCount"],
        since=user["createdAt"][:4],
        weeks=weeks[-26:],
        months=_months(days),
        weekdays=_weekdays(days),
        mix=_mix(user["contributionsCollection"]),
        updated=today.isoformat(),
    )


def _smooth(pts: list[tuple[float, float]], lo: float = -1e9, hi: float = 1e9) -> str:
    """Catmull-Rom spline through the points, as cubic Bezier segments."""
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        c1 = (c1[0], min(max(c1[1], lo), hi))  # keep the curve inside the plot (no dip below zero)
        c2 = (c2[0], min(max(c2[1], lo), hi))
        d += f" C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}"
    return d


def card(t: dict, s: dict) -> str:
    fn = Fonts()
    w, h = 900, 640
    body = card_bg(t, w, h, "st")
    # --- row 1: headline numbers
    tiles = [
        (f'{s["total"]:,}', "contributions"),
        (str(s["active"]), "active days"),
        (str(s["current"]), "current streak"),
        (str(s["longest"]), "best streak"),
        (str(s["repos"]), "public repos"),
    ]
    tw = (w - 96) / len(tiles)
    for i, (v, label) in enumerate(tiles):
        x = 48 + i * tw
        if i:
            body += f'<path d="M{x:.0f} 46 V108" stroke="{t["line"]}"/>'
        body += text(fn, x + tw / 2, 86, v, "display", 600, 34, t["text"], anchor="middle")
        body += text(fn, x + tw / 2, 110, label.upper(), "text", 600, 10.5, t["muted"], spacing=1.8, anchor="middle")
    body += f'<path d="M48 134 H{w-48}" stroke="{t["line"]}"/>'

    # --- row 2: monthly area chart
    months = s["months"] or [("", 0)]
    body += text(fn, 48, 168, "CONTRIBUTION ACTIVITY  ·  LAST 12 MONTHS", "text", 600, 11, t["accent"], spacing=2.2)
    x0, x1, y0, y1 = 64, w - 64, 196, 330
    peak = max(v for _, v in months) or 1
    step = (x1 - x0) / max(len(months) - 1, 1)
    pts = [(x0 + i * step, y1 - (y1 - y0) * v / peak) for i, (_, v) in enumerate(months)]
    for gy in (y0, (y0 + y1) / 2, y1):
        body += f'<path d="M{x0} {gy:.0f} H{x1}" stroke="{t["line"]}" stroke-dasharray="{"0" if gy == y1 else "2 6"}"/>'
    body += text(fn, x0 - 8, y0 + 4, str(peak), "text", 500, 10, t["dim"], anchor="end")
    line = _smooth(pts, y0, y1)
    body += (
        f'<defs><linearGradient id="area" x1="0" y1="{y0}" x2="0" y2="{y1}" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{t["purple"]}" stop-opacity=".34"/><stop offset="1" stop-color="{t["purple"]}" stop-opacity="0"/>'
        f'</linearGradient><linearGradient id="ln" x1="{x0}" x2="{x1}" y1="0" y2="0" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{t["red"]}"/><stop offset="1" stop-color="{t["accent2"]}"/></linearGradient></defs>'
        f'<path d="{line} L{x1} {y1} L{x0} {y1} Z" fill="url(#area)"/>'
        f'<path class="draw" d="{line}" fill="none" stroke="url(#ln)" stroke-width="2.4" stroke-linejoin="round" pathLength="1"/>'
    )
    for (px_, py_), (m, v) in zip(pts, months):
        body += f'<circle cx="{px_:.1f}" cy="{py_:.1f}" r="{3.2 if v else 2.2}" fill="{t["bg0"]}" stroke="{t["accent2"] if v else t["dim"]}" stroke-width="1.6"/>'
        body += text(fn, px_, y1 + 22, m.upper(), "text", 600, 9.5, t["dim"], spacing=1.2, anchor="middle")
    body += f'<path d="M48 376 H{w-48}" stroke="{t["line"]}"/>'

    # --- row 3 left: weekday bars
    body += text(fn, 48, 410, "MOST ACTIVE DAYS", "text", 600, 11, t["accent"], spacing=2.2)
    body += (f'<defs><linearGradient id="bar" x1="0" y1="1" x2="0" y2="0">'
             f'<stop offset="0" stop-color="{t["red"]}"/><stop offset="1" stop-color="{t["accent2"]}"/></linearGradient></defs>')
    wd = s["weekdays"]
    wpeak = max(wd) or 1
    bx, by, bh_max, bw = 64, 580, 120, 34
    for i, (lbl, v) in enumerate(zip("MON TUE WED THU FRI SAT SUN".split(), wd)):
        x = bx + i * (bw + 14)
        hh = 4 if v == 0 else 10 + (bh_max - 10) * v / wpeak
        top = v == wpeak and v > 0
        body += (f'<rect x="{x}" y="{by-hh:.1f}" width="{bw}" height="{hh:.1f}" rx="5" '
                 f'fill="{"url(#bar)" if top else t["line2"]}" fill-opacity="{1 if top else .85}"/>')
        body += text(fn, x + bw / 2, by + 20, lbl, "text", 600, 9.5, t["accent"] if top else t["dim"], spacing=1, anchor="middle")
    body += f'<path d="M{w/2+8:.0f} 400 V610" stroke="{t["line"]}"/>'

    # --- row 3 right: contribution mix donut
    rx0 = w / 2 + 40
    body += text(fn, rx0, 410, "CONTRIBUTION MIX", "text", 600, 11, t["accent"], spacing=2.2)
    mix = [(k, v) for k, v in s["mix"] if v > 0]
    total = sum(v for _, v in mix)
    pal = [t["red"], t["accent"], t["purple"], t["plum"], t["ok"], t["muted"]]
    ccx, ccy, r = rx0 + 78, 510, 62
    circ = 2 * 3.14159265 * r
    body += f'<circle cx="{ccx}" cy="{ccy}" r="{r}" fill="none" stroke="{t["line"]}" stroke-width="16"/>'
    off = 0.0
    for i, (k, v) in enumerate(mix):
        seg = circ * v / total
        body += (f'<circle cx="{ccx}" cy="{ccy}" r="{r}" fill="none" stroke="{pal[i % len(pal)]}" stroke-width="16" '
                 f'stroke-dasharray="{max(seg - 2, 0.1):.2f} {circ:.2f}" stroke-dashoffset="{-off:.2f}" '
                 f'transform="rotate(-90 {ccx} {ccy})"/>')
        off += seg
    body += text(fn, ccx, ccy + 8, str(total), "display", 600, 24, t["text"], anchor="middle")
    ly = 470
    for i, (k, v) in enumerate(mix or [("No public activity yet", 0)]):
        body += f'<rect x="{ccx + 96}" y="{ly + i*26 - 9}" width="10" height="10" rx="2" fill="{pal[i % len(pal)]}"/>'
        body += text(fn, ccx + 114, ly + i * 26, k, "text", 500, 12.5, t["text"])
        body += text(fn, w - 56, ly + i * 26, str(v) if mix else "", "text", 600, 12.5, t["muted"], anchor="end")
    body += text(fn, w - 48, h - 22, f'ON GITHUB SINCE {s["since"]}  ·  UPDATED {s["updated"]}', "text", 500, 9.5,
                 t["dim"], spacing=1.4, anchor="end")
    title = (f'GitHub activity: {s["total"]} contributions in the last 12 months, {s["active"]} active days, '
             f'current streak {s["current"]}, best streak {s["longest"]}, {s["repos"]} public repositories')
    style = (".draw{stroke-dasharray:1;stroke-dashoffset:1;animation:dr 2.4s cubic-bezier(.4,0,.2,1) .3s forwards}"
             "@keyframes dr{to{stroke-dashoffset:0}}"
             "@media (prefers-reduced-motion:reduce){.draw{stroke-dashoffset:0}}")
    return svg(w, h, title, body, fn, style)


def main() -> None:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("GITHUB_TOKEN is not set")
    login = os.environ.get("PROFILE_USER", "anselhyan")
    s = summarize(fetch(login, token))
    out.mkdir(parents=True, exist_ok=True)
    for name, t in THEMES.items():
        (out / f"stats-{name}.svg").write_text(card(t, s), encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in s.items() if k != "weeks"}))


if __name__ == "__main__":
    main()
