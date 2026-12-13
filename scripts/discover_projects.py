#!/usr/bin/env python3
"""List opted-in PUBLIC repositories in README.md between the PROJECTS markers.

A repository appears only if ALL of these hold:
  * it is public, owned by the profile user, not a fork, not archived;
  * it carries the topic `showcase` (explicit opt-in);
  * it is not the profile repository itself.
The GitHub REST endpoint used (/users/{user}/repos) returns public repositories
only, and the script re-checks `private` anyway. Private repositories are never
read, listed or mentioned.

Usage:  python scripts/discover_projects.py   (GITHUB_TOKEN optional, avoids rate limits)
Exit 0 always on success; README is rewritten only if the block changed.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
USER = os.environ.get("PROFILE_USER", "anselhyan")
TOPIC = "showcase"
START, END = "<!-- PROJECTS:START -->", "<!-- PROJECTS:END -->"


def fetch_repos() -> list[dict]:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-project-discovery"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    url = f"https://api.github.com/users/{USER}/repos?type=owner&sort=pushed&per_page=100"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def md_escape(s: str) -> str:
    return re.sub(r"([\\`*_{}\[\]<>|])", r"\\\1", s)


def render(repos: list[dict]) -> str:
    picks = [
        r for r in repos
        if not r.get("private") and r.get("visibility", "public") == "public"
        and not r.get("fork") and not r.get("archived")
        and TOPIC in (r.get("topics") or [])
        and r["name"].lower() != USER.lower()
    ]
    if not picks:
        return "<sub>More public projects will appear here as they ship.</sub>"
    lines = ["| Project | What it is | Built with |", "| --- | --- | --- |"]
    for r in picks:
        desc = md_escape(r.get("description") or "—")
        lang = md_escape(r.get("language") or "—")
        link = f'[**{md_escape(r["name"])}**]({r["html_url"]})'
        if r.get("homepage"):
            link += f' · [live ↗]({r["homepage"]})'
        lines.append(f"| {link} | {desc} | {lang} |")
    return "\n".join(lines)


def main() -> None:
    text = README.read_text(encoding="utf-8")
    if START not in text or END not in text:
        raise SystemExit("PROJECTS markers missing from README.md")
    block = f"{START}\n{render(fetch_repos())}\n{END}"
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, text, flags=re.S)
    if new != text:
        README.write_text(new, encoding="utf-8", newline="\n")
        print("README project list updated")
    else:
        print("README project list unchanged")


if __name__ == "__main__":
    main()
