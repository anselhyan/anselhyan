#!/usr/bin/env python3
"""Generate the profile's themed SVG assets from data/profile.json.

Usage:  python scripts/build_assets.py
Output: assets/generated/*.svg  (one dark + one light file per themed asset)

Only the Python standard library is used. Every asset is a self-contained SVG:
no external fonts, images or scripts, so GitHub's image proxy renders it as-is.
The hand-drawn banner lives in assets/banner.svg and is not generated here.
"""
from __future__ import annotations

import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "generated"

SANS = "'Segoe UI',Inter,system-ui,-apple-system,'Helvetica Neue',Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'Cascadia Mono',Consolas,'Liberation Mono',Menlo,monospace"

THEMES = {
    "dark": dict(bg0="#0a0e13", bg1="#111821", line="#1f2a36", line2="#2a3846", text="#e6edf3",
                 muted="#8b98a5", dim="#4f6273", accent="#5eead4", accent2="#7aa2c4",
                 chip="#121b25", chipline="#24313f", ok="#2ea043", glow=".22"),
    "light": dict(bg0="#ffffff", bg1="#f3f6f9", line="#d0d7de", line2="#c3ccd5", text="#1f2328",
                  muted="#57606a", dim="#8c959f", accent="#0f766e", accent2="#3b5b7a",
                  chip="#f6f8fa", chipline="#d0d7de", ok="#1a7f37", glow=".10"),
}

BASE_STYLE = (
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
)


def e(s: str) -> str:
    return escape(s, quote=True)


def text_w(s: str, size: float, mono: bool = False, bold: bool = False) -> float:
    """Rough rendered width; deliberately generous so text never overflows."""
    k = 0.61 if mono else (0.60 if bold else 0.53)
    return len(s) * size * k


def svg(w: int, h: int, title: str, body: str, style: str = "") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{e(title)}"><title>{e(title)}</title>'
        f"<style>{style}{BASE_STYLE}</style>{body}</svg>\n"
    )


def card_bg(t: dict, w: int, h: int, uid: str) -> str:
    return (
        f'<defs><linearGradient id="g{uid}" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{t["bg0"]}"/><stop offset="1" stop-color="{t["bg1"]}"/></linearGradient>'
        f'<radialGradient id="r{uid}" cx="{w*0.85:.0f}" cy="0" r="{w*0.6:.0f}" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{t["accent"]}" stop-opacity="{t["glow"]}"/>'
        f'<stop offset="1" stop-color="{t["accent"]}" stop-opacity="0"/></radialGradient></defs>'
        f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="14" fill="url(#g{uid})" stroke="{t["line"]}"/>'
        f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="14" fill="url(#r{uid})"/>'
        f'<path d="M18 34 V18 H34 M{w-34} {h-18} H{w-18} V{h-34}" fill="none" stroke="{t["accent"]}" '
        f'stroke-opacity=".6" stroke-width="1.5"/>'
    )


def chip(t: dict, x: float, y: float, label: str, size: float = 15, mono: bool = False,
         dot: str | None = None, pad: float = 14) -> tuple[str, float]:
    w = text_w(label, size, mono) + pad * 2 + (14 if dot else 0)
    h = size * 2.05
    fam = MONO if mono else SANS
    tx = x + pad + (14 if dot else 0)
    out = (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" '
        f'fill="{t["chip"]}" stroke="{t["chipline"]}"/>'
    )
    if dot:
        out += f'<circle cx="{x+pad+3:.1f}" cy="{y+h/2:.1f}" r="4" fill="{dot}"/>'
    out += (
        f'<text x="{tx:.1f}" y="{y+h/2+size*0.35:.1f}" font-family="{fam}" font-size="{size}" '
        f'fill="{t["text"]}">{e(label)}</text>'
    )
    return out, w


