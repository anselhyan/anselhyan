#!/usr/bin/env python3
"""Generate every profile graphic from data/profile.json.

Usage:  pip install -r requirements.txt && python scripts/build_assets.py
Output: assets/banner.svg and assets/generated/*.svg (dark + light per asset)

Design system ("dark luxury"): warm black, ivory and champagne gold, with a
restrained plum accent — taken from the aiichiro.id palette. Type is Cinzel
(display) and Plus Jakarta Sans (text), both SIL Open Font License, embedded as
per-file subsets so GitHub's image proxy renders them without network access.
"""
from __future__ import annotations

import base64
import io
import json
from functools import lru_cache
from html import escape
from pathlib import Path

from michi import michi_svg
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "generated"
FONTS = {
    "display": ROOT / "assets" / "fonts" / "Cinzel-VF.woff2",
    "text": ROOT / "assets" / "fonts" / "PlusJakartaSans-VF.woff2",
    "label": ROOT / "assets" / "fonts" / "Oswald-VF.woff2",
}
FAMILY = {"display": "AnselDisplay", "text": "AnselText", "label": "AnselLabel"}
FALLBACK = {
    "display": "Cinzel,'Trajan Pro',Georgia,'Times New Roman',serif",
    "text": "'Plus Jakarta Sans','Segoe UI',system-ui,-apple-system,Arial,sans-serif",
    "label": "Oswald,'Arial Narrow','Roboto Condensed',sans-serif-condensed,sans-serif",
}

THEMES = {
    # tokens from aiichiro.id: --bg, --panel, --panel2, --ink, --gold, --gold2, --merah, --maroon, --ungu
    "dark": dict(bg0="#0b0a0d", bg1="#131116", line="#232027", line2="#322d36", text="#f2ede4",
                 muted="#a49c98", dim="#6f6772", accent="#c9a45c", accent2="#e2c792", plum="#d79bff",
                 red="#ff2e55", maroon="#8c1028", purple="#b026ff", chip="#17141b", chipline="#2a2530",
                 ok="#6fd39a", glow=".22"),
    "light": dict(bg0="#fffdf8", bg1="#f6f2ea", line="#e6dfd4", line2="#d6ccbe", text="#1c1721",
                  muted="#5c5460", dim="#8f8578", accent="#86621c", accent2="#765512", plum="#7a1dc4",
                  red="#c0153b", maroon="#a8173a", purple="#7a1dc4", chip="#fbf8f2", chipline="#e2d9cb",
                  ok="#2a9d63", glow=".06"),
}
MOTION_OFF = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


# --------------------------------------------------------------------------- fonts
@lru_cache(maxsize=None)
def _instance(kind: str, wght: int) -> TTFont:
    font = TTFont(FONTS[kind])
    return instancer.instantiateVariableFont(font, {"wght": wght})


@lru_cache(maxsize=None)
def _advances(kind: str, wght: int) -> tuple[dict, dict, int]:
    f = _instance(kind, wght)
    return f.getBestCmap(), f["hmtx"].metrics, f["head"].unitsPerEm


def measure(s: str, kind: str, wght: int, size: float, spacing: float = 0.0) -> float:
    cmap, hmtx, upm = _advances(kind, wght)
    w = 0.0
    for ch in s:
        g = cmap.get(ord(ch))
        w += (hmtx[g][0] if g else upm * 0.6) / upm * size
    return w + spacing * max(len(s) - 1, 0)


class Fonts:
    """Collects the characters each SVG uses and emits subset @font-face rules."""

    def __init__(self) -> None:
        self.used: dict[tuple[str, int], set[str]] = {}

    def f(self, kind: str, wght: int, text: str) -> str:
        self.used.setdefault((kind, wght), set()).update(text)
        return f"font-family:{FAMILY[kind]}{wght},{FALLBACK[kind]};font-weight:{wght}"

    def css(self) -> str:
        rules = []
        for (kind, wght), chars in sorted(self.used.items()):
            rules.append(
                f"@font-face{{font-family:{FAMILY[kind]}{wght};"
                f"src:url(data:font/woff2;base64,{_subset(kind, wght, ''.join(sorted(chars)))}) format('woff2')}}"
            )
        return "".join(rules)


@lru_cache(maxsize=None)
def _subset(kind: str, wght: int, chars: str) -> str:
    font = TTFont(FONTS[kind], recalcTimestamp=False)
    font = instancer.instantiateVariableFont(font, {"wght": wght})
    font["head"].created = font["head"].modified = 3_000_000_000  # fixed: reproducible builds
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    opts.name_IDs = []
    opts.notdef_outline = True
    sub = subset.Subsetter(opts)
    sub.populate(text=chars + " ")
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


# --------------------------------------------------------------------------- helpers
def e(s: str) -> str:
    return escape(s, quote=True)


