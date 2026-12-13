"""Michi — animated chibi mascot (vector, no external resources).

Michi is a small white/cream, very fluffy dog: wispy tuft on top, long floppy
ears with warm cream tips, big round black eyes, black button nose and a
slightly crooked smile. She wears a pink collar with a round gold tag and a
pink flower charm. Drawn procedurally so the fur edge stays soft at any size.

`michi_svg(theme, variant)` returns a complete SVG. Variants:
  "peek"  – final mascot: peeks up over a ledge, blinks, tilts, wags (animated)
  "a"/"b"/"c" – static concept studies used during design review
"""
from __future__ import annotations

import math
from html import escape

W, H = 480, 300


def _rng(seed: int):
    x = seed & 0xFFFFFFFF
    while True:
        x = (1103515245 * x + 12345) & 0x7FFFFFFF
        yield x / 0x7FFFFFFF


def fluff(cx, cy, rx, ry, lobes, amp, seed=1, start=0.0, sweep=2 * math.pi, closed=True, jitter=0.35):
    """Scalloped ellipse outline: soft fur edge made of outward-bulging lobes."""
    r = _rng(seed)
    pts = []
    n = lobes
    for i in range(n + (0 if closed else 1)):
        a = start + sweep * i / n
        k = 1 + (next(r) - 0.5) * 0.06
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a), a))
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    seq = pts[1:] + ([pts[0]] if closed else [])
    prev = pts[0]
    for p in seq:
        am = (prev[2] + (p[2] if p[2] > prev[2] else p[2] + 2 * math.pi)) / 2
        bulge = 1 + amp * (1 + (next(r) - 0.5) * jitter)
        qx = cx + rx * bulge * math.cos(am)
        qy = cy + ry * bulge * math.sin(am)
        d += f" Q{qx:.1f} {qy:.1f} {p[0]:.1f} {p[1]:.1f}"
        prev = p
    return d + (" Z" if closed else "")


def strands(cx, cy, rx, ry, count, seed, length=(8, 16), color="#e9dcc6", width=1.4, opacity=0.7, ymin=None):
    """Short curved fur strokes scattered inside an ellipse."""
    r = _rng(seed)
    out = []
    for _ in range(count):
        t = next(r) * 2 * math.pi
        rad = math.sqrt(next(r)) * 0.92
        x = cx + rx * rad * math.cos(t)
        y = cy + ry * rad * math.sin(t)
        if ymin is not None and y < ymin:
            continue
        ang = math.atan2(y - cy, (x - cx) or 0.01) + (next(r) - 0.5) * 0.8
        L = length[0] + next(r) * (length[1] - length[0])
        x2, y2 = x + L * math.cos(ang), y + L * math.sin(ang)
        bx = (x + x2) / 2 + (next(r) - 0.5) * 6
        by = (y + y2) / 2 + (next(r) - 0.5) * 6
        out.append(f'<path d="M{x:.1f} {y:.1f} Q{bx:.1f} {by:.1f} {x2:.1f} {y2:.1f}"/>')
    return (f'<g fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" '
            f'stroke-opacity="{opacity}">' + "".join(out) + "</g>")


PALETTE = {
    "dark": dict(edge="#d9c7a6", fur0="#fffdf8", fur1="#f3e8d6", fur2="#e7d5b8", tip="#e3c49a", line="#c9a45c",
                 shadow="#000000", shadow_op=".35", ledge="#c9a45c", text="#a8a097"),
    "light": dict(edge="#c8b089", fur0="#fffdf8", fur1="#f6ecdc", fur2="#e8d6b8", tip="#dcb98a", line="#86621c",
                  shadow="#5d4a2a", shadow_op=".18", ledge="#86621c", text="#5d5560"),
}


def _defs(p):
    return (
        "<defs>"
        '<radialGradient id="fur" cx=".45" cy=".35" r=".75">'
        f'<stop offset="0" stop-color="{p["fur0"]}"/><stop offset=".7" stop-color="{p["fur1"]}"/>'
        f'<stop offset="1" stop-color="{p["fur2"]}"/></radialGradient>'
        '<linearGradient id="ear" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{p["fur1"]}"/><stop offset=".55" stop-color="{p["fur2"]}"/>'
        f'<stop offset="1" stop-color="{p["tip"]}"/></linearGradient>'
        '<radialGradient id="eye" cx=".4" cy=".35" r=".7"><stop offset="0" stop-color="#2a2320"/>'
        '<stop offset=".75" stop-color="#0d0a0a"/><stop offset="1" stop-color="#1c1410"/></radialGradient>'
        '<radialGradient id="nose" cx=".4" cy=".3" r=".8"><stop offset="0" stop-color="#3a3131"/>'
        '<stop offset="1" stop-color="#0c0909"/></radialGradient>'
        '<linearGradient id="gold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f0d9a4"/>'
        '<stop offset=".5" stop-color="#c9a45c"/><stop offset="1" stop-color="#8a6a2c"/></linearGradient>'
        '<filter id="soft" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="6"/></filter>'
        "</defs>"
    )


