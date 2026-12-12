#!/usr/bin/env python3
"""The roadmap tree (v1.58): writes the <div class="rm-tree">…</div> block of src/panel_public.html.
A tall blue tree of light, drawn after the author's concept: it stands to the right of the four steps and runs their whole
height (the rocks at the level of step 4, the crown at Now). A ribbon trunk bending twice, branches that thin out into curls,
pale leaves with a blue glow, glowing drop-shaped fruit (ten of them carry the collection's portraits: class apple +
image[data-apple], as before), rocks at the foot, fireflies and star dust that twinkle (CSS). Everything is generated here
with a seeded random, so the picture is the same on every run. Run: python3 tools/roadmap_tree.py  (rewrites the block)."""
import math, random, re, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
W, H = 660, 1400
rng = random.Random(11)

# ---------- curves ----------
def bez(p0, p1, p2, p3, t):
    u = 1 - t
    return (u * u * u * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t * t * t * p3[0],
            u * u * u * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t * t * t * p3[1])

def catmull(points, n=12):
    """A smooth curve through the points: Catmull-Rom turned into cubic segments, sampled n times each. Returns [(x, y)]."""
    pts = [points[0]] + list(points) + [points[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        for k in range(n):
            out.append(bez(p1, c1, c2, p2, k / n))
    out.append(points[-1])
    return out

def cubic(p0, p1, p2, p3, n=18):
    return [bez(p0, p1, p2, p3, k / n) for k in range(n + 1)]

def normals(pts):
    out = []
    for i, p in enumerate(pts):
        a = pts[max(0, i - 1)]; b = pts[min(len(pts) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1
        out.append((-dy / L, dx / L))
    return out

def ribbon(pts, w0, w1, ease=1.0):
    """A closed path around the curve: width w0 at the start, w1 at the end (eased)."""
    ns = normals(pts); n = len(pts) - 1; left, right = [], []
    for i, (p, nv) in enumerate(zip(pts, ns)):
        t = (i / n) ** ease; w = (w0 + (w1 - w0) * t) / 2
        left.append((p[0] + nv[0] * w, p[1] + nv[1] * w)); right.append((p[0] - nv[0] * w, p[1] - nv[1] * w))
    seq = left + right[::-1]
    return 'M' + ' L'.join('%.1f %.1f' % q for q in seq) + ' Z'

def polyline(pts):
    return 'M' + ' L'.join('%.1f %.1f' % q for q in pts)

def offset(pts, d):
    ns = normals(pts)
    return [(p[0] + nv[0] * d, p[1] + nv[1] * d) for p, nv in zip(pts, ns)]

def tangent(pts, i):
    a = pts[max(0, i - 1)]; b = pts[min(len(pts) - 1, i + 1)]
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))

# ---------- the trunk ----------
TRUNK = catmull([(330, 1300), (312, 1150), (292, 1000), (328, 860), (360, 720), (330, 590), (298, 470), (330, 340), (348, 210), (328, 96)], 9)
TRUNK_W = (132, 14)
trunk_path = ribbon(TRUNK, TRUNK_W[0], TRUNK_W[1], 0.8)
def wavy(d, phase, amp):
    ns = normals(TRUNK); out = []
    for i, (p, nv) in enumerate(zip(TRUNK, ns)):
        t = i / (len(TRUNK) - 1); dd = d * (1 - 0.8 * t) + math.sin(i * 0.38 + phase) * amp * (1 - 0.6 * t)
        out.append((p[0] + nv[0] * dd, p[1] + nv[1] * dd))
    return out
veins = [polyline(wavy(d, ph, a)[:-4]) for d, ph, a in ((-40, 0.3, 7), (-18, 1.4, 6), (2, 2.6, 5), (22, 0.9, 6), (42, 2.0, 7))]
ROOTS = []
for (dx, dy, w) in ((-1, 0, 30), (1, 0, 34), (-0.55, 0.3, 22), (0.6, 0.35, 24)):
    base = (330 + dx * 30, 1290)
    pts = cubic(base, (base[0] + dx * 60, 1312), (base[0] + dx * 130, 1330 + dy * 20), (base[0] + dx * 190, 1352 + dy * 30), 8)
    ROOTS.append(ribbon(pts, w, 6, 0.9))

# ---------- the branches: (t on the trunk, side, length, lift, curl) ----------
def point_on(pts, t):
    i = min(len(pts) - 1, int(t * (len(pts) - 1))); return pts[i]

BRANCH_SPECS = [
    (0.17, +1, 265, 0.7, True), (0.23, -1, 285, 0.75, True), (0.31, +1, 300, 0.8, True), (0.38, -1, 270, 0.85, False),
    (0.45, +1, 245, 0.9, True), (0.52, -1, 285, 0.8, True), (0.59, +1, 265, 0.9, False), (0.66, -1, 235, 1.0, True),
    (0.73, +1, 215, 1.05, True), (0.80, -1, 195, 1.1, False), (0.87, +1, 160, 1.2, True), (0.93, -1, 135, 1.35, True), (0.98, +1, 100, 1.7, False),
]
branches = []  # dicts: pts, path, curl, t, side, len, end
def add_branch(p0, side, length, lift, t, curl, w0, n=12):
    p1 = (p0[0] + side * length * 0.3, p0[1] + length * 0.08)
    p2 = (p0[0] + side * length * 0.58, p0[1] - length * lift * 0.62)
    p3 = (p0[0] + side * length * 0.9, p0[1] - length * lift * 0.82)
    pts = cubic(p0, p1, p2, p3, n)
    b = {'pts': pts, 'path': ribbon(pts, w0, 3, 0.7), 'side': side, 't': t, 'len': length, 'end': p3}
    if curl:
        ang0 = math.radians(tangent(pts, len(pts) - 1)); cx, cy = p3; sp = []
        for k in range(14):
            a = ang0 - side * (k / 13) * math.pi * 1.7; r = 12 - k * 0.6
            sp.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
        dx, dy = cx - sp[0][0], cy - sp[0][1]; b['curl'] = polyline([(x + dx, y + dy) for x, y in sp])
    branches.append(b); return b
for (t, side, length, lift, curl) in BRANCH_SPECS:
    p0 = point_on(TRUNK, t)
    w_here = TRUNK_W[0] + (TRUNK_W[1] - TRUNK_W[0]) * (t ** 0.8)
    b = add_branch((p0[0] + side * w_here * 0.25, p0[1]), side, length, lift, t, curl, max(10, w_here * 0.3))
    # a side branch halfway, turning up: the crown spreads
    i = int(0.5 * (len(b['pts']) - 1)); q = b['pts'][i]
    up = 1 if rng.random() < 0.65 else -1
    add_branch(q, side * (1 if up > 0 else -1) if rng.random() < 0.3 else side, length * 0.55, lift * 1.6, t, rng.random() < 0.6, 7, 9)
# twigs off the branches, for leaves
twigs = []
for b in branches:
    pts = b['pts']
    for k in range(1):
        t = 0.6 + k * 0.3 + rng.uniform(-0.05, 0.05)
        i = int(t * (len(pts) - 1)); p = pts[i]; ang = math.radians(tangent(pts, i))
        side = 1 if rng.random() < 0.5 else -1
        L = 34 + rng.uniform(-8, 14)
        a2 = ang + side * math.radians(55)
        q1 = (p[0] + math.cos(a2) * L * 0.5, p[1] + math.sin(a2) * L * 0.5 - 6)
        q2 = (p[0] + math.cos(a2) * L, p[1] + math.sin(a2) * L - 16)
        tp = cubic(p, q1, q1, q2, 5)
        twigs.append({'pts': tp, 'path': ribbon(tp, 4, 1.5)})

# ---------- leaves ----------
LEAF = 'M0 0 C4 -7 13 -9 22 0 C13 9 4 7 0 0 Z'
leaves = []
def put_leaves(pts, n, size, t0=0.25):
    for k in range(n):
        t = t0 + (1 - t0) * (k + rng.random() * 0.7) / n
        i = min(len(pts) - 1, int(t * (len(pts) - 1))); p = pts[i]
        ang = tangent(pts, i); side = 1 if k % 2 else -1
        rot = ang + side * (62 + rng.uniform(-20, 20))
        if math.sin(math.radians(rot)) > 0.35: rot = ang - side * (62 + rng.uniform(-20, 20))  # leaves reach up, not down
        s_ = size * (1.05 - 0.4 * t) * rng.uniform(0.85, 1.15)
        leaves.append((p[0], p[1], rot, s_ / 22))
for b in branches:
    put_leaves(b['pts'], 4 + int(b['len'] / 34), 48 + (1 - b['t']) * 6)
for tw in twigs:
    put_leaves(tw['pts'], 3, 34, 0.3)
# a few leaves on the crown's top
top = TRUNK[-1]
for k in range(6):
    leaves.append((top[0] + rng.uniform(-16, 16), top[1] + rng.uniform(-4, 24), -90 + rng.uniform(-55, 55), 2.0))

# ---------- fruit: ten portraits on the branches, a few plain drops ----------
APPLES = [98, 100, 99, 1, 2, 7, 8, 5, 6, 3]
fruit_pos = []
order = [0, 3, 4, 7, 8, 11, 12, 15, 16, 19]  # which branches carry a portrait (main branches, spread over the height)
for idx in order:
    b = branches[idx]; pts = b['pts']
    t = 0.78 if (idx // 4) % 2 else 0.6
    i = int(t * (len(pts) - 1)); p = pts[i]
    fruit_pos.append((p[0] + b['side'] * 6, p[1] + 50))
DROPS = []
for b in (branches[2], branches[6], branches[10], branches[14], branches[18], branches[22]):
    p = b['end']; DROPS.append((p[0] - b['side'] * 26, p[1] + 30))
DROPS += [(TRUNK[int(0.3 * len(TRUNK))][0] + 76, TRUNK[int(0.3 * len(TRUNK))][1] - 60), (TRUNK[int(0.62 * len(TRUNK))][0] - 84, TRUNK[int(0.62 * len(TRUNK))][1] - 40)]

R = 21  # the portrait's radius inside a fruit
DROP = 'M0 -48 C12 -32 23 -18 23 -4 A23 23 0 1 1 -23 -4 C-23 -18 -12 -32 0 -48 Z'
def fruit(i, n, cx, cy):
    return ('<a class="apple" href="#/nft" aria-label="Portrait %d of the collection" transform="translate(%.1f %.1f)">'
            '<circle class="fruit-halo" cx="0" cy="0" r="48"/>'
            '<path d="M0 -48 C-2 -56 -6 -60 -10 -64" fill="none" stroke="#9bd0ff" stroke-width="2" stroke-linecap="round" opacity=".8"/>'
            '<path class="fruit-skin" d="%s"/>'
            '<image data-apple="%d" x="%d" y="%d" width="%d" height="%d" clip-path="url(#rmA%d)" preserveAspectRatio="xMidYMid slice"/>'
            '<circle class="fruit-ring" cx="0" cy="0" r="%d"/>'
            '<ellipse cx="-9" cy="-11" rx="5" ry="7.5" fill="#fff" opacity=".35" transform="rotate(-25 -9 -11)"/></a>') % (
        n, cx, cy, DROP, n, -R, -R, 2 * R, 2 * R, i, R)

clips = ''.join('<clipPath id="rmA%d"><circle cx="0" cy="0" r="%d"/></clipPath>' % (i, R) for i in range(len(APPLES)))
apples_svg = ''.join(fruit(i, n, cx, cy) for i, (n, (cx, cy)) in enumerate(zip(APPLES, fruit_pos)))
drops_svg = ''.join('<g class="drop" transform="translate(%.1f %.1f) scale(.6)"><circle class="fruit-halo" cx="0" cy="0" r="30"/><path class="fruit-skin" d="%s"/><ellipse cx="-6" cy="-10" rx="3.5" ry="6" fill="#fff" opacity=".35" transform="rotate(-25 -6 -10)"/></g>' % (x, y, DROP) for x, y in DROPS)

# ---------- rocks, fireflies, dust ----------
ROCKS = [
    ('M0 1400 L0 1300 L70 1262 L150 1286 L184 1400 Z', '#0a1836'), ('M120 1400 L110 1250 L196 1196 L292 1226 L330 1400 Z', '#0e2246'),
    ('M280 1400 L286 1232 L372 1198 L470 1240 L494 1400 Z', '#0b1c3c'), ('M430 1400 L456 1290 L540 1262 L600 1300 L600 1400 Z', '#0a1836'),
    ('M180 1400 L192 1310 L282 1276 L360 1300 L392 1400 Z', '#132b58'), ('M60 1400 L80 1340 L160 1330 L190 1400 Z', '#0d2048'), ('M540 1400 L556 1318 L620 1290 L660 1312 L660 1400 Z', '#0b1c3c'),
]
def rock_top(d):
    pts = [tuple(map(float, q.split())) for q in d.replace('M', '').replace('Z', '').split(' L')]
    top = sorted(pts, key=lambda q: q[1])[:3]; top.sort(key=lambda q: q[0])
    return 'M' + ' L'.join('%.0f %.0f' % q for q in top)
rocks_svg = ''.join('<path d="%s" fill="%s" stroke="#3d6fc4" stroke-width="1" stroke-opacity=".5"/><path d="%s" fill="none" stroke="#8fc6ff" stroke-width="1.6" stroke-opacity=".55" stroke-linejoin="round"/>' % (d, c, rock_top(d)) for d, c in ROCKS)
grass = []
for k in range(26):
    x = 20 + rng.random() * 620; y = 1290 + rng.random() * 70; h = 10 + rng.random() * 18; lean = rng.uniform(-9, 9)
    grass.append('<path d="M%.1f %.1f q%.1f %.1f %.1f %.1f" stroke="#6fb8ff" stroke-width=".9" fill="none" opacity=".5" stroke-linecap="round"/>' % (x, y, lean * 0.4, -h * 0.55, lean * 1.6, -h))
grass_svg = ''.join(grass)

fire = []
for k in range(64):
    r = rng.random()
    if r < 0.55:  # near a branch or the trunk
        b = branches[rng.randrange(len(branches))]; p = b['pts'][rng.randrange(len(b['pts']))]
        x, y = p[0] + rng.uniform(-30, 30), p[1] + rng.uniform(-40, 26)
    elif r < 0.75:
        p = TRUNK[rng.randrange(len(TRUNK))]; x, y = p[0] + rng.uniform(-70, 70), p[1] + rng.uniform(-30, 30)
    else:
        x, y = rng.uniform(10, W - 10), rng.uniform(40, 1360)
    size = 1.0 + rng.random() * 1.6; white = rng.random() < 0.35
    fire.append('<g class="rm-light%s" style="animation-delay:%.1fs;animation-duration:%.1fs"><circle class="halo" cx="%.1f" cy="%.1f" r="%.1f"/><circle class="core" cx="%.1f" cy="%.1f" r="%.1f"/></g>' % (
        ' white' if white else '', rng.random() * 4, 2.6 + rng.random() * 2.8, x, y, size * 3.4, x, y, size))
fire_svg = ''.join(fire)
dust = []
for k in range(110):
    x, y = rng.uniform(4, W - 4), rng.uniform(10, 1300)
    dust.append('<circle cx="%.1f" cy="%.1f" r="%.1f" opacity="%.2f"/>' % (x, y, 0.5 + rng.random() * 1.1, 0.2 + rng.random() * 0.5))
dust_svg = '<g class="rm-dust" fill="#cfe6ff">' + ''.join(dust) + '</g>'

leaf_svg = ''.join('<use href="#rmLeaf" transform="translate(%.1f %.1f) rotate(%.1f) scale(%.2f)"/>' % l for l in leaves)
branch_svg = ''.join('<path d="%s"/>' % b['path'] for b in branches) + ''.join('<path d="%s"/>' % t['path'] for t in twigs)
curl_svg = ''.join('<path d="%s"/>' % b['curl'] for b in branches if 'curl' in b)
vein_svg = ''.join('<path d="%s"/>' % v for v in veins)

SVG = '''      <div class="rm-tree">
      <svg id="rmTree" class="rm-tree-svg" viewBox="0 0 %d %d" preserveAspectRatio="xMidYMax meet" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="The roadmap as a tree of light: rocks at step 4, the crown at Now, the collection's portraits as glowing fruit">
        <defs>
          <radialGradient id="rmNight" cx=".5" cy=".62" r=".62"><stop offset="0" stop-color="#0c2452" stop-opacity=".95"/><stop offset=".55" stop-color="#071634" stop-opacity=".75"/><stop offset="1" stop-color="#050b1c" stop-opacity="0"/></radialGradient>
          <linearGradient id="rmBark" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#0a2360"/><stop offset=".28" stop-color="#1e5fd6"/><stop offset=".5" stop-color="#7fc4ff"/><stop offset=".72" stop-color="#1b4fbe"/><stop offset="1" stop-color="#071a4a"/></linearGradient>
          <linearGradient id="rmBranch" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8ccfff"/><stop offset=".5" stop-color="#2f74e8"/><stop offset="1" stop-color="#0d2f7a"/></linearGradient>
          <radialGradient id="rmLeafFill" cx=".35" cy=".4" r=".8"><stop offset="0" stop-color="#ffffff"/><stop offset=".55" stop-color="#d9f0ff"/><stop offset="1" stop-color="#8fcbff"/></radialGradient>
          <radialGradient id="rmFruit" cx=".38" cy=".3" r=".8"><stop offset="0" stop-color="#bfe9ff"/><stop offset=".45" stop-color="#3d8cff"/><stop offset="1" stop-color="#0a2a8a"/></radialGradient>
          <radialGradient id="rmFruitHalo" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#7fc6ff" stop-opacity=".7"/><stop offset=".5" stop-color="#3d8cff" stop-opacity=".22"/><stop offset="1" stop-color="#3d8cff" stop-opacity="0"/></radialGradient>
          <filter id="rmGlow" x="-30%%" y="-30%%" width="160%%" height="160%%"><feGaussianBlur stdDeviation="10"/></filter>
          <filter id="rmGlowSoft" x="-30%%" y="-30%%" width="160%%" height="160%%"><feGaussianBlur stdDeviation="4"/></filter>
          <symbol id="rmLeaf" overflow="visible"><path d="%s" fill="url(#rmLeafFill)" stroke="#e8f6ff" stroke-width=".6" stroke-opacity=".7"/><path d="M2 0 L19 0" stroke="#9fd3ff" stroke-width=".8" opacity=".6"/></symbol>
          %s
        </defs>
        <rect x="0" y="0" width="%d" height="%d" fill="url(#rmNight)"/>
        %s
        <g class="rocks-back" opacity=".85">%s</g>
        <use href="#rmWood" filter="url(#rmGlow)" opacity=".6"/>
        <g id="rmWood"><g class="roots" fill="url(#rmBark)">%s</g><g class="branches" fill="url(#rmBranch)">%s</g><path class="trunk" d="%s" fill="url(#rmBark)"/></g>
        <g class="veins" fill="none" stroke="#bfe6ff" stroke-width="2.2" stroke-linecap="round" opacity=".5">%s</g>
        <g class="curls" fill="none" stroke="#8ccfff" stroke-width="2.4" stroke-linecap="round">%s</g>
        <use href="#rmLeaves" filter="url(#rmGlowSoft)" opacity=".75"/>
        <g id="rmLeaves" class="leaves">%s</g>
        <g class="drops">%s</g>
        %s
        <g class="rocks-front">%s%s</g>
        <g class="fire">%s</g>
      </svg>
      <span class="rm-tree-note">From the rocks to the crown · the fruit is the collection</span>
      </div>
''' % (W, H, LEAF, clips, W, H, dust_svg, rocks_svg, ''.join('<path d="%s"/>' % r for r in ROOTS), branch_svg, trunk_path, vein_svg, curl_svg, leaf_svg, drops_svg, apples_svg, rocks_svg, grass_svg, fire_svg)

def main():
    p = ROOT / 'src' / 'panel_public.html'
    s = p.read_text(encoding='utf-8')
    new, n = re.subn(r'      <div class="rm-tree">\n.*?      </div>\n', lambda m: SVG, s, count=1, flags=re.S)
    assert n == 1, 'the rm-tree block was not found'
    p.write_text(new, encoding='utf-8')
    print('tree block rewritten:', len(SVG), 'chars;', len(leaves), 'leaves,', len(branches), 'branches')

if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == 'preview':
        html = '<!doctype html><meta charset="utf-8"><style>body{margin:0;background:#0b110f;display:grid;grid-template-columns:1fr 520px;gap:40px;padding:40px}.rm-tree{position:relative;height:1500px}.rm-tree svg{position:absolute;inset:0;width:100%;height:100%}' + open(ROOT / 'src' / 'panel_public.css').read().split('/* v1.57')[0][-0:] + '</style><div></div>' + SVG
        (ROOT / 'shots' / 'tree_preview.html').write_text(html, encoding='utf-8'); print('preview written')
    else:
        main()