# --------------------------------------------------------------------------- headers
def header(t: dict, sec: dict) -> str:
    w, h = 900, 64
    title = sec["title"].upper()
    tw = text_w(title, 26, bold=True) + len(title) * 5
    x0 = 92
    line_start = x0 + tw + 22
    tag = f'SECTION.{sec["tag"]}'
    tag_w = text_w(tag, 11, mono=True) + len(tag) * 2
    body = (
        f'<text x="0" y="41" font-family="{MONO}" font-size="16" fill="{t["accent"]}" letter-spacing="1">// {e(sec["code"])}</text>'
        f'<text x="{x0}" y="42" font-family="{SANS}" font-size="26" font-weight="700" letter-spacing="5" fill="{t["text"]}">{e(title)}</text>'
        f'<path d="M{line_start:.0f} 33 H{w-tag_w-30:.0f}" stroke="{t["line2"]}" stroke-width="1.2"/>'
        f'<path d="M{line_start:.0f} 33 h46" stroke="{t["accent"]}" stroke-width="2.4"/>'
        f'<rect x="{w-tag_w-22:.0f}" y="29" width="8" height="8" transform="rotate(45 {w-tag_w-18:.0f} 33)" fill="none" stroke="{t["accent"]}"/>'
        f'<text x="{w}" y="37" text-anchor="end" font-family="{MONO}" font-size="11" letter-spacing="2" fill="{t["dim"]}">{e(tag)}</text>'
    )
    return svg(w, h, sec["title"], body)


# --------------------------------------------------------------------------- typing
def typing(t: dict, lines: list[str]) -> str:
    w, h = 900, 64
    size, cw = 24, 14.4  # fixed advance per character via textLength
    x0, y = 46, 41
    type_s, hold_s, erase_s, gap_s = 0.065, 2.6, 0.022, 0.5
    # Build a global timeline of (time, line index, visible chars).
    frames: list[tuple[float, int, int]] = []
    tcur = 0.0
    for i, ln in enumerate(lines):
        n = len(ln)
        for c in range(n + 1):
            frames.append((tcur, i, c))
            tcur += type_s
        tcur += hold_s
        for c in range(n - 1, -1, -1):
            frames.append((tcur, i, c))
            tcur += erase_s
        tcur += gap_s
    total = tcur
    clips, texts = [], []
    for i, ln in enumerate(lines):
        kt, vals = [0.0], [0]
        for (ft, fi, fc) in frames:
            kt.append(ft / total)
            vals.append(fc * cw if fi == i else 0)
        kt.append(1.0)
        vals.append(0)
        kt_s = ";".join(f"{k:.5f}" for k in kt)
        val_s = ";".join(f"{v:.1f}" for v in vals)
        clips.append(
            f'<clipPath id="c{i}"><rect x="{x0}" y="10" height="44" width="0">'
            f'<animate attributeName="width" dur="{total:.2f}s" repeatCount="indefinite" calcMode="discrete" '
            f'keyTimes="{kt_s}" values="{val_s}"/></rect></clipPath>'
        )
        texts.append(
            f'<text clip-path="url(#c{i})" x="{x0}" y="{y}" font-family="{MONO}" font-size="{size}" '
            f'textLength="{len(ln)*cw:.1f}" lengthAdjust="spacing" fill="{t["text"]}">{e(ln)}</text>'
        )
    kt = [0.0] + [f[0] / total for f in frames] + [1.0]
    xs = [x0] + [x0 + f[2] * cw for f in frames] + [x0]
    cursor = (
        f'<g class="blink"><rect y="16" width="12" height="32" fill="{t["accent"]}" x="{x0}">'
        f'<animate attributeName="x" dur="{total:.2f}s" repeatCount="indefinite" calcMode="discrete" '
        f'keyTimes="{";".join(f"{k:.5f}" for k in kt)}" values="{";".join(f"{v:.1f}" for v in xs)}"/></rect></g>'
    )
    body = (
        f'<defs>{"".join(clips)}</defs>'
        f'<text x="8" y="{y}" font-family="{MONO}" font-size="{size}" font-weight="700" fill="{t["accent"]}">›</text>'
        + "".join(texts) + cursor
    )
    style = ".blink{animation:b 1.05s steps(1) infinite}@keyframes b{50%{opacity:0}}"
    return svg(w, h, " / ".join(lines), body, style)