def _ear(p, side, x, seed):
    """Long floppy ear hanging from the head side. side = -1 left, +1 right."""
    # teardrop with wavy fringe at the bottom
    cx = x + side * 16
    d = fluff(cx, 176, 27, 76, 18, 0.11, seed=seed)
    fringe = fluff(cx + side * 2, 236, 24, 18, 9, 0.22, seed=seed + 3, start=0.1, sweep=math.pi - 0.2, closed=False)
    return (f'<g class="ear{"L" if side < 0 else "R"}">'
            f'<path d="{d}" fill="url(#ear)" stroke="{p["edge"]}" stroke-width="1.2"/>'
            + strands(cx, 190, 20, 60, 18, seed + 7, length=(12, 24), color=p["tip"], width=1.3, opacity=.6)
            + "</g>")


def _face(p, v):
    """Eyes, nose, crooked smile. v controls eye style per concept."""
    ey, ex = 144, 34
    er = v["eye_r"]
    out = '<g class="face">'
    # brow fur
    out += (f'<g fill="none" stroke="{p["fur2"]}" stroke-width="2" stroke-linecap="round" opacity=".8">'
            f'<path d="M{240-ex-16} {ey-er-9} q12 -8 26 -2"/><path d="M{240+ex-10} {ey-er-11} q12 -6 26 2"/></g>')
    for sx in (-1, 1):
        x = 240 + sx * ex
        out += f'<g class="eye"><ellipse cx="{x}" cy="{ey}" rx="{er}" ry="{er*1.04:.1f}" fill="url(#eye)"/>'
        out += f'<ellipse cx="{x}" cy="{ey}" rx="{er+2.2:.1f}" ry="{er*1.04+2.2:.1f}" fill="none" stroke="#b49a7a" stroke-opacity=".35" stroke-width="1.2"/>'
        out += f'<circle cx="{x-er*0.32:.1f}" cy="{ey-er*0.36:.1f}" r="{er*0.32:.1f}" fill="#fff"/>'
        out += f'<circle cx="{x+er*0.34:.1f}" cy="{ey+er*0.30:.1f}" r="{er*0.13:.1f}" fill="#fff" fill-opacity=".9"/>'
        if v.get("sparkle"):
            out += f'<circle cx="{x+er*0.05:.1f}" cy="{ey-er*0.62:.1f}" r="{er*0.09:.1f}" fill="#fff" fill-opacity=".85"/>'
        out += "</g>"
    # muzzle puff
    out += f'<path d="{fluff(240, 184, 40, 27, 14, 0.14, seed=31)}" fill="{p["fur0"]}" stroke="{p["edge"]}" stroke-opacity=".45" stroke-width="1"/>'
    out += strands(240, 188, 34, 20, 18, 41, length=(6, 11), color=p["fur2"], width=1.1, opacity=.6)
    # blush
    out += f'<ellipse cx="{240-62}" cy="176" rx="13" ry="7" fill="#f2a5a5" opacity=".28"/>'
    out += f'<ellipse cx="{240+62}" cy="176" rx="13" ry="7" fill="#f2a5a5" opacity=".28"/>'
    # nose
    out += ('<path d="M226 166 C226 158 254 158 254 166 C254 174 246 180 240 180 C234 180 226 174 226 166 Z" fill="url(#nose)"/>'
            '<ellipse cx="234" cy="163" rx="5" ry="2.6" fill="#fff" fill-opacity=".55"/>')
    # crooked smile: left corner flat, right corner lifted
    out += ('<g class="smile" fill="none" stroke="#3a2a24" stroke-width="2.4" stroke-linecap="round">'
            '<path d="M240 180 V186"/>'
            '<path d="M240 186 Q233 192 226 189"/>'
            '<path class="smR" d="M240 186 Q250 191 260 180"/></g>')
    out += '<path class="tongue" d="M244 190 q5 7 11 1" fill="#ef8f9a" stroke="#c76b77" stroke-width="1" opacity=".0"/>'
    return out + "</g>"


