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
        updated=today.isoformat(),
    )


def card(t: dict, s: dict) -> str:
    fn = Fonts()
    w, h = 900, 256
    body = card_bg(t, w, h, "st")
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
            body += f'<path d="M{x:.0f} 50 V112" stroke="{t["line"]}"/>'
        body += text(fn, x + tw / 2, 88, v, "display", 600, 34, t["text"], anchor="middle")
        body += text(fn, x + tw / 2, 112, label.upper(), "text", 600, 10.5, t["muted"], spacing=1.8, anchor="middle")
    weeks = s["weeks"] or [0]
    peak = max(weeks) or 1
    bx0, bx1, by = 48, w - 48, 214
    bw = (bx1 - bx0) / len(weeks)
    body += text(fn, 48, 148, "LAST 12 MONTHS  ·  WEEKLY, LAST 26 WEEKS", "text", 600, 10.5, t["accent"], spacing=2.2)
    body += text(fn, w - 48, 148, f'ON GITHUB SINCE {s["since"]}  ·  UPDATED {s["updated"]}', "text", 500, 10.5,
                 t["dim"], spacing=1.4, anchor="end")
    body += f'<path d="M{bx0} {by} H{bx1}" stroke="{t["line2"]}"/>'
    for i, v in enumerate(weeks):
        bh = 3 if v == 0 else 6 + 44 * v / peak
        body += (
            f'<rect x="{bx0 + i*bw + 3:.1f}" y="{by - bh:.1f}" width="{bw - 6:.1f}" height="{bh:.1f}" rx="1.5" '
            f'fill="{t["accent"] if v else t["line2"]}" fill-opacity="{0.4 + 0.6 * v / peak if v else 1:.2f}"/>'
        )
    title = (f'GitHub activity: {s["total"]} contributions in the last 12 months, {s["active"]} active days, '
             f'current streak {s["current"]}, best streak {s["longest"]}, {s["repos"]} public repositories')
    return svg(w, h, title, body, fn)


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