# --------------------------------------------------------------------------- journey
def journey(t: dict, steps: list[dict]) -> str:
    w, h = 900, 176
    n = len(steps)
    left, right = 96, w - 96
    gap = (right - left) / (n - 1)
    y = 78
    body = card_bg(t, w, h, "j")
    body += f'<path d="M{left} {y} H{right}" stroke="{t["line2"]}" stroke-width="2"/>'
    body += (
        f'<path class="flow" d="M{left} {y} H{right}" stroke="{t["accent"]}" stroke-width="2" '
        f'stroke-dasharray="40 {right-left}" stroke-linecap="round"/>'
    )
    for i, s in enumerate(steps):
        x = left + i * gap
        now = s.get("now")
        body += f'<text x="{x:.0f}" y="{y-24}" text-anchor="middle" font-family="{MONO}" font-size="13" letter-spacing="1.5" fill="{t["dim"]}">{e(s["code"])}</text>'
        if now:
            body += f'<circle class="halo" cx="{x:.0f}" cy="{y}" r="16" fill="{t["accent"]}" fill-opacity=".18"/>'
        body += (
            f'<rect x="{x-8:.0f}" y="{y-8}" width="16" height="16" transform="rotate(45 {x:.0f} {y})" '
            f'fill="{t["accent"] if now else t["bg1"]}" stroke="{t["accent"]}" stroke-width="2"/>'
        )
        body += (
            f'<text x="{x:.0f}" y="{y+42}" text-anchor="middle" font-family="{SANS}" font-size="22" '
            f'font-weight="700" fill="{t["text"]}">{e(s["title"])}</text>'
            f'<text x="{x:.0f}" y="{y+66}" text-anchor="middle" font-family="{SANS}" font-size="14" '
            f'fill="{t["muted"]}">{e(s["note"])}</text>'
        )
        if now:
            body += (
                f'<text x="{x+22:.0f}" y="{y-22}" font-family="{MONO}" font-size="11" letter-spacing="1.5" '
                f'fill="{t["accent"]}">NOW</text>'
            )
    style = (
        f".flow{{animation:f 7s linear infinite}}@keyframes f{{from{{stroke-dashoffset:40}}to{{stroke-dashoffset:-{right-left}}}}}"
        ".halo{animation:p 3s ease-in-out infinite}@keyframes p{50%{opacity:.35}}"
    )
    return svg(w, h, "Journey: " + " → ".join(s["title"] for s in steps), body, style)


# --------------------------------------------------------------------------- projects
def ui_mock(t: dict, x: float, y: float, w: float, h: float) -> str:
    """Abstract, data-free interface sketch. Contains no real content."""
    o = (
        f'<g transform="translate({x} {y})">'
        f'<rect width="{w}" height="{h}" rx="10" fill="{t["bg0"]}" stroke="{t["line2"]}"/>'
        f'<path d="M0 28 H{w}" stroke="{t["line"]}"/>'
    )
    for i, c in enumerate(["#e05d5d", "#d4a72c", t["ok"]]):
        o += f'<circle cx="{16+i*14}" cy="14" r="4" fill="{c}" fill-opacity=".8"/>'
    o += f'<rect x="{w/2-60}" y="8" width="120" height="12" rx="6" fill="{t["chip"]}" stroke="{t["chipline"]}"/>'
    # sidebar
    o += f'<rect x="10" y="40" width="54" height="{h-50}" rx="6" fill="{t["chip"]}"/>'
    for i in range(5):
        o += f'<rect x="20" y="{54+i*24}" width="{34 if i else 24}" height="8" rx="4" fill="{t["accent"] if i==1 else t["line2"]}" fill-opacity="{1 if i==1 else .9}"/>'
    # columns
    cols = ["QUEUE", "ACTIVE", "DONE"]
    cx0, cwid = 76, (w - 86 - 20) / 3
    for ci, name in enumerate(cols):
        cx = cx0 + ci * (cwid + 10)
        o += f'<text x="{cx+2:.0f}" y="54" font-family="{MONO}" font-size="9" letter-spacing="1.5" fill="{t["dim"]}">{name}</text>'
        for k in range(3 - (ci == 2)):
            cy = 64 + k * 40
            cls = ' class="card"' if (ci == 1 and k == 0) else ""
            o += f'<g{cls}><rect x="{cx:.0f}" y="{cy}" width="{cwid:.0f}" height="32" rx="5" fill="{t["bg1"]}" stroke="{t["line2"]}"/>'
            o += f'<rect x="{cx+8:.0f}" y="{cy+9}" width="{cwid*0.55:.0f}" height="6" rx="3" fill="{t["line2"]}"/>'
            o += f'<rect x="{cx+8:.0f}" y="{cy+20}" width="{cwid*0.3:.0f}" height="5" rx="2.5" fill="{t["accent"] if ci==1 else t["accent2"]}" fill-opacity=".7"/></g>'
    # sparkline
    sy = h - 34
    pts = [0, 6, 4, 10, 8, 14, 12, 18, 16, 22]
    sw = w - 86 - 20
    step = sw / (len(pts) - 1)
    path = " ".join(f"{'M' if i==0 else 'L'}{76+i*step:.0f} {sy+12-p:.0f}" for i, p in enumerate(pts))
    o += f'<path d="{path}" fill="none" stroke="{t["accent"]}" stroke-width="2" stroke-linejoin="round"/>'
    o += "</g>"
    return o