def svg(w: int, h: int, title: str, body: str, fonts: Fonts | None = None, style: str = "") -> str:
    css = (fonts.css() if fonts else "") + style + MOTION_OFF
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{e(title)}"><title>{e(title)}</title>'
        f"<style>{css}</style>{body}</svg>\n"
    )


def text(fn: Fonts, x: float, y: float, s: str, kind: str, wght: int, size: float, fill: str,
         spacing: float = 0, anchor: str = "start", extra: str = "") -> str:
    if kind == "text" and spacing >= 1 and s.upper() == s and any(c.isalpha() for c in s):
        kind, wght, size = "label", 500, round(size * 1.12, 1)   # aiichiro.id style labels
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    an = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" style="{fn.f(kind, wght, s)}" font-size="{size}" '
        f'fill="{fill}"{ls}{an}{extra}>{e(s)}</text>'
    )


def card_bg(t: dict, w: int, h: int, uid: str) -> str:
    return (
        f'<defs><linearGradient id="g{uid}" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{t["bg0"]}"/><stop offset="1" stop-color="{t["bg1"]}"/></linearGradient>'
        f'<radialGradient id="m{uid}" cx="0" cy="{h*0.15:.0f}" r="{w*0.55:.0f}" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{t["maroon"]}" stop-opacity="{t["glow"]}"/>'
        f'<stop offset="1" stop-color="{t["maroon"]}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="u{uid}" cx="{w}" cy="{h}" r="{w*0.6:.0f}" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{t["purple"]}" stop-opacity="{float(t["glow"])*0.8:.2f}"/>'
        f'<stop offset="1" stop-color="{t["purple"]}" stop-opacity="0"/></radialGradient></defs>'
        f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="4" fill="url(#g{uid})" stroke="{t["line2"]}"/>'
        f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="4" fill="url(#m{uid})"/>'
        f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="4" fill="url(#u{uid})"/>'
        f'<path d="M1 18 V1 H18" fill="none" stroke="{t["red"]}" stroke-width="2.4"/>'
        f'<path d="M{w-18} {h-1} H{w-1} V{h-18}" fill="none" stroke="{t["purple"]}" stroke-width="2.4"/>'
    )


def chip(fn: Fonts, t: dict, x: float, y: float, label: str, size: float = 15,
         dot: str | None = None, pad: float = 15, wght: int = 500) -> tuple[str, float]:
    tw = measure(label, "text", wght, size)
    w = tw + pad * 2 + (14 if dot else 0)
    h = size * 2.1
    out = (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="3" '
        f'fill="{t["chip"]}" stroke="{t["chipline"]}"/>'
    )
    if dot:
        out += f'<circle cx="{x+pad+3:.1f}" cy="{y+h/2:.1f}" r="3.5" fill="{dot}"/>'
    out += text(fn, x + pad + (14 if dot else 0), y + h / 2 + size * 0.36, label, "text", wght, size, t["text"])
    return out, w


def diamond(x: float, y: float, r: float, fill: str, stroke: str = "none", sw: float = 1.2, extra: str = "") -> str:
    return (f'<path d="M{x:.1f} {y-r:.1f} L{x+r:.1f} {y:.1f} L{x:.1f} {y+r:.1f} L{x-r:.1f} {y:.1f} Z" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{extra}/>')


# --------------------------------------------------------------------------- halftone
def halftone(src: Path, x: float, y: float, w: float, h: float, x_from: float, x_to: float,
             cell: float = 6.0, color: str = "#c9a45c") -> str:
    """Gold dot-matrix rendering of the portrait between x_from and x_to (banner px).
    Dots grow with brightness and fade in where the colour image fades out."""
    from PIL import Image
    im = Image.open(src).convert("RGBA")
    sx, sy = im.width / w, im.height / h
    px = im.load()
    dots = []
    yy = y + cell / 2
    while yy < y + h:
        xx = x_from + cell / 2
        while xx < x_to:
            ix, iy = int((xx - x) * sx), int((yy - y) * sy)
            if 0 <= ix < im.width and 0 <= iy < im.height:
                r_, g_, b_, a_ = px[ix, iy]
                if a_ > 140:
                    lum = (0.3 * r_ + 0.59 * g_ + 0.11 * b_) / 255
                    k = 1 - (xx - x_from) / (x_to - x_from)          # 1 at left edge -> 0 at right
                    rad = cell * 0.5 * (0.22 + 0.78 * lum)
                    op = (0.25 + 0.75 * k) * (0.35 + 0.65 * lum)
                    if rad > 0.6 and op > 0.08:
                        dots.append(f'<circle cx="{xx:.0f}" cy="{yy:.0f}" r="{rad:.1f}" fill-opacity="{op:.2f}"/>')
            xx += cell
        yy += cell
    return f'<g fill="{color}">' + "".join(dots) + "</g>"


