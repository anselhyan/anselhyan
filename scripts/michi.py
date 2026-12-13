"""Michi — animated mascot built from the owner-approved illustration.

Source art: assets/src/michi.webp (owner-supplied illustration of Michi, grey
background removed). The SVG embeds it and adds motion in vector layers:
peek-in entrance, natural blinks (eyelids drawn over the eyes), a gentle head
tilt/sway, breathing and a small gold glint on the tag. With animation off (or
prefers-reduced-motion) the resting pose is shown, so it degrades to a still.
"""
from __future__ import annotations

import base64
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets" / "src" / "michi.webp"
IMG_W, IMG_H = 526, 696            # size of assets/src/michi.webp
EYES = [(185, 182, 22, 23), (290, 202, 20, 22)]  # cx, cy, rx, ry in image px
TAG = (200, 405)                   # gold tag centre in image px
LID = "#efe3d3"                    # fur colour around the eyes

W, H = 380, 352
SCALE = 300 / IMG_H
OX, OY = (W - IMG_W * SCALE) / 2, 20
LEDGE = OY + IMG_H * SCALE - 2

THEME = {
    "dark": dict(ledge="#c9a45c", shadow="#000000", shadow_op=".45"),
    "light": dict(ledge="#86621c", shadow="#5d4a2a", shadow_op=".18"),
}

STYLE = """
.peek{animation:peek 1.7s cubic-bezier(.2,.8,.2,1) .3s backwards}
.sway{transform-origin:%(cx).0fpx %(ledge).0fpx;animation:sway 9s ease-in-out 2s infinite}
.breathe{transform-origin:%(cx).0fpx %(ledge).0fpx;animation:breathe 3.8s ease-in-out infinite}
.lid{animation:blink 5.6s ease-in-out 2.2s infinite}
.lid2{animation:blink2 13s ease-in-out 7s infinite}
.glint{opacity:0;animation:glint 9s ease-in-out 3.5s infinite}
@keyframes peek{from{transform:translate(70px,170px) rotate(10deg)}to{transform:none}}
@keyframes sway{0%%,28%%,100%%{transform:none}40%%,60%%{transform:rotate(-4.5deg)}72%%{transform:rotate(1.5deg)}84%%{transform:none}}
@keyframes breathe{0%%,100%%{transform:none}50%%{transform:scale(1.006,1.014)}}
@keyframes blink{0%%,45%%,53%%,100%%{transform:translateY(0)}49%%{transform:translateY(var(--d))}}
@keyframes blink2{0%%,90%%,94%%,100%%{transform:translateY(0)}92%%{transform:translateY(var(--d))}}
@keyframes glint{0%%,40%%,54%%,100%%{opacity:0}46%%{opacity:.95}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def _lids() -> str:
    """Eyelids: a fur-shaded lid slides down; at full close only a soft curved
    lash line remains in the lower half of the eye (a calm, happy blink)."""
    clips, lids = "", ""
    grad = ('<linearGradient id="lidG" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="#cdb39c"/><stop offset=".55" stop-color="#e3cdb6"/>'
            '<stop offset="1" stop-color="#efdcc8"/></linearGradient>')
    for i, (cx, cy, rx, ry) in enumerate(EYES):
        clips += f'<clipPath id="eye{i}"><ellipse cx="{cx}" cy="{cy}" rx="{rx+3}" ry="{ry+3}"/></clipPath>'
        h = 2 * ry + 8
        top = cy - ry - 4 - h             # resting: fully above the eye
        close = cy + ry * 0.35            # lid edge when closed
        d = close - (top + h)
        edge = top + h
        lids += (
            f'<g clip-path="url(#eye{i})"><g class="lid" style="--d:{d:.0f}px"><g class="lid2" style="--d:{d:.0f}px">'
            f'<path d="M{cx-rx-6} {top} H{cx+rx+6} V{edge} Q{cx} {edge+9} {cx-rx-6} {edge} Z" fill="url(#lidG)"/>'
            f'<path d="M{cx-rx+1} {edge+1} Q{cx} {edge+9} {cx+rx-1} {edge+1}" fill="none" stroke="#2b1f1a" '
            f'stroke-width="3.4" stroke-linecap="round"/></g></g></g>'
        )
    return f"<defs>{grad}{clips}</defs>{lids}"


def michi_svg(theme: str = "dark", variant: str = "peek") -> str:
    t = THEME[theme]
    img = base64.b64encode(SRC.read_bytes()).decode()
    tx, ty = TAG
    figure = (
        f'<g transform="translate({OX:.2f} {OY:.2f}) scale({SCALE:.5f})">'
        f'<image href="data:image/webp;base64,{img}" width="{IMG_W}" height="{IMG_H}"/>'
        + _lids()
        + f'<g class="glint" fill="#fff4d6" transform="translate({tx+14} {ty-16})">'
          '<path d="M0 -14 L3 -3 L14 0 L3 3 L0 14 L-3 3 L-14 0 L-3 -3 Z"/></g>'
        + "</g>"
    )
    body = (
        f'<defs><clipPath id="above"><rect width="{W}" height="{LEDGE+1:.1f}"/></clipPath>'
        f'<linearGradient id="ledge" x1="20" x2="{W-20}" y1="0" y2="0" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{t["ledge"]}" stop-opacity="0"/><stop offset=".5" stop-color="{t["ledge"]}" stop-opacity=".75"/>'
        f'<stop offset="1" stop-color="{t["ledge"]}" stop-opacity="0"/></linearGradient>'
        '<filter id="soft" x="-30%" y="-100%" width="160%" height="300%"><feGaussianBlur stdDeviation="7"/></filter></defs>'
        f'<ellipse cx="{W/2:.0f}" cy="{LEDGE-2:.1f}" rx="110" ry="9" fill="{t["shadow"]}" fill-opacity="{t["shadow_op"]}" filter="url(#soft)"/>'
        f'<g clip-path="url(#above)"><g class="peek"><g class="sway"><g class="breathe">{figure}</g></g></g></g>'
        f'<path d="M20 {LEDGE:.1f} H{W-20}" stroke="url(#ledge)" stroke-width="1.2"/>'
    )
    title = "Michi, a small fluffy white dog with a gold tag, peeking up with her crooked smile"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
            f'aria-label="{escape(title)}"><title>{escape(title)}</title>'
            f'<style>{STYLE % {"ledge": LEDGE, "cx": W / 2}}</style>{body}</svg>\n')