def project_card(t: dict, p: dict) -> str:
    featured = p.get("featured")
    w, h = (900, 364) if featured else (900, 190)
    body = card_bg(t, w, h, "p")
    x = 44
    body += f'<text x="{x}" y="58" font-family="{MONO}" font-size="13" letter-spacing="2.5" fill="{t["accent"]}">{e(p["label"])}</text>'
    tsize = 38 if featured else 32
    body += f'<text x="{x}" y="{58+tsize+12}" font-family="{SANS}" font-size="{tsize}" font-weight="800" fill="{t["text"]}">{e(p["name"])}</text>'
    sy = 58 + tsize + 44
    body += f'<text x="{x}" y="{sy}" font-family="{SANS}" font-size="17" fill="{t["muted"]}">{e(p["subtitle"])}</text>'
    cx, cy = x, sy + 22
    for i, s in enumerate(p.get("status", [])):
        c, cwid = chip(t, cx, cy, s, size=13, mono=True, dot=(t["ok"] if i == 0 else t["dim"]))
        body += c
        cx += cwid + 10
    if p.get("tags"):
        cx, cy = x, cy + 50
        for tg in p["tags"]:
            c, cwid = chip(t, cx, cy, tg, size=14)
            if cx + cwid > (520 if featured else w - 44):
                cx, cy = x, cy + 40
                c, cwid = chip(t, cx, cy, tg, size=14)
            body += c
            cx += cwid + 10
    if p.get("stack"):
        body += (
            f'<text x="{x}" y="{h-36}" font-family="{MONO}" font-size="13.5" letter-spacing="1" fill="{t["accent2"]}">'
            + e("  ·  ".join(p["stack"])) + "</text>"
        )
    if featured:
        body += ui_mock(t, 560, 40, 300, h - 80)
    else:
        body += (
            f'<text x="{w-70}" y="{h-40}" text-anchor="end" font-family="\'Noto Sans SC\',\'Microsoft YaHei\',\'PingFang SC\',sans-serif" '
            f'font-size="120" font-weight="700" fill="{t["accent"]}" fill-opacity=".10">文</text>'
        )
    style = ".card{animation:c 6s ease-in-out infinite}@keyframes c{50%{transform:translateY(-3px)}}"
    return svg(w, h, f'{p["name"]} — {p["subtitle"]}', body, style)


# --------------------------------------------------------------------------- stack
def stack_panel(t: dict, groups: list[dict]) -> str:
    w = 900
    x0, label_w, size = 40, 190, 16
    rows, y = [], 44
    for g in groups:
        cx, cy = x0 + label_w, y
        row = f'<text x="{x0}" y="{y+22}" font-family="{MONO}" font-size="12.5" letter-spacing="2" fill="{t["accent"]}">{e(g["group"])}</text>'
        for it in g["items"]:
            c, cwid = chip(t, cx, cy, it, size=size)
            if cx + cwid > w - 40:
                cx, cy = x0 + label_w, cy + 44
                c, cwid = chip(t, cx, cy, it, size=size)
            row += c
            cx += cwid + 10
        rows.append(row)
        y = cy + 44 + 22
        rows.append(f'<path d="M{x0} {y-16} H{w-40}" stroke="{t["line"]}" stroke-dasharray="2 6"/>')
    rows.pop()
    h = y + 6
    body = card_bg(t, w, h, "s") + "".join(rows)
    return svg(w, int(h), "Toolkit: " + "; ".join(f'{g["group"]}: {", ".join(g["items"])}' for g in groups), body)