# --------------------------------------------------------------------------- banner
def banner(data: dict) -> str:
    t = THEMES["dark"]
    fn = Fonts()
    w, h = 1280, 440
    img = base64.b64encode((ROOT / "assets" / "src" / "axel-o6-bust.webp").read_bytes()).decode()
    b = data["banner"]
    name_size, name_sp = 112, 14
    name_w = measure(b["name"], "display", 600, name_size, name_sp)
    body = (
        "<defs>"
        f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#08070a"/>'
        f'<stop offset=".6" stop-color="#0d0b10"/><stop offset="1" stop-color="#121016"/></linearGradient>'
        '<radialGradient id="warm" cx="1010" cy="200" r="330" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="#b026ff" stop-opacity=".16"/><stop offset=".55" stop-color="#3a1f5c" stop-opacity=".10"/>'
        '<stop offset="1" stop-color="#0b0a0d" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="plum" cx="60" cy="120" r="620" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="#8c1028" stop-opacity=".30"/><stop offset="1" stop-color="#8c1028" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="fadeL" x1="720" y1="0" x2="980" y2="0" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="#0b0a0d"/><stop offset="1" stop-color="#0b0a0d" stop-opacity="0"/></linearGradient>'
        '<linearGradient id="fadeB" x1="0" y1="300" x2="0" y2="440" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="#0b0a0d" stop-opacity="0"/><stop offset="1" stop-color="#0b0a0d" stop-opacity=".96"/></linearGradient>'
        '<linearGradient id="fadeR" x1="1180" y1="0" x2="1280" y2="0" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="#0b0a0d" stop-opacity="0"/><stop offset="1" stop-color="#0b0a0d" stop-opacity=".85"/></linearGradient>'
        '<linearGradient id="shade" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#0b0a0d" stop-opacity=".55"/><stop offset=".55" stop-color="#0b0a0d" stop-opacity=".1"/>'
        '<stop offset="1" stop-color="#0b0a0d" stop-opacity=".35"/></linearGradient>'
        f'<linearGradient id="nameG" x1="0" y1="0" x2="0" y2="1"><stop offset=".25" stop-color="#f6f1e7"/>'
        f'<stop offset="1" stop-color="#cdb07a"/></linearGradient>'
        '<linearGradient id="shine" x1="-200" y1="0" x2="0" y2="0" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="#fff6dd" stop-opacity="0"/><stop offset=".5" stop-color="#fff6dd" stop-opacity=".55"/>'
        '<stop offset="1" stop-color="#fff6dd" stop-opacity="0"/>'
        f'<animateTransform attributeName="gradientTransform" type="translate" values="0 0;{name_w+600:.0f} 0;{name_w+600:.0f} 0" '
        'keyTimes="0;.35;1" dur="11s" repeatCount="indefinite"/></linearGradient>'
        '<filter id="grade" color-interpolation-filters="sRGB"><feColorMatrix type="saturate" values=".78"/>'
        '<feComponentTransfer><feFuncR type="linear" slope=".78" intercept="-.01"/><feFuncG type="linear" slope=".76" intercept="-.01"/>'
        '<feFuncB type="linear" slope=".80"/></feComponentTransfer></filter>'
        '<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" stitchTiles="stitch"/>'
        '<feColorMatrix values="0 0 0 0 .8  0 0 0 0 .7  0 0 0 0 .5  0 0 0 .05 0"/></filter>'
        '<clipPath id="frame"><rect width="1280" height="440" rx="6"/></clipPath>'
        "</defs>"
        '<g clip-path="url(#frame)">'
        '<rect width="1280" height="440" fill="url(#bg)"/>'
        '<rect width="1280" height="440" fill="url(#plum)"/>'
        '<rect width="1280" height="440" fill="url(#warm)"/>'
        # fine architectural lines behind the figure
        '<g stroke="#c9a45c" stroke-opacity=".10"><path d="M840 0 V440"/><path d="M1190 0 V440"/>'
        '<circle cx="1012" cy="210" r="190" fill="none"/><circle cx="1012" cy="210" r="232" fill="none" stroke-opacity=".05"/></g>'
        '<mask id="dissolve"><rect width="1280" height="440" fill="url(#dm)"/></mask>'
        '<linearGradient id="dm" x1="860" x2="985" y1="0" y2="0" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="#000"/><stop offset="1" stop-color="#fff"/></linearGradient>'
        f'<g class="fig"><image href="data:image/webp;base64,{img}" x="772" y="22" width="440" height="441" filter="url(#grade)" mask="url(#dissolve)"/></g>'
        + '<g class="dots">' + halftone(ROOT / 'assets' / 'src' / 'axel-o6-bust.webp', 772, 22, 440, 441, 800, 985) + '</g>' +
        '<g class="ring" fill="none" stroke="#c9a45c"><circle cx="1004" cy="176" r="176" stroke-opacity=".22" stroke-dasharray="1 7"/>'
        '<path d="M1004 0 v10 M1180 176 h-10 M1004 352 v-10 M828 176 h10" stroke-opacity=".45"/></g>'
        '<rect x="740" width="540" height="440" fill="url(#shade)"/>'
        '<rect width="1280" height="440" fill="url(#fadeL)"/>'
        '<rect width="1280" height="440" fill="url(#fadeR)"/>'
        '<rect width="1280" height="440" fill="url(#fadeB)"/>'
    )
    x0 = 88
    body += '<g class="in">'
    body += text(fn, x0, 132, b["kicker"], "text", 600, 13, t["accent"], spacing=5)
    body += (f'<defs><linearGradient id="kb" x1="{x0}" x2="{x0+120}" y1="0" y2="0" gradientUnits="userSpaceOnUse">'
             f'<stop offset="0" stop-color="#ff2e55"/><stop offset="1" stop-color="#e2c792"/></linearGradient></defs>'
             f'<path d="M{x0} 156 h120" stroke="url(#kb)" stroke-width="2.4"/>')
    body += "</g>"
    body += '<g class="in2">'
    body += text(fn, x0 - 6, 262, b["name"], "display", 600, name_size, "url(#nameG)", spacing=name_sp)
    body += text(fn, x0 - 6, 262, b["name"], "display", 600, name_size, "url(#shine)", spacing=name_sp)
    body += "</g>"
    body += '<g class="in3">'
    body += text(fn, x0, 312, b["headline"], "text", 500, 24, "#ece6da")
    body += text(fn, x0, 348, b["subline"], "text", 400, 16, t["muted"])
    body += "</g>"
    body += text(fn, x0, 406, b["footer_left"], "text", 500, 11, t["dim"], spacing=3)
    body += text(fn, 1192, 406, b["footer_right"], "text", 500, 11, t["dim"], spacing=3, anchor="end")
    body += (
        '<rect width="1280" height="440" filter="url(#grain)"/>'
        '</g>'
        '<rect x=".5" y=".5" width="1279" height="439" rx="6" fill="none" stroke="#322d36"/>'
        '<path d="M1 34 V1 H34" fill="none" stroke="#ff2e55" stroke-width="3"/>'
        '<path d="M1246 439 H1279 V406" fill="none" stroke="#b026ff" stroke-width="3"/>'
    )
    style = (
        ".in{animation:up 1.4s cubic-bezier(.2,.7,.2,1) both}.in2{animation:up 1.6s cubic-bezier(.2,.7,.2,1) .15s both}"
        ".in3{animation:up 1.6s cubic-bezier(.2,.7,.2,1) .35s both}.fig{animation:fig 2.2s ease-out both}"
        ".ring{transform-origin:1004px 176px;animation:spin 120s linear infinite}.dots{animation:dots 7s ease-in-out infinite}"
        "@keyframes spin{to{transform:rotate(360deg)}}@keyframes dots{50%{opacity:.78}}"
        "@keyframes up{from{opacity:.25;transform:translateY(6px)}to{opacity:1;transform:none}}"
        "@keyframes fig{from{opacity:.4}to{opacity:1}}"
    )
    return svg(w, h, b["alt"], body, fn, style)