def _head(p, v):
    out = '<g class="head">'
    out += _ear(p, -1, 168, 11) + _ear(p, 1, 312, 13)
    out += f'<path d="{fluff(240, 138, v["hx"], v["hy"], 26, 0.075, seed=5)}" fill="url(#fur)" stroke="{p["edge"]}" stroke-width="1.3"/>'
    out += strands(240, 130, v["hx"] - 10, v["hy"] - 12, v["fur_n"], 21, color=p["fur2"], opacity=.55)
    # signature wispy top tuft: flyaway strands rooted inside the fur
    r = _rng(77)
    tuft = ""
    for i in range(14):
        x = 200 + i * 6.2 + (next(r) - .5) * 5
        mid = 1 - abs(i - 6.5) / 7
        h = 8 + mid * 26 + next(r) * 16
        lean = (i - 6.5) * 2.2 + (next(r) - .5) * 8
        y0 = 80 - mid * 6
        wob = (next(r) - .5) * 14
        tuft += (f'<path d="M{x:.1f} {y0:.1f} C{x+wob:.1f} {y0-h*0.4:.1f} {x+lean-wob:.1f} {y0-h*0.75:.1f} '
                 f'{x+lean*1.4+wob*0.6:.1f} {y0-h:.1f}"/>')
    out += (f'<g class="tuft" fill="none" stroke="{p["fur0"]}" stroke-width="1.4" stroke-linecap="round" opacity=".85">{tuft}</g>'
            f'<g fill="none" stroke="{p["edge"]}" stroke-width=".7" stroke-opacity=".45">{tuft}</g>')
    out += f'<path d="{fluff(240, 84, 30, 11, 10, 0.2, seed=61)}" fill="{p["fur0"]}" opacity=".55"/>'
    out += _face(p, v)
    return out + "</g>"


def _collar(p):
    return (
        '<g class="collar">'
        '<path d="M192 222 Q240 240 288 222" fill="none" stroke="#e98fa6" stroke-width="7" stroke-linecap="round"/>'
        '<path d="M192 222 Q240 240 288 222" fill="none" stroke="#fff" stroke-opacity=".25" stroke-width="2" stroke-linecap="round"/>'
        '<g class="tag"><circle cx="240" cy="233" r="3" fill="none" stroke="url(#gold)" stroke-width="1.6"/>'
        '<circle cx="236" cy="246" r="9" fill="url(#gold)" stroke="#7a5c22" stroke-width=".8"/>'
        '<path d="M232 246 h8 M236 242 v8" stroke="#7a5c22" stroke-width="1" stroke-opacity=".6"/>'
        '<g transform="translate(249 245)"><circle r="2.2" fill="#f6d3dc"/>'
        + "".join(f'<ellipse cx="{4.2*math.cos(a):.1f}" cy="{4.2*math.sin(a):.1f}" rx="3" ry="2.2" '
                  f'transform="rotate({math.degrees(a):.0f} {4.2*math.cos(a):.1f} {4.2*math.sin(a):.1f})" fill="#f1a9bb"/>'
                  for a in [i * 2 * math.pi / 5 for i in range(5)])
        + '<circle r="1.8" fill="#f7e3a3"/></g></g></g>'
    )


def _paws(p):
    out = '<g class="paws">'
    for x in (198, 282):
        out += f'<path d="{fluff(x, 236, 20, 13, 9, 0.12, seed=x)}" fill="url(#fur)" stroke="{p["edge"]}" stroke-width="1.2"/>'
        out += (f'<g stroke="{p["fur2"]}" stroke-width="1.4" stroke-linecap="round">'
                f'<path d="M{x-6} 240 v5"/><path d="M{x+1} 241 v5"/><path d="M{x+8} 240 v5"/></g>')
    return out + "</g>"


def _tail(p):
    d = fluff(374, 206, 13, 30, 12, 0.22, seed=91)
    return (f'<g class="tail"><path d="{d}" fill="url(#fur)" stroke="{p["edge"]}" stroke-width="1.2" transform="rotate(38 374 206)"/>'
            + strands(374, 206, 9, 22, 8, 93, length=(8, 14), color=p["fur2"], opacity=.6)
            + "</g>")