# --------------------------------------------------------------------------- interests
ICONS = {
    "ai": '<rect x="-13" y="-13" width="26" height="26" rx="5"/><rect x="-6" y="-6" width="12" height="12" rx="2"/>'
          '<path d="M-7 -13v-6M0 -13v-6M7 -13v-6M-7 13v6M0 13v6M7 13v6M-13 -7h-6M-13 0h-6M-13 7h-6M13 -7h6M13 0h6M13 7h6"/>',
    "game": '<path d="M-14 -8h28a8 8 0 0 1 8 9l-2 9a6 6 0 0 1-10 2l-4-4h-14l-4 4a6 6 0 0 1-10-2l-2-9a8 8 0 0 1 8-9z"/>'
            '<path d="M-12 0h8M-8 -4v8"/><circle cx="9" cy="-1" r="1.6"/><circle cx="14" cy="3" r="1.6"/>',
    "flow": '<rect x="-20" y="-16" width="14" height="12" rx="3"/><rect x="6" y="-16" width="14" height="12" rx="3"/>'
            '<rect x="-7" y="6" width="14" height="12" rx="3"/><path d="M-6 -10h12M-13 -4v6l6 6M13 -4v6l-6 6"/>',
    "btc": '<circle r="19"/><path d="M-5 -11v22M-1 -14v3M-1 11v3M-5 -10h9a5 5 0 0 1 0 10h-9M-5 0h10a5.5 5.5 0 0 1 0 11h-10"/>',
    "pen": '<path d="M0 -20l12 14-6 18h-12l-6-18z"/><path d="M0 -20v16"/><circle cx="0" cy="-2" r="2.6"/><path d="M-6 12h12v6h-12z"/>',
}


def interests_panel(t: dict, items: list[dict]) -> str:
    w, h = 900, 168
    n = len(items)
    tile = (w - 80 - (n - 1) * 12) / n
    body = card_bg(t, w, h, "i")
    for i, it in enumerate(items):
        x = 40 + i * (tile + 12)
        body += f'<rect x="{x:.0f}" y="28" width="{tile:.0f}" height="{h-56}" rx="10" fill="{t["chip"]}" stroke="{t["chipline"]}"/>'
        body += (
            f'<g transform="translate({x+tile/2:.0f} 68)" fill="none" stroke="{t["accent"]}" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICONS[it["icon"]]}</g>'
        )
        words = it["label"].split(" ")
        # split label over max two lines
        l1, l2 = it["label"], ""
        if text_w(it["label"], 14) > tile - 16 and len(words) > 1:
            best = 1
            for k in range(1, len(words)):
                if text_w(" ".join(words[:k]), 14) <= tile - 16:
                    best = k
            l1, l2 = " ".join(words[:best]), " ".join(words[best:])
        body += f'<text x="{x+tile/2:.0f}" y="114" text-anchor="middle" font-family="{SANS}" font-size="14" font-weight="600" fill="{t["text"]}">{e(l1)}</text>'
        if l2:
            body += f'<text x="{x+tile/2:.0f}" y="132" text-anchor="middle" font-family="{SANS}" font-size="14" font-weight="600" fill="{t["text"]}">{e(l2)}</text>'
    return svg(w, h, "Interests: " + ", ".join(i["label"] for i in items), body)