# --------------------------------------------------------------------------- headers
def header(t: dict, sec: dict) -> str:
    fn = Fonts()
    w, h = 900, 64
    title = sec["title"].upper()
    tw = measure(title, "display", 600, 28, 6)
    x0 = 52
    ls = x0 + tw + 26
    body = (
        text(fn, 0, 42, sec["code"], "display", 600, 16, t["red"], spacing=1)
        + f'<path d="M30 37 h12" stroke="{t["red"]}" stroke-opacity=".7"/>'
        + text(fn, x0, 43, title, "display", 600, 28, t["text"], spacing=6)
        + f'<defs><linearGradient id="hl" x1="{ls:.0f}" y1="0" x2="{w}" y2="0" gradientUnits="userSpaceOnUse">'
          f'<stop offset="0" stop-color="{t["red"]}" stop-opacity=".8"/><stop offset=".45" stop-color="{t["purple"]}" stop-opacity=".45"/>'
          f'<stop offset="1" stop-color="{t["purple"]}" stop-opacity="0"/></linearGradient></defs>'
        + f'<path d="M{ls:.0f} 34 H{w}" stroke="url(#hl)" stroke-width="1"/>'
        + diamond(ls, 34, 3.4, t["red"])
    )
    return svg(w, h, f'{sec["code"]} — {sec["title"]}', body, fn)


