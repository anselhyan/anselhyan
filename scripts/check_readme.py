#!/usr/bin/env python3
"""Offline quality gate for the profile README.

Checks:
  1. every local src/srcset/href in README.md points at a file that exists;
  2. every SVG under assets/ is well-formed XML, has a <title>, and loads no
     external resources (GitHub's image proxy would block them anyway);
  3. remote images only come from this repository's own raw output branch;
  4. no obvious secrets or private contact data slipped into tracked text files.
Exit code 1 with a list of problems if anything fails.
"""
from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
problems: list[str] = []

readme = (ROOT / "README.md").read_text(encoding="utf-8")

# 1 + 3: references
refs = re.findall(r'(?:src|srcset|href)="([^"]+)"', readme) + re.findall(r"\]\(([^)\s]+)\)", readme)
ALLOWED_REMOTE_IMG = "https://raw.githubusercontent.com/anselhyan/anselhyan/output/"
for ref in refs:
    if ref.startswith(("http://", "https://", "mailto:", "#")):
        continue
    if not (ROOT / ref).is_file():
        problems.append(f"README: missing local file {ref}")
for img in re.findall(r'(?:src|srcset)="(https?://[^"]+)"', readme):
    if not img.startswith(ALLOWED_REMOTE_IMG):
        problems.append(f"README: remote image outside own output branch: {img}")

# 2: SVG sanity
for svg in sorted((ROOT / "assets").rglob("*.svg")):
    rel = svg.relative_to(ROOT)
    raw = svg.read_text(encoding="utf-8")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        problems.append(f"{rel}: invalid XML ({exc})")
        continue
    if root.find("{http://www.w3.org/2000/svg}title") is None:
        problems.append(f"{rel}: missing <title>")
    if re.search(r'(?:href|src)="https?://|@import|url\(\s*["\']?https?://|<script', raw):
        problems.append(f"{rel}: references external resources or scripts")
    if svg.stat().st_size > 300_000:
        problems.append(f"{rel}: larger than 300 KB")

# 4: leak patterns in tracked text
LEAK = [
    (r"gh[pousr]_[A-Za-z0-9]{20,}", "GitHub token"),
    (r"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}", "JWT / Supabase key"),
    (r"sk_(?:live|test)_[A-Za-z0-9]{10,}", "API secret key"),
    (r"[A-Za-z0-9._%+-]+@gmail\.com", "personal email address"),
    (r"(?:\+62|\b08)\d{8,12}\b", "phone number"),
    (r"aiichiro-web", "private repository name"),
]
for f in ROOT.rglob("*"):
    if not f.is_file() or ".git" in f.parts or ".qa" in f.parts or f.suffix not in {".md", ".svg", ".json", ".yml", ".yaml", ".py", ".txt"}:
        continue
    if f.name == "check_readme.py":
        continue
    txt = f.read_text(encoding="utf-8", errors="ignore")
    for pat, what in LEAK:
        if re.search(pat, txt):
            problems.append(f"{f.relative_to(ROOT)}: possible {what}")

if problems:
    print("\n".join(f"FAIL {p}" for p in problems))
    sys.exit(1)
print(f"OK README references, {len(list((ROOT / 'assets').rglob('*.svg')))} SVGs and leak patterns OK")