# --------------------------------------------------------------------------- buttons
BTN_ICON = {
    "github": '<path d="M0 -9a9 9 0 0 0-2.8 17.5c.4.1.6-.2.6-.4v-1.6c-2.5.5-3-1.1-3-1.1-.4-1-1-1.3-1-1.3-.8-.6.1-.6.1-.6.9.1 1.4.9 1.4.9.8 1.4 2.1 1 2.6.8.1-.6.3-1 .6-1.2-2-.2-4.1-1-4.1-4.4 0-1 .3-1.8.9-2.4-.1-.2-.4-1.1.1-2.4 0 0 .8-.2 2.5.9a8.6 8.6 0 0 1 4.5 0c1.7-1.1 2.5-.9 2.5-.9.5 1.3.2 2.2.1 2.4.6.6.9 1.4.9 2.4 0 3.4-2.1 4.2-4.1 4.4.3.3.6.8.6 1.6v2.4c0 .2.2.5.6.4A9 9 0 0 0 0 -9z" stroke="none" fill="CURRENT"/>',
    "web": '<circle r="8.5"/><path d="M-8.5 0h17M0 -8.5c3 2.5 3 14.5 0 17M0 -8.5c-3 2.5-3 14.5 0 17"/>',
}


def button(t: dict, link: dict) -> str:
    label = link["label"]
    size = 15
    w = int(text_w(label, size, mono=True) + 78)
    h = 46
    icon = BTN_ICON["github" if link["id"] == "github" else "web"].replace("CURRENT", t["accent"])
    body = (
        f'<rect x=".75" y=".75" width="{w-1.5}" height="{h-1.5}" rx="8" fill="{t["chip"]}" stroke="{t["chipline"]}" stroke-width="1.5"/>'
        f'<path d="M1 12 V1 H12" fill="none" stroke="{t["accent"]}" stroke-width="2"/>'
        f'<g transform="translate(26 23)" fill="none" stroke="{t["accent"]}" stroke-width="1.6">{icon}</g>'
        f'<text x="46" y="28" font-family="{MONO}" font-size="{size}" fill="{t["text"]}">{e(label)}</text>'
        f'<text x="{w-14}" y="28" text-anchor="end" font-family="{MONO}" font-size="13" fill="{t["dim"]}">↗</text>'
    )
    return svg(w, h, label, body)


# --------------------------------------------------------------------------- footer
def footer(t: dict) -> str:
    w, h = 900, 86
    body = (
        f'<path d="M0 22 H{w}" stroke="{t["line"]}"/>'
        f'<path class="run" d="M0 22 H{w}" stroke="{t["accent"]}" stroke-width="2" stroke-dasharray="90 {w}"/>'
        f'<text x="{w/2}" y="58" text-anchor="middle" font-family="{MONO}" font-size="14" letter-spacing="6" fill="{t["muted"]}">DESIGN  ·  BUILD  ·  SHIP</text>'
        f'<text x="{w/2}" y="80" text-anchor="middle" font-family="{MONO}" font-size="11" letter-spacing="2" fill="{t["dim"]}">// END OF TRANSMISSION</text>'
    )
    style = f".run{{animation:r 9s linear infinite}}@keyframes r{{from{{stroke-dashoffset:90}}to{{stroke-dashoffset:-{w}}}}}"
    return svg(w, h, "Design, build, ship.", body, style)


def main() -> None:
    data = json.loads((ROOT / "data" / "profile.json").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    files: dict[str, str] = {}
    for name, t in THEMES.items():
        for sec in data["sections"]:
            files[f'header-{sec["slug"]}-{name}.svg'] = header(t, sec)
        files[f"typing-{name}.svg"] = typing(t, data["taglines"])
        files[f"journey-{name}.svg"] = journey(t, data["journey"])
        for p in data["projects"]:
            files[f'project-{p["id"]}-{name}.svg'] = project_card(t, p)
        files[f"stack-{name}.svg"] = stack_panel(t, data["stack"])
        files[f"interests-{name}.svg"] = interests_panel(t, data["interests"])
        for link in data["links"]:
            files[f'btn-{link["id"]}-{name}.svg'] = button(t, link)
        files[f"footer-{name}.svg"] = footer(t)
    # remove stale generated files so renamed sections/projects don't linger
    for old in OUT.glob("*.svg"):
        if old.name not in files:
            old.unlink()
    for fn, content in files.items():
        (OUT / fn).write_text(content, encoding="utf-8", newline="\n")
    print(f"wrote {len(files)} files to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