# --------------------------------------------------------------------------- tagline
def tagline(t: dict, lines: list[str]) -> str:
    fn = Fonts()
    w, h = 900, 56
    n = len(lines)
    slot = 4.5
    dur = slot * n
    body = ""
    style = ""
    for i, ln in enumerate(lines):
        a = i / n * 100
        b = (i + 1) / n * 100
        f_in, f_out = a + 3, b - 3
        style += (f".l{i}{{opacity:0;animation:k{i} {dur}s ease-in-out infinite}}"
                  f"@keyframes k{i}{{0%{{opacity:0}}{a:.2f}%{{opacity:0}}{f_in:.2f}%{{opacity:1}}"
                  f"{f_out:.2f}%{{opacity:1}}{b:.2f}%{{opacity:0}}100%{{opacity:0}}}}")
        if i == 0:
            style += f"@media (prefers-reduced-motion:reduce){{.l0{{opacity:1}}}}"
        lw = measure(ln, "text", 500, 21)
        body += f'<g class="l{i}">'
        body += text(fn, w / 2, 35, ln, "text", 500, 21, t["text"], anchor="middle")
        body += diamond(w / 2 - lw / 2 - 26, 28, 3.4, t["accent"])
        body += diamond(w / 2 + lw / 2 + 26, 28, 3.4, t["accent"])
        body += "</g>"
    return svg(w, h, " · ".join(lines), body, fn, style)


# --------------------------------------------------------------------------- journey
def journey(t: dict, steps: list[dict]) -> str:
    fn = Fonts()
    w, h = 900, 184
    n = len(steps)
    left, right = 100, w - 100
    gap = (right - left) / (n - 1)
    y = 80
    body = card_bg(t, w, h, "j")
    body += (f'<defs><linearGradient id="prog" x1="{left}" x2="{right}" y1="0" y2="0" gradientUnits="userSpaceOnUse">'
             f'<stop offset="0" stop-color="{t["red"]}"/><stop offset="1" stop-color="{t["accent2"]}"/></linearGradient></defs>')
    body += f'<path d="M{left} {y} H{right}" stroke="url(#prog)" stroke-width="2.4" stroke-opacity=".9"/>'
    body += (
        f'<path class="flow" d="M{left} {y} H{right}" stroke="#fff" stroke-opacity=".55" stroke-width="2.4" '
        f'stroke-dasharray="60 {right-left}" stroke-linecap="round"/>'
    )
    for i, s in enumerate(steps):
        x = left + i * gap
        now = s.get("now")
        body += text(fn, x, y - 24, s["code"], "display", 600, 13, t["dim"], spacing=2, anchor="middle")
        body += diamond(x, y, 7.5, t["accent"] if now else t["bg1"], t["accent"], 1.4)
        if now:
            body += diamond(x, y, 14, "none", t["accent"], 1, ' class="halo" stroke-opacity=".5"')
        body += text(fn, x, y + 44, s["title"], "display", 600, 19, t["text"], spacing=1.5, anchor="middle")
        body += text(fn, x, y + 68, s["note"], "text", 400, 13.5, t["muted"], anchor="middle")
    style = (
        f".flow{{animation:f 9s linear infinite}}@keyframes f{{from{{stroke-dashoffset:60}}to{{stroke-dashoffset:-{right-left}}}}}"
        ".halo{animation:p 3.5s ease-in-out infinite}@keyframes p{50%{opacity:.3}}"
    )
    return svg(w, h, "Journey: " + " → ".join(s["title"] for s in steps), body, fn, style)


