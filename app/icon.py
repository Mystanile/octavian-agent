"""Draws icon.svg: Octavian flat, as he looks now. A dark orb with gold light and eight tentacles that sweep round him like rings."""
import math
from pathlib import Path

C, R, TILT, FLAT = 512, 226, math.radians(16), 0.40
GOLD, PALE, SILVER, WHITE, DARK = '#DD9F33', '#FFE9AE', '#9FA6B4', '#EEF1F6', '#0B0A0D'


def place(angle, r):
    x, y = r * math.cos(angle), r * math.sin(angle) * FLAT
    return C + x * math.cos(TILT) - y * math.sin(TILT), C + x * math.sin(TILT) + y * math.cos(TILT)


def tentacle(n, steps=150):
    """Pieces of one tentacle, as (is it in front, outline). It leaves the orb, bends into the ring and tapers to a point."""
    start, turn = math.radians(45 * n + 20), math.radians(150)
    path = []
    for i in range(steps + 1):
        t = i / steps
        path.append((start + turn * t, R * (0.90 + 0.84 * (1 - (1 - t) ** 2.1)), 20 * (1 - t) ** 0.75 + 0.6))
    pieces, now = [], []
    for i, (a, r, w) in enumerate(path):
        x, y = place(a, r)
        x2, y2 = place(*path[min(i + 1, steps)][:2]); x1, y1 = place(*path[max(i - 1, 0)][:2])
        d = math.hypot(x2 - x1, y2 - y1)
        nx, ny = -(y2 - y1) / d, (x2 - x1) / d
        front = math.sin(a) > 0
        if now and front != now[0]: pieces.append(now); now = [front, now[1][-3:]]
        if not now: now = [front, []]
        now[1].append((x + nx * w, y + ny * w, x - nx * w, y - ny * w))
    return [(f, pts) for f, pts in pieces + [now] if len(pts) > 1]


def shape(pts, color, k=1.0, more=0):
    """The outline of a piece, k times as wide and `more` wider on each side."""
    left, right = [], []
    for x1, y1, x2, y2 in pts:
        mx, my, d = (x1 + x2) / 2, (y1 + y2) / 2, math.hypot(x1 - x2, y1 - y2) or 1
        g = k + 2 * more / d
        left.append((mx + (x1 - x2) / 2 * g, my + (y1 - y2) / 2 * g)); right.append((mx - (x1 - x2) / 2 * g, my - (y1 - y2) / 2 * g))
    return f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in left + right[::-1])}Z" fill="{color}"/>'


back, front = [], []
for n in range(8):
    main, light = (GOLD, PALE) if n % 2 == 0 else (SILVER, WHITE)
    for i, (is_front, pts) in enumerate(tentacle(n)):
        art = shape(pts, DARK, 1, 7) + shape(pts, main) + shape(pts, light, 0.30)
        if i == 0:                                     # the joint: a dark socket with a gold rim
            x, y = (pts[0][0] + pts[0][2]) / 2, (pts[0][1] + pts[0][3]) / 2
            art = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="33" fill="{DARK}" stroke="{GOLD}" stroke-width="6"/>' + shape(pts, DARK, 1, 7) + f'<circle cx="{x:.1f}" cy="{y:.1f}" r="20" fill="{main}"/>' + shape(pts, main) + shape(pts, light, 0.30)
        (front if is_front else back).append((max(p[1] for p in pts), art))
layer = lambda parts: ''.join(art for _, art in sorted(parts))


def vein(points, width, color):
    """A smooth line through the points that swells and thins, like light moving under glass."""
    P = [points[0]] + points + [points[-1]]
    line = []
    for i in range(1, len(P) - 2):
        for j in range(24):
            t = j / 24
            line.append(tuple(0.5 * (2 * P[i][k] + (P[i + 1][k] - P[i - 1][k]) * t + (2 * P[i - 1][k] - 5 * P[i][k] + 4 * P[i + 1][k] - P[i + 2][k]) * t * t
                                     + (3 * P[i][k] - P[i - 1][k] - 3 * P[i + 1][k] + P[i + 2][k]) * t ** 3) for k in (0, 1)))
    out, n = [], len(line) - 1
    for i in range(n):
        (x, y), (u, v) = line[i], line[i + 1]
        d, w = math.hypot(u - x, v - y) or 1, width * math.sin(math.pi * i / n) ** 0.6 * (0.72 + 0.28 * math.sin(9 * i / n + width)) + 0.5
        out.append((x - (v - y) / d * w, y + (u - x) / d * w, x + (v - y) / d * w, y - (u - x) / d * w))
    return shape(out, color)


VEINS = [([(300, 455), (352, 408), (420, 420), (470, 366), (540, 372), (584, 326), (650, 330)], 15),
         ([(470, 366), (452, 330), (488, 300), (540, 296)], 9),
         ([(352, 408), (356, 366), (398, 336)], 7),
         ([(420, 420), (452, 470), (520, 456), (566, 500), (640, 478), (690, 510), (745, 500)], 14),
         ([(540, 372), (580, 408), (640, 400), (676, 432), (735, 420)], 11),
         ([(566, 500), (560, 540), (590, 575)], 7),
         ([(400, 700), (450, 684), (500, 712), (560, 700), (620, 716)], 10)]
veins = ''.join(vein(p, w, GOLD) for p, w in VEINS) + ''.join(vein(p, w * 0.38, PALE) for p, w in VEINS)

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">
<defs><clipPath id="orb"><circle cx="{C}" cy="{C}" r="{R}"/></clipPath></defs>
<rect x="100" y="100" width="824" height="824" rx="186" fill="#17131B"/>
<g>{layer(back)}</g>
<circle cx="{C}" cy="{C}" r="{R + 9}" fill="{DARK}"/><circle cx="{C}" cy="{C}" r="{R}" fill="#0E0C10"/>
<g clip-path="url(#orb)">{veins}</g>
<circle cx="{C}" cy="{C}" r="{R - 3}" fill="none" stroke="{GOLD}" stroke-width="6"/>
<g>{layer(front)}</g>
</svg>'''
Path(__file__).with_name('icon.svg').write_text(svg)