VARIANTS = {
    "a": dict(hx=84, hy=77, eye_r=17, fur_n=36, sparkle=True),   # balanced, closest to photo
    "b": dict(hx=86, hy=78, eye_r=19, fur_n=30, sparkle=True),    # chibi, bigger eyes
    "c": dict(hx=78, hy=74, eye_r=12, fur_n=60, sparkle=False),   # shaggier, smaller eyes
}

STYLE = """
.peek{animation:peek 1.6s cubic-bezier(.2,.8,.2,1) .4s backwards}
.bob{transform-origin:240px 230px;animation:tilt 9s ease-in-out 2s infinite}
.eye{transform-box:fill-box;transform-origin:center;animation:blink 6s ease-in-out 2.5s infinite}
.smR{animation:smirk 9s ease-in-out 2s infinite}
.earL{transform-box:fill-box;transform-origin:50% 0;animation:earL 9s ease-in-out 2s infinite}
.earR{transform-box:fill-box;transform-origin:50% 0;animation:earR 9s ease-in-out 2s infinite}
.tail{transform-origin:358px 238px;animation:wag 1.9s ease-in-out infinite}
.tag{transform-origin:240px 231px;animation:swing 4.5s ease-in-out infinite}
.glint{animation:glint 9s ease-in-out 3s infinite;opacity:0}
@keyframes peek{from{transform:translate(46px,120px) rotate(12deg)}to{transform:none}}
@keyframes tilt{0%,30%,100%{transform:none}40%,62%{transform:rotate(-7deg)}72%{transform:rotate(2deg)}82%{transform:none}}
@keyframes blink{0%,44%,50%,100%{transform:none}47%{transform:scaleY(.08)}}
@keyframes smirk{0%,32%,100%{d:path('M240 186 Q250 191 260 180')}42%,64%{d:path('M240 186 Q252 189 263 175')}76%{d:path('M240 186 Q250 191 260 180')}}
@keyframes earL{0%,30%,100%{transform:none}40%,62%{transform:rotate(5deg)}}
@keyframes earR{0%,30%,100%{transform:none}40%,62%{transform:rotate(-3deg)}}
@keyframes wag{0%,100%{transform:rotate(-9deg)}50%{transform:rotate(9deg)}}
@keyframes swing{0%,100%{transform:rotate(-4deg)}50%{transform:rotate(4deg)}}
@keyframes glint{0%,40%,56%,100%{opacity:0}46%{opacity:.9}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def michi_svg(theme: str = "dark", variant: str = "peek") -> str:
    p = PALETTE[theme]
    v = VARIANTS["a" if variant == "peek" else variant]
    ledge_y = 246
    body = _defs(p)
    body += (f'<ellipse cx="240" cy="{ledge_y+2}" rx="150" ry="10" fill="{p["shadow"]}" '
             f'fill-opacity="{p["shadow_op"]}" filter="url(#soft)"/>')
    figure = _tail(p) + _head(p, v) + _collar(p) + _paws(p)
    if variant == "peek":
        body += (f'<clipPath id="above"><rect x="0" y="0" width="{W}" height="{ledge_y+16}"/></clipPath>'
                 f'<g clip-path="url(#above)"><g class="peek"><g class="bob">{figure}</g></g></g>')
        # tiny gold glint near the tag, appears once per cycle
        body += ('<g class="glint" fill="#f0d9a4"><path d="M262 228 l2 -7 l2 7 l7 2 l-7 2 l-2 7 l-2 -7 l-7 -2 z"/></g>')
    else:
        body += figure
    body += (
        f'<defs><linearGradient id="ledge" x1="40" x2="{W-40}" y1="0" y2="0" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{p["ledge"]}" stop-opacity="0"/><stop offset=".5" stop-color="{p["ledge"]}" stop-opacity=".75"/>'
        f'<stop offset="1" stop-color="{p["ledge"]}" stop-opacity="0"/></linearGradient></defs>'
        f'<path d="M40 {ledge_y+16} H{W-40}" stroke="url(#ledge)" stroke-width="1.2"/>'
    )
    title = "Michi, a small fluffy white dog, peeking over a ledge with a crooked smile"
    style = STYLE if variant == "peek" else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {14} {W} {H-14}" width="{W}" height="{H-14}" '
            f'role="img" aria-label="{escape(title)}"><title>{escape(title)}</title><style>{style}</style>{body}</svg>\n')