# --------------------------------------------------------------------------- projects
def ui_mock(fn: Fonts, t: dict, x: float, y: float, w: float, h: float) -> str:
    """Abstract, data-free interface sketch. Contains no real content."""
    o = (
        f'<g transform="translate({x} {y})">'
        f'<rect width="{w}" height="{h}" rx="10" fill="{t["bg0"]}" stroke="{t["line2"]}"/>'
        f'<path d="M0 28 H{w}" stroke="{t["line"]}"/>'
    )
    for i in range(3):
        o += f'<circle cx="{16+i*13}" cy="14" r="3.5" fill="{t["line2"]}"/>'
    o += f'<rect x="{w/2-56}" y="9" width="112" height="10" rx="5" fill="{t["chip"]}" stroke="{t["chipline"]}"/>'
    o += f'<rect x="10" y="40" width="52" height="{h-50}" rx="6" fill="{t["chip"]}"/>'
    for i in range(5):
        o += f'<rect x="20" y="{54+i*24}" width="{32 if i else 22}" height="6" rx="3" fill="{t["accent"] if i==1 else t["line2"]}"/>'
    cols = ["QUEUE", "ACTIVE", "DONE"]
    cx0, cwid = 74, (w - 84 - 20) / 3
    for ci, name in enumerate(cols):
        cx = cx0 + ci * (cwid + 10)
        o += text(fn, cx + 2, 54, name, "text", 600, 8.5, t["dim"], spacing=1.6)
        for k in range(3 - (ci == 2)):
            cy = 64 + k * 40
            cls = ' class="card"' if (ci == 1 and k == 0) else ""
            o += f'<g{cls}><rect x="{cx:.0f}" y="{cy}" width="{cwid:.0f}" height="32" rx="5" fill="{t["bg1"]}" stroke="{t["line2"]}"/>'
            o += f'<rect x="{cx+8:.0f}" y="{cy+9}" width="{cwid*0.55:.0f}" height="5" rx="2.5" fill="{t["line2"]}"/>'
            o += f'<rect x="{cx+8:.0f}" y="{cy+20}" width="{cwid*0.3:.0f}" height="4" rx="2" fill="{t["accent"] if ci==1 else t["dim"]}" fill-opacity=".8"/></g>'
    sy = h - 34
    pts = [0, 6, 4, 10, 8, 14, 12, 18, 16, 22]
    sw = w - 84 - 20
    step = sw / (len(pts) - 1)
    path = " ".join(f"{'M' if i==0 else 'L'}{74+i*step:.0f} {sy+12-p:.0f}" for i, p in enumerate(pts))
    o += f'<path d="{path}" fill="none" stroke="{t["accent"]}" stroke-width="1.6" stroke-linejoin="round"/>'
    return o + "</g>"


def book_mark(t: dict, x: float, y: float) -> str:
    """Line ornament for the education card: an open book within a ring."""
    return (
        f'<g transform="translate({x} {y})" fill="none" stroke="{t["accent"]}" stroke-width="1.4" stroke-linejoin="round" stroke-opacity=".55">'
        '<circle r="64" stroke-opacity=".25"/><circle r="78" stroke-opacity=".12"/>'
        '<path d="M0 -14 C-12 -24 -30 -26 -42 -22 V26 C-30 22 -12 24 0 34 C12 24 30 22 42 26 V-22 C30 -26 12 -24 0 -14 Z"/>'
        '<path d="M0 -14 V34"/><path d="M-32 -8 C-24 -10 -14 -9 -8 -5 M-32 4 C-24 2 -14 3 -8 7 M32 -8 C24 -10 14 -9 8 -5 M32 4 C24 2 14 3 8 7" stroke-opacity=".4"/>'
        "</g>"
    )


def project_card(t: dict, p: dict) -> str:
    fn = Fonts()
    featured = p.get("featured")
    w, h = (900, 368) if featured else (900, 200)
    body = card_bg(t, w, h, "p")
    x = 48
    body += text(fn, x, 62, p["label"], "text", 600, 12, t["accent"], spacing=3.5)
    tsize = 38 if featured else 31
    body += text(fn, x, 62 + tsize + 14, p["name"], "display", 600, tsize, t["text"], spacing=1)
    sy = 62 + tsize + 46
    body += text(fn, x, sy, p["subtitle"], "text", 400, 16.5, t["muted"])
    cx, cy = x, sy + 22
    for i, s in enumerate(p.get("status", [])):
        c, cwid = chip(fn, t, cx, cy, s, size=12.5, dot=(t["ok"] if i == 0 else t["dim"]))
        body += c
        cx += cwid + 10
    if p.get("tags"):
        cx, cy = x, cy + 50
        for tg in p["tags"]:
            c, cwid = chip(fn, t, cx, cy, tg, size=14)
            if cx + cwid > 520:
                cx, cy = x, cy + 40
                c, cwid = chip(fn, t, cx, cy, tg, size=14)
            body += c
            cx += cwid + 10
    if p.get("stack"):
        body += text(fn, x, h - 40, "  ·  ".join(p["stack"]), "text", 500, 13, t["accent"], spacing=1)
    if featured:
        body += ui_mock(fn, t, 566, 44, 290, h - 88)
    else:
        body += book_mark(t, w - 150, h / 2)
    style = ".card{animation:c 7s ease-in-out infinite}@keyframes c{50%{transform:translateY(-2px)}}"
    return svg(w, h, f'{p["name"]} — {p["subtitle"]}', body, fn, style)


# --------------------------------------------------------------------------- stack
def stack_panel(t: dict, groups: list[dict]) -> str:
    fn = Fonts()
    w = 900
    x0, label_w, size = 48, 196, 15
    rows, y = [], 48
    for g in groups:
        cx, cy = x0 + label_w, y
        row = text(fn, x0, y + 21, g["group"], "text", 600, 12, t["accent"], spacing=2.5)
        for it in g["items"]:
            c, cwid = chip(fn, t, cx, cy, it, size=size)
            if cx + cwid > w - 48:
                cx, cy = x0 + label_w, cy + 42
                c, cwid = chip(fn, t, cx, cy, it, size=size)
            row += c
            cx += cwid + 10
        rows.append(row)
        y = cy + 42 + 24
        rows.append(f'<path d="M{x0} {y-17} H{w-48}" stroke="{t["line"]}"/>')
    rows.pop()
    h = y + 10
    body = card_bg(t, w, h, "s") + "".join(rows)
    return svg(w, int(h), "Toolkit: " + "; ".join(f'{g["group"]}: {", ".join(g["items"])}' for g in groups), body, fn)


# --------------------------------------------------------------------------- toolkit icons
def _ink(hexv: str, t: dict) -> str:
    """Brand colour, swapped for theme ink when the brand colour is near black/white."""
    r, g, b = (int(hexv[i:i + 2], 16) for i in (0, 2, 4))
    lum = (0.3 * r + 0.59 * g + 0.11 * b) / 255
    if lum < 0.18 or lum > 0.92:
        return t["text"]
    dark = t["bg0"].lower() < "#5"          # dark theme backgrounds start with #0-#4
    if dark and lum < 0.45:                 # lift deep brand colours on black
        r, g, b = (int(c + (255 - c) * 0.35) for c in (r, g, b))
    elif not dark and lum > 0.62:           # deepen pale brand colours on cream
        r, g, b = (int(c * 0.72) for c in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


def toolkit_panel(t: dict, groups: list[dict], icons: dict) -> str:
    fn = Fonts()
    w = 900
    cols, pad, gap = 2, 48, 28
    colw = (w - pad * 2 - gap) / cols
    tile, tgap = 50, 10
    body, y, row_h = "", 46, 104
    for i, g in enumerate(groups):
        cx = pad + (i % cols) * (colw + gap)
        cy = y + (i // cols) * row_h
        body += text(fn, cx, cy + 12, g["group"], "text", 600, 11.5, t["accent"], spacing=2.5)
        for k, slug in enumerate(g["icons"]):
            ic = icons[slug]
            tx, ty = cx + k * (tile + tgap), cy + 26
            body += (
                f'<g><title>{e(ic["title"])}</title>'
                f'<rect x="{tx:.0f}" y="{ty:.0f}" width="{tile}" height="{tile}" rx="6" fill="{t["chip"]}" stroke="{t["chipline"]}"/>'
                f'<g transform="translate({tx + 13:.0f} {ty + 13:.0f}) scale({24/24})">'
                f'<path d="{ic["path"]}" fill="{_ink(ic["hex"], t)}"/></g></g>'
            )
    h = y + ((len(groups) + cols - 1) // cols) * row_h + 10
    names = "; ".join(f'{g["group"].title()}: ' + ", ".join(icons[s]["title"] for s in g["icons"]) for g in groups)
    return svg(w, h, "Toolkit — " + names, card_bg(t, w, h, "tk") + body, fn)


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
    fn = Fonts()
    w, h = 900, 176
    n = len(items)
    tile = (w - 96 - (n - 1) * 12) / n
    body = card_bg(t, w, h, "i")
    for i, it in enumerate(items):
        x = 48 + i * (tile + 12)
        body += f'<rect x="{x:.0f}" y="30" width="{tile:.0f}" height="{h-60}" rx="4" fill="{t["chip"]}" stroke="{t["chipline"]}"/>'
        body += (
            f'<g transform="translate({x+tile/2:.0f} 72)" fill="none" stroke="{t["accent"]}" stroke-width="1.5" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICONS[it["icon"]]}</g>'
        )
        words = it["label"].split(" ")
        l1, l2 = it["label"], ""
        if measure(it["label"], "text", 600, 13.5) > tile - 18 and len(words) > 1:
            best = 1
            for k in range(1, len(words)):
                if measure(" ".join(words[:k]), "text", 600, 13.5) <= tile - 18:
                    best = k
            l1, l2 = " ".join(words[:best]), " ".join(words[best:])
        body += text(fn, x + tile / 2, 120, l1, "text", 600, 13.5, t["text"], anchor="middle")
        if l2:
            body += text(fn, x + tile / 2, 138, l2, "text", 600, 13.5, t["text"], anchor="middle")
    return svg(w, h, "Interests: " + ", ".join(i["label"] for i in items), body, fn)


# --------------------------------------------------------------------------- buttons
BTN_ICON = {
    "github": '<path d="M0 -9a9 9 0 0 0-2.8 17.5c.4.1.6-.2.6-.4v-1.6c-2.5.5-3-1.1-3-1.1-.4-1-1-1.3-1-1.3-.8-.6.1-.6.1-.6.9.1 1.4.9 1.4.9.8 1.4 2.1 1 2.6.8.1-.6.3-1 .6-1.2-2-.2-4.1-1-4.1-4.4 0-1 .3-1.8.9-2.4-.1-.2-.4-1.1.1-2.4 0 0 .8-.2 2.5.9a8.6 8.6 0 0 1 4.5 0c1.7-1.1 2.5-.9 2.5-.9.5 1.3.2 2.2.1 2.4.6.6.9 1.4.9 2.4 0 3.4-2.1 4.2-4.1 4.4.3.3.6.8.6 1.6v2.4c0 .2.2.5.6.4A9 9 0 0 0 0 -9z" stroke="none" fill="CURRENT"/>',
    "web": '<circle r="8.5"/><path d="M-8.5 0h17M0 -8.5c3 2.5 3 14.5 0 17M0 -8.5c-3 2.5-3 14.5 0 17"/>',
}


def button(t: dict, link: dict) -> str:
    fn = Fonts()
    label = link["label"]
    size = 14.5
    w = int(measure(label, "text", 600, size, 0.4) + 82)
    h = 46
    icon = BTN_ICON["github" if link["id"] == "github" else "web"].replace("CURRENT", t["accent"])
    body = (
        f'<rect x=".75" y=".75" width="{w-1.5}" height="{h-1.5}" rx="3" fill="{t["chip"]}" stroke="{t["chipline"]}" stroke-width="1.5"/>'
        f'<path d="M1 10 V1 H10" fill="none" stroke="{t["red"]}" stroke-width="2"/>'
        f'<g transform="translate(27 23)" fill="none" stroke="{t["accent"]}" stroke-width="1.5">{icon}</g>'
        + text(fn, 48, 28, label, "text", 600, size, t["text"], spacing=0.4)
        + text(fn, w - 18, 28, "↗", "text", 500, 13, t["accent"], anchor="end")
    )
    return svg(w, h, label, body, fn)


# --------------------------------------------------------------------------- footer
def footer(t: dict) -> str:
    fn = Fonts()
    w, h = 900, 80
    label = "DESIGN  ·  BUILD  ·  SHIP"
    lw = measure(label, "display", 600, 14, 5)
    a, b = w / 2 - lw / 2 - 28, w / 2 + lw / 2 + 28
    body = (
        f'<defs><linearGradient id="fl" x1="0" x2="{a:.0f}" y1="0" y2="0" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{t["accent"]}" stop-opacity="0"/><stop offset="1" stop-color="{t["accent"]}" stop-opacity=".6"/></linearGradient>'
        f'<linearGradient id="fr" x1="{b:.0f}" x2="{w}" y1="0" y2="0" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{t["accent"]}" stop-opacity=".6"/><stop offset="1" stop-color="{t["accent"]}" stop-opacity="0"/></linearGradient></defs>'
        f'<path d="M0 36 H{a:.0f}" stroke="url(#fl)"/><path d="M{b:.0f} 36 H{w}" stroke="url(#fr)"/>'
        + diamond(a + 10, 36, 3.2, t["accent"]) + diamond(b - 10, 36, 3.2, t["accent"])
        + text(fn, w / 2, 41, label, "display", 600, 14, t["muted"], spacing=5, anchor="middle")
    )
    return svg(w, h, "Design · Build · Ship", body, fn)


def main() -> None:
    data = json.loads((ROOT / "data" / "profile.json").read_text(encoding="utf-8"))
    icons = json.loads((ROOT / "data" / "icons.json").read_text(encoding="utf-8"))["icons"]
    OUT.mkdir(parents=True, exist_ok=True)
    files: dict[str, str] = {}
    for name, t in THEMES.items():
        for sec in data["sections"]:
            files[f'header-{sec["slug"]}-{name}.svg'] = header(t, sec)
        files[f"tagline-{name}.svg"] = tagline(t, data["taglines"])
        files[f"journey-{name}.svg"] = journey(t, data["journey"])
        for p in data["projects"]:
            files[f'project-{p["id"]}-{name}.svg'] = project_card(t, p)
        files[f"stack-{name}.svg"] = toolkit_panel(t, data["toolkit"], icons)
        files[f"interests-{name}.svg"] = interests_panel(t, data["interests"])
        for link in data["links"]:
            files[f'btn-{link["id"]}-{name}.svg'] = button(t, link)
        files[f"footer-{name}.svg"] = footer(t)
        files[f"michi-{name}.svg"] = michi_svg(name, "peek")
    for old in OUT.glob("*.svg"):
        if old.name not in files:
            old.unlink()
    for fn_, content in files.items():
        (OUT / fn_).write_text(content, encoding="utf-8", newline="\n")
    (ROOT / "assets" / "banner.svg").write_text(banner(data), encoding="utf-8", newline="\n")
    print(f"wrote banner + {len(files)} files to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
