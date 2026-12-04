"""boss2_asgard_hel: Hel, Queen of Niflheim, redrawn at Calamity scale (210 x 270).

Split goddess on a cracked ice-and-bone throne-base. Left: a pale woman in a violet-and-silver silk gown with embroidery, a black-thorn crown and long wind-torn
black hair. Right: a rotted skeleton (skull half-face with a glowing cold-blue socket, exposed ribs, bone arm) in tattered grey cloth, holding a bone scythe.
A necklace of tiny skulls, a spectral soul-flame in the living hand and a swirl of soul wisps. 8-tone hue-shifted ramps, cold rim light, selective outline. Deterministic.
"""
import math
import random
from .psprite import Canvas, hexc
from .art import _mask, quantize
from .boss2_zeus import (paint, grad, cyl, folds, strands, capsule, ell, disc, lerp, clamp, add_path, add_glow, LX, LY)


def _r(*h):
    return [hexc(x) for x in h]

SK = _r("#2e2440", "#52405e", "#7e6683", "#a98fa4", "#cdb5bd", "#e6d4d6", "#f6ece8", "#fffaf2")
GOWN = _r("#0c0818", "#1c1236", "#2e1f58", "#463282", "#6448a8", "#8466c8", "#a98ae0", "#d0b8f4")
SILV = _r("#1c1c2c", "#3a3c54", "#60647e", "#8e94ae", "#b8bed4", "#dde2ee", "#f2f5fc", "#ffffff")
BONE = _r("#1e1a22", "#3a323a", "#625a58", "#8e8478", "#b8ac98", "#d8ceb6", "#eee6d2", "#fffaea")
ROT = _r("#0c1014", "#1c262a", "#303e40", "#4a5a58", "#687874", "#8a9a92", "#aab8ac", "#c8d4c4")
RAG = _r("#07060c", "#12101c", "#1e1c2c", "#2c2a40", "#40405a", "#585a76", "#767a98", "#9a9ebc")
HAIR = _r("#04030a", "#0c0a1a", "#18142e", "#282248", "#3c3468", "#564a8c", "#7a6cb0", "#a8a0dc")
ICE = _r("#0a1a40", "#12306a", "#1c4c98", "#2e72c8", "#4aa0e8", "#80ccff", "#c0eeff", "#f4ffff")
FROST = _r("#0c1428", "#16264a", "#244070", "#38609a", "#5a8ac0", "#8ab8e0", "#bce0f4", "#e8f8ff")
GLOW = [hexc(x) for x in ("#2a2c90", "#2e5ad0", "#4aa0f0", "#90d4ff", "#d0f4ff", "#ffffff")]
RIM = (110, 170, 255)
BAYER = ((0.0, 0.5), (0.75, 0.25))
W, H = 210, 270
CX = 105


def gtone(i, x, y):
    if i > 0.80:
        return GLOW[5]
    if i > 0.62:
        return GLOW[4]
    if i > 0.46:
        return GLOW[3]
    if i > 0.30:
        return GLOW[2]
    if i > 0.17:
        return GLOW[1]
    if i > 0.06 and BAYER[y & 1][x & 1] < (i - 0.06) / 0.11 * 0.9:
        return GLOW[0]
    return None


def apply_energy(c, E, glow, core=0.46, only=None, avoid=None):
    for (x, y), i in E.items():
        if not (0 <= x < c.w and 0 <= y < c.h):
            continue
        if only is not None and (x, y) not in only:
            continue
        t = gtone(i, x, y)
        if t is None:
            continue
        empty = c.px[y * c.w + x][3] == 0
        if empty or i > core:
            if avoid is not None and (x, y) in avoid and not (i > core):
                continue
            c.set(x, y, t)
            if empty and i < 0.7:
                glow.add((x, y))


def line_cells(pts, r):
    cells = set()
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        n = int(max(abs(xb - xa), abs(yb - ya))) + 1
        for k in range(n + 1):
            cells |= disc(xa + (xb - xa) * k / n, ya + (yb - ya) * k / n, r)
    return cells


def boss_hel(frame, w=W, h=H):
    c = Canvas(w, h)
    f = frame % 4
    ph = f * math.pi / 2
    s1, s2 = math.sin(ph), math.cos(ph)
    dy = [0, -1, -2, -1][f]
    rng = random.Random(31 + f * 57)
    glow = set()
    HX, HY = CX + 1, 68 + dy
    sway = [0, 2, 0, -2][f]
    hsw = [0, 3, 1, -2][f]

    # ---------------- back soul mist (behind the figure)
    E = {}
    add_glow(E, CX + 36, HY - 2, 30, 0.2)           # cold halo of the dead eye
    add_glow(E, CX, 150, 70, 0.10)
    souls = []
    for k in range(7):
        a0 = k * 0.9 + ph * 0.5 + (k % 2) * 1.7
        pts = []
        for t in range(0, 41):
            tt = t / 40.0
            ang = a0 + tt * 2.6
            rx = 38 + 54 * tt
            pts.append((CX + math.cos(ang) * rx, 196 - tt * 70 + math.sin(ang) * 18 - (k * 5) % 9))
        if math.sin(a0) < 0.3:
            add_path(E, pts, 6.5 - (k % 3) * 0.8)
            souls.append(pts[-1])
    for kk in E:
        E[kk] *= 0.72
    apply_energy(c, E, glow, core=0.3)

    # ---------------- throne-base: cracked ice and bone mound
    rb = random.Random(5)
    top = []
    for x in range(6, 206, 6):
        tt = (x - 6) / 200.0
        base_y = 240 - 14 * math.sin(tt * math.pi)
        top.append((x, base_y - (rb.randint(2, 16) if (x // 6) % 3 == 0 else rb.randint(-2, 5))))
    mound = _mask([(4, 270)] + top + [(206, 270)])
    paint(c, mound, FROST, lambda x, y: 0.50 + 0.30 * ((x - 70) * LX + (y - 245) * LY) / 70.0 - 0.10 * clamp((y - 244) / 26.0)
          + (0.10 if abs(math.sin(x * 0.21 + y * 0.45)) < 0.12 else 0) - (0.2 if abs(math.sin(x * 0.13 - y * 0.33 + 1.0)) < 0.045 else 0), 0.10)
    for k in range(7):                                # bone ribs arching out of the ice
        bx = 18 + k * 29
        arc = [(bx + math.cos(a) * 17, 262 - math.sin(a) * 26 + 0) for a in [i * math.pi / 8 for i in range(0, 9)]]
        cells = line_cells(arc, 2.4) & _mask([(0, 215), (210, 215), (210, 270), (0, 270)])
        paint(c, cells, BONE, grad(cells, 0.5, 0.55), 0.10)
    for sx, sy, rr in ((24, 252, 6), (98, 258, 5), (178, 250, 6), (140, 262, 4)):    # buried skulls
        sk = disc(sx, sy, rr) | _mask([(sx - rr * .6, sy + rr * .5), (sx + rr * .6, sy + rr * .5), (sx + rr * .5, sy + rr * 1.25), (sx - rr * .5, sy + rr * 1.25)])
        paint(c, sk, BONE, lambda x, y, sx=sx, sy=sy, rr=rr: 0.55 + 0.35 * ((x - sx) * LX + (y - sy) * LY) / rr, 0.08)
        for ex in (-1, 1):
            c.set(sx + ex * rr * 0.4 - 1, sy, BONE[0]); c.set(sx + ex * rr * 0.4, sy, BONE[0]); c.set(sx + ex * rr * 0.4, sy - 1, BONE[0]); c.set(sx + ex * rr * 0.4 - 1, sy - 1, ICE[5])
    for (x, y) in list(mound):                         # frost glints on the lit crest
        if (x, y - 1) not in mound and (x * 7 + y) % 3 == 0:
            c.set(x, y, FROST[7])

    # ---------------- scythe haft (behind the body)
    px0, py0 = 170 + sway, 22
    px1, py1 = 176 - sway, 256
    haft = line_cells([(px0, py0), (px1, py1)], 2.6)
    paint(c, haft, BONE, lambda x, y: 0.28 + 0.34 * ((x - (px0 + (px1 - px0) * (y - py0) / (py1 - py0))) * LX) / 3 + (0.12 if (y // 7) % 3 == 0 else 0), 0.06)
    for yy in range(70, 230, 9):                       # wrapped leather bands
        for x in range(int(px0 + (px1 - px0) * (yy - py0) / (py1 - py0)) - 2, int(px0 + (px1 - px0) * (yy - py0) / (py1 - py0)) + 3):
            c.set(x, yy, RAG[2]); c.set(x, yy + 1, RAG[4])

    # ---------------- hair, back mass streaming left (wind) with torn strands
    hair_pts = [(HX + 4, HY - 32), (HX - 16, HY - 34), (HX - 38, HY - 30 + hsw), (HX - 62, HY - 20 + hsw * 2), (HX - 80, HY - 4 + hsw * 2), (HX - 58, HY - 4),
                (HX - 90, HY + 20 + hsw * 3), (HX - 56, HY + 14), (HX - 82, HY + 44 + hsw * 2), (HX - 50, HY + 32), (HX - 70, HY + 70 + hsw * 2), (HX - 40, HY + 54),
                (HX - 54, HY + 92 + hsw), (HX - 30, HY + 66), (HX - 30, HY + 100 + hsw), (HX - 12, HY + 70), (HX - 6, HY + 40), (HX + 8, HY + 24), (HX + 10, HY - 10)]
    hair = _mask(hair_pts)
    paint(c, hair, HAIR, strands(HX, HY - 8, 12, 0.5 + 0.15 * s1, ph, cells=hair, base=0.30), 0.08)
    # a few thin torn locks on the dead side
    for k in range(4):
        pts = [(HX + 12, HY - 26 + k * 3), (HX + 24 + k * 5, HY - 22 + k * 5 + hsw), (HX + 34 + k * 7, HY - 6 + k * 9 + hsw * 2), (HX + 32 + k * 6, HY + 12 + k * 12 + hsw)]
        lc = line_cells(pts, 1.2)
        paint(c, lc, HAIR, lambda x, y: 0.5 + 0.2 * (((x * 5 + y * 3) % 7) / 7.0), 0.0)

    # ---------------- skirt: left silk gown, right tattered rotted cloth
    def hemy(x):
        return 234 + 5 * math.sin(x * 0.08 + ph) + (3 if x < CX else 0)
    L = [(91, 142), (119, 142)]
    for t in range(1, 9):
        tt = t / 8.0
        x = 119 + 74 * tt ** 1.5
        L.append((x + (6 * s1 if tt > 0.5 else 0), 142 + (hemy(x) - 142) * tt ** 0.9))
    for x in range(192, 20, -4):
        tl = 0
        if x > CX:                                    # ragged tongues
            tl = 4 + 11 * abs(math.sin(x * 0.31 + 1.7)) + 4 * math.sin(x * 0.12 + ph * 1.0)
            tl = tl * (1 if int(x * 0.31 / math.pi) % 2 == 0 else 0.35)
        L.append((x, hemy(x) - 6 + tl))
    for t in range(8, 0, -1):
        tt = t / 8.0
        x = 91 - 74 * tt ** 1.5
        L.append((x - (7 * s1 if tt > 0.5 else 0), 142 + (hemy(x) - 142) * tt ** 0.9))
    skirt = _mask(L)
    sl = {p for p in skirt if p[0] < CX + 1}
    sr = skirt - sl
    fl = folds(100, 136, 17, ph * 0.5, 0.28, 0.34, sl, 0.5)
    paint(c, sl, GOWN, fl, 0.07)
    fr = folds(112, 136, 14, 1.3 + ph * 0.3, 0.24, 0.30, sr, 0.46)
    paint(c, sr, RAG, fr, 0.07)
    for (x, y) in sr:                                 # rot holes and frayed pale threads
        hv = (x * 73856093 ^ y * 19349663) & 0xFFFF
        if hv % 41 == 0 and y > 175:
            for (a, b) in ((0, 0), (1, 0), (0, 1), (1, 1), (-1, 0)):
                if (x + a, y + b) in sr:
                    c.set(x + a, y + b, RAG[0])
        elif hv % 29 == 0 and y > 165 and (x, y - 1) in sr:
            c.set(x, y, RAG[6])
    # silver embroidery: three vines on the silk, a silver hem band
    for v, (ang, pha) in enumerate(((0.55, 0.0), (0.12, 1.6), (-0.30, 3.1))):
        for t in range(10, 100):
            sx0 = 100 - math.sin(ang) * 0
            xx = 100 + math.sin(ang * (1 + t / 140.0)) * t * 1.4 - 8 * 0
            yy = 140 + t * 0.95
            off = 3.2 * math.sin(t * 0.22 + pha)
            px, py = int(xx + off) - int(t * 0.0), int(yy)
            if (px, py) in sl:
                c.set(px, py, SILV[5] if t % 6 else SILV[7]); c.set(px + 1, py, SILV[3])
                if t % 12 == 0 and (px - 3, py - 1) in sl:
                    c.set(px - 2, py - 1, SILV[6]); c.set(px - 3, py - 2, SILV[4]); c.set(px + 3, py + 1, SILV[4]); c.set(px + 2, py, SILV[6])
    for x in range(18, CX + 1):
        yb = int(hemy(x) - 6) - 1
        for k, tn in enumerate((SILV[2], SILV[5], SILV[3], SILV[1])):
            if (x, yb - k) in sl or k == 0:
                c.set(x, yb - 1 + k, tn)
        if x % 5 == 0:
            c.set(x, yb - 4, SILV[6]); c.set(x, yb - 5, SILV[4])
    for x in range(CX + 1, 192):                      # bony threads at the dead hem
        yb = int(hemy(x) - 6 + 4 + 11 * abs(math.sin(x * 0.31 + 1.7)) * 0.3)
        if (x, yb) in sr and x % 3 == 0:
            c.set(x, yb, BONE[4])

    # ---------------- torso
    to = _mask([(CX - 20, 94 + dy), (CX + 20, 94 + dy), (CX + 29, 100 + dy), (CX + 24, 118 + dy), (CX + 16, 140), (CX + 14, 150), (CX - 14, 150), (CX - 16, 140), (CX - 25, 118 + dy), (CX - 29, 100 + dy)])
    tl = {p for p in to if p[0] < CX + 1}
    tr = to - tl
    paint(c, tl, GOWN, folds(CX - 8, 92, 12, 0.5, 0.22, 0.34, tl, 0.58), 0.08)
    paint(c, tr, ROT, lambda x, y: 0.34 + 0.26 * ((x - CX) * LX) / 25.0 + 0.05 * math.sin(y * 0.8 + x * 0.5), 0.07)
    # ribcage: curved ribs outward and down from the spine
    for k in range(7):
        y0 = 100 + dy + k * 6.0
        rib = [(CX + 3 + a * 21, y0 + math.sin(a * 2.2) * 3 + a * a * 9) for a in [i / 8.0 for i in range(9)]]
        cells = line_cells(rib, 1.5) & tr
        paint(c, cells, BONE, grad(cells, 0.5, 0.58) if cells else (lambda x, y: .5), 0.08)
        for (x, y) in line_cells([(a, b + 2.4) for a, b in rib], 1.0) & tr - cells:
            c.set(x, y, ROT[0])
    spine = line_cells([(CX + 2, 94 + dy), (CX + 3, 148)], 2.0)
    paint(c, spine & to, BONE, lambda x, y: 0.5 + 0.3 * ((x - CX) * LX) / 2 + (0.14 if (y // 3) % 2 else -0.1), 0.06)
    # bodice: boned corset, silver lacing, collar of lace
    for y in range(110 + dy, 146, 4):
        for x in range(CX - 10, CX - 2):
            if (x, y) in tl and (x + y) % 2 == 0:
                c.set(x, y, SILV[4])
    for x in range(CX - 28, CX + 1):                  # bust line, shading
        if (x, 124 + dy) in tl:
            c.set(x, 124 + dy, lerp(c.get(x, 124 + dy), GOWN[1], 0.6))
    bel = _mask([(CX - 16, 138), (CX + 15, 138), (CX + 14, 146), (CX - 15, 146)])
    paint(c, bel, SILV, lambda x, y: 0.5 + 0.3 * ((y - 142) * LY) / 4 + 0.2 * (1 if (x // 3) % 2 else 0) * 0.5, 0.05)
    paint(c, disc(CX - 1, 142, 5), ICE, lambda x, y: 0.62 + 0.38 * ((x - CX) * LX + (y - 142) * LY) / 5, 0.05)
    c.set(CX - 2, 141, ICE[7])
    # collar neckline cut
    # ---------------- shoulders: left silk puff, right thorn pauldron
    lsh = ell(CX - 27, 100 + dy, 10, 8)
    paint(c, lsh, GOWN, folds(CX - 30, 96, 8, 0.2, 0.3, 0.4, lsh, 0.58), 0.08)
    for k in range(5):
        c.set(CX - 33 + k * 2, 96 + dy + k % 2, SILV[5])
    # ---------------- left arm (living): long hanging bell sleeve, pale hand holding a soul flame
    sh, el, wr = (CX - 28, 102 + dy), (CX - 50, 128 + dy), (CX - 62, 108 + dy)
    ua = capsule(sh, el, 8.5, 7.5)
    paint(c, ua, GOWN, cyl(sh, el, 8, 0.42, 0.55), 0.07)
    sl_ = _mask([(el[0] - 8, el[1] - 4), (el[0] + 8, el[1] - 6), (el[0] + 18 + 2 * s1, el[1] + 38), (el[0] + 4, el[1] + 44 + sway), (el[0] - 14, el[1] + 40 - sway), (el[0] - 22, el[1] + 24)])
    paint(c, sl_, GOWN, folds(el[0], el[1] - 8, 8, ph, 0.3, 0.32, sl_, 0.5), 0.07)
    for x in range(el[0] - 16, el[0] + 18):
        yy = int(el[1] + 40 + sway * (x - el[0]) / 20.0)
        if (x, yy) in sl_:
            c.set(x, yy, SILV[5]); c.set(x, yy - 1, SILV[3])
    fa = capsule(el, (wr[0], wr[1] + 2), 4.6, 3.6)
    paint(c, fa - sl_, SK, cyl(el, wr, 5, 0.45, 0.58), 0.07)
    hand = ell(wr[0], wr[1] - 3, 5.5, 4.5)
    paint(c, hand, SK, grad(hand, 0.4, 0.58), 0.08)
    for k in range(4):                                # fingers cupped upward
        c.line(wr[0] - 5 + k * 3, wr[1] - 6, wr[0] - 6 + k * 3 + (k > 1), wr[1] - 13 - (k % 2), SK[4])
    # ---------------- right arm (dead): bone, rotted shoulder, gripping the haft
    rsh, rel, rwr = (CX + 28, 102 + dy), (CX + 50, 124 + dy), (px0 + (px1 - px0) * 0.18 - 1, 98 + dy)
    for (a, b, r0) in ((rsh, rel, 3.4), (rel, rwr, 2.8)):
        bc = capsule(a, b, r0, r0 - 0.5)
        paint(c, bc, BONE, cyl(a, b, r0, 0.5, 0.55), 0.06)
    for jx, jy, jr in ((rel[0], rel[1], 4.2), (rsh[0], rsh[1], 5.5), (rwr[0], rwr[1], 3.4)):
        paint(c, disc(jx, jy, jr), BONE, lambda x, y, jx=jx, jy=jy, jr=jr: 0.55 + 0.38 * ((x - jx) * LX + (y - jy) * LY) / jr, 0.08)
    scrap = _mask([(rsh[0] - 8, rsh[1] - 6), (rsh[0] + 9, rsh[1] - 4), (rsh[0] + 10, rsh[1] + 16 + sway), (rsh[0] + 2, rsh[1] + 24), (rsh[0] - 6, rsh[1] + 12)])
    paint(c, scrap, RAG, folds(rsh[0], rsh[1] - 8, 6, ph, 0.3, 0.3, scrap, 0.42), 0.06)
    for k in range(5):                                # finger bones around the haft
        c.line(rwr[0] - 4 + k * 1, rwr[1] - 5 + k * 3, rwr[0] + 5, rwr[1] - 3 + k * 3, BONE[5])
        c.set(rwr[0] + 5, rwr[1] - 3 + k * 3, BONE[2])
    # thorn pauldron on the dead shoulder
    for k in range(5):
        a = math.radians(-100 + k * 28)
        base = (rsh[0] + math.cos(a) * 6, rsh[1] - 4 + math.sin(a) * 5)
        tip = (rsh[0] + math.cos(a) * (18 + (k % 2) * 6), rsh[1] - 4 + math.sin(a) * (16 + (k % 2) * 6))
        tc = capsule(base, tip, 2.8, 0.6)
        paint(c, tc, HAIR, cyl(base, tip, 2.8, 0.5, 0.5), 0.08)
        c.set(tip[0] - 1, tip[1] + 1, SILV[4])

    # ---------------- neck and head
    nk = _mask([(HX - 7, HY + 12), (HX + 7, HY + 12), (HX + 9, 96 + dy), (HX - 9, 96 + dy)])
    nl = {p for p in nk if p[0] < HX + 1}
    paint(c, nl, SK, lambda x, y: 0.34 + 0.1 * (y - HY - 12) / 20.0, 0.0)
    for y in range(HY + 12, 96 + dy):                 # exposed vertebrae on the dead side
        for x in range(HX + 1, HX + 8):
            if (x, y) in nk:
                c.set(x, y, BONE[3] if ((y - HY) // 3) % 2 else BONE[1])
    face = ell(HX, HY, 15, 19)
    fl_ = {p for p in face if p[0] < HX}
    fr_ = face - fl_
    def ffn(x, y):
        nx, ny = (x + .5 - HX) / 15.0, (y + .5 - HY) / 19.0
        v = 0.62 + 0.30 * (nx * LX + ny * LY) + 0.1 * math.sqrt(max(0, 1 - nx * nx - ny * ny)) - 0.04
        return v
    paint(c, fl_, SK, ffn, 0.08)
    def sfn(x, y):
        nx, ny = (x + .5 - HX) / 15.0, (y + .5 - HY) / 19.0
        v = 0.50 + 0.24 * (nx * LX + ny * LY) - 0.1
        if ny > 0.4:
            v -= 0.1
        return v
    paint(c, fr_, BONE, sfn, 0.07)
    for (x, y) in fr_:                                # rotted flesh patches creeping over the seam
        hv = (x * 2654435761 ^ y * 40503) & 0xFFFF
        if x < HX + 5 and hv % 5 < 2 and y < HY + 6:
            c.set(x, y, ROT[3 + hv % 3])
        if x > HX + 11 and hv % 6 == 0:
            c.set(x, y, ROT[2])
    for y in range(HY - 20, HY + 20):                 # a ragged seam shadow
        xs = HX + int(1.5 * math.sin(y * 0.8))
        if (xs, y) in face:
            c.set(xs, y, SK[1] if y % 3 else ROT[1])
    # living side: eye, lashes, brow, lips
    c.line(HX - 11, HY - 3, HX - 4, HY - 3, SK[1]); c.line(HX - 10, HY - 2, HX - 5, HY - 2, SK[7]); c.set(HX - 8, HY - 2, GOWN[6]); c.set(HX - 7, HY - 2, GOWN[3])
    c.line(HX - 12, HY - 4, HX - 3, HY - 5, HAIR[1]); c.line(HX - 13, HY - 7, HX - 3, HY - 8, HAIR[2])
    c.set(HX - 12, HY - 3, HAIR[0])
    for xx in range(HX - 7, HX):
        c.set(xx, HY + 10, GOWN[4]); c.set(xx, HY + 11, GOWN[3])
    c.set(HX - 8, HY + 11, GOWN[2])
    c.set(HX - 4, HY + 3, SK[2]); c.set(HX - 3, HY + 4, SK[2]); c.set(HX - 2, HY + 5, SK[3])
    # dead side: glowing socket, nasal cavity, cheekbone, teeth
    sx, sy = HX + 8, HY - 3
    paint(c, ell(sx, sy, 5.2, 4.2), ROT, lambda x, y: 0.08, 0.0)
    for (x, y) in ell(sx, sy, 3.6, 2.8):
        d = math.hypot(x + .5 - sx, y + .5 - sy)
        c.set(x, y, GLOW[5] if d < 1.3 else (GLOW[3] if d < 2.4 else GLOW[2]))
    c.set(sx - 5, sy, GLOW[1]); c.set(sx + 5, sy, GLOW[1]); c.set(sx, sy - 4, GLOW[0]); c.set(sx, sy + 4, GLOW[1])
    c.set(HX + 2, HY + 3, BONE[0]); c.set(HX + 3, HY + 3, BONE[0]); c.set(HX + 2, HY + 5, BONE[0]); c.set(HX + 2, HY + 4, BONE[0]); c.set(HX + 3, HY + 4, BONE[0]); c.set(HX + 1, HY + 5, BONE[0]);
    for k in range(5):
        c.set(HX + 11 - k, HY + 6 + k // 2 + 1, BONE[6 if k < 2 else 4])
    for xx in range(HX + 2, HX + 14):                 # grin: dark line with teeth
        c.set(xx, HY + 11, BONE[0]); c.set(xx, HY + 10, BONE[6] if xx % 2 else BONE[4]); c.set(xx, HY + 12, BONE[5] if xx % 2 == 0 else BONE[1])
    for k in range(3):
        c.set(HX + 13, HY + 1 + k, BONE[1])           # crack in the skull
        c.set(HX + 12, HY + 12 + k, BONE[1])
    # ---------------- crown of black thorns
    band = _mask([(HX - 17, HY - 12), (HX - 8, HY - 18), (HX + 8, HY - 18), (HX + 17, HY - 12), (HX + 17, HY - 8), (HX + 8, HY - 13), (HX - 8, HY - 13), (HX - 17, HY - 8)])
    paint(c, band, HAIR, lambda x, y: 0.42 + 0.3 * ((x - HX) * LX) / 17, 0.05)
    for k, ang in enumerate(range(-80, 81, 18)):
        a = math.radians(ang - 90 + (6 * s1 if k % 2 else 0) * 0.3)
        ln = 20 + (k * 7) % 14 + (6 if abs(ang) < 20 else 0)
        base = (HX + math.sin(math.radians(ang)) * 12, HY - 16 + abs(ang) * 0.1)
        tip = (HX + math.sin(math.radians(ang * 1.5)) * (14 + ln * 0.5), HY - 16 - ln * (1 - abs(ang) / 260.0))
        tc = capsule(base, tip, 2.6, 0.5)
        paint(c, tc, HAIR, cyl(base, tip, 2.6, 0.55, 0.5), 0.1)
        c.set(tip[0], tip[1] + 2, SILV[4] if tip[0] < HX else ICE[5])
        mid = ((base[0] + tip[0]) / 2, (base[1] + tip[1]) / 2)
        c.set(mid[0] + 2, mid[1], HAIR[6])
    paint(c, disc(HX, HY - 15, 2.6), ICE, lambda x, y: 0.6 + 0.4 * ((x - HX) * LX + (y - HY + 15) * LY) / 3, 0.0)
    c.set(HX - 1, HY - 16, ICE[7])
    # hair falling on the living side in front of the shoulder
    fh = _mask([(HX - 14, HY - 14), (HX - 20, HY + 4), (HX - 28, HY + 36 + hsw), (HX - 36, HY + 70 + hsw * 2), (HX - 24, HY + 76 + hsw), (HX - 16, HY + 40), (HX - 10, HY + 12)])
    paint(c, fh, HAIR, strands(HX - 10, HY - 12, 8, 0.5, ph, cells=fh, base=0.36), 0.08)

    # ---------------- necklace of tiny skulls
    chain = [(HX - 11 + i * 2.8, 99 + dy + 5.5 * math.sin(i / 8.0 * math.pi) * 1.0) for i in range(9)]
    for (x, y) in chain:
        c.set(x, y - 1, SILV[4])
    for k in range(1, 8, 2):
        x, y = chain[k]
        for (a, b, tn) in ((0, 0, 5), (1, 0, 5), (0, 1, 4), (1, 1, 3), (-1, 0, 6), (-1, 1, 3), (0, 2, 3), (1, 2, 2)):
            c.set(x + a, y + b + 1, BONE[tn])
        c.set(x - 1, y + 1, BONE[0]) if False else None
        c.set(x, y + 1, BONE[0]); c.set(x + 1, y + 1, BONE[0])

    # ---------------- soul flame in the living hand (energy field) and wisp souls
    Ef = {}
    fx, fy = wr[0] - 2, wr[1] - 24
    add_glow(Ef, fx, fy, 22, 0.28)
    flame = [(fx, fy + 6), (fx + 2 * s1, fy - 4), (fx - 2 + 3 * s2, fy - 14), (fx + 3 * s1, fy - 22 - (f % 2) * 3)]
    add_path(Ef, flame, 7.5)
    add_path(Ef, [(fx - 2, fy + 2), (fx - 8 - s2 * 2, fy - 8), (fx - 9 + s1 * 2, fy - 16)], 4.0)
    apply_energy(c, Ef, glow, core=0.4)
    # souls: a bright head with dark eye pixels trailing wisps
    Es = {}
    for k, (sx_, sy_) in enumerate(souls[:5]):
        tx, ty = sx_ + 2 * math.cos(ph + k), sy_ + 2 * math.sin(ph + k)
        add_glow(Es, tx, ty, 6, 0.9)
        add_path(Es, [(tx, ty), (tx - 6 - k, ty + 10), (tx - 4 + k, ty + 22)], 3.6)
    apply_energy(c, Es, glow, core=0.5)
    for (sx_, sy_) in souls[:5]:
        pass

    # ---------------- scythe blade (bone crescent with a frozen edge), over the haft top
    ccx, ccy, R = 148 + sway, 48, 28
    blade = set()
    n = 40
    for i in range(n + 1):
        t = i / n
        ang = math.radians(-8 - t * 150)
        thick = 6.5 * (1 - t) ** 0.8 + 0.7
        bx, by = ccx + math.cos(ang) * R, ccy + math.sin(ang) * R * 0.9
        blade |= disc(bx, by, thick)
    paint(c, blade, BONE, lambda x, y: 0.5 + 0.34 * ((x - ccx) * LX + (y - ccy) * LY) / 28.0 + (0.14 if (x + y) % 11 < 2 else 0), 0.10)
    for (x, y) in blade:                              # frozen-blue edge on the inner curve
        if math.hypot((x - ccx) / 1.0, (y - ccy) / 0.9) < R - 3.0 and any((x + dx, y + dy_) not in blade for dx, dy_ in ((1, 0), (0, 1), (-1, 0), (0, -1))):
            c.set(x, y, ICE[6] if (x + y) % 3 else ICE[4])
    for k in range(3):
        c.set(ccx + 24 - k * 3, ccy - 7 - k * 6, BONE[1])
    collar = disc(px0, py0 + 4, 4)
    paint(c, collar, SILV, lambda x, y: 0.55 + 0.4 * ((x - px0) * LX + (y - py0 - 4) * LY) / 4, 0.08)
    paint(c, disc(px0, py0 + 4, 1.6), ICE, lambda x, y: 0.8, 0.0)

    # ---------------- front mist (swirling in front of the throne-base)
    Ef2 = {}
    for k in range(5):
        a0 = k * 1.3 + ph * 0.5 + 0.8
        pts = []
        for t in range(0, 40):
            tt = t / 39.0
            ang = a0 + tt * 2.2
            pts.append((CX + math.cos(ang) * (46 + 52 * tt), 238 + math.sin(ang) * 10 - tt * 12))
        if math.sin(a0) > -0.2:
            add_path(Ef2, pts, 6.0 - (k % 3) * 0.8)
    for kk in Ef2:
        Ef2[kk] *= 0.7
    apply_energy(c, Ef2, glow, core=0.55)

    # ---------------- finish: selective outline (skips glow), cold rim light, tight palette
    snap = list(c.px)
    for y in range(c.h):
        for x in range(c.w):
            if snap[y * c.w + x][3] == 0 and (x, y) not in glow:
                best = None
                for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + ddx, y + ddy
                    if 0 <= nx < c.w and 0 <= ny < c.h and snap[ny * c.w + nx][3] and (nx, ny) not in glow:
                        n_ = snap[ny * c.w + nx]
                        if best is None or sum(n_[:3]) < sum(best[:3]):
                            best = n_
                if best is not None:
                    c.px[y * c.w + x] = (int(best[0] * .28), int(best[1] * .26), int(best[2] * .34 + 9), 255)
    snap = list(c.px)
    for y in range(c.h):
        for x in range(c.w):
            p = snap[y * c.w + x]
            if p[3] and (x, y) not in glow and x > CX - 20:
                r_ = snap[y * c.w + x + 1] if x + 1 < c.w else (0, 0, 0, 0)
                d_ = snap[(y + 1) * c.w + x] if y + 1 < c.h else (0, 0, 0, 0)
                if p[0] + p[1] + p[2] > 120 and (sum(r_[:3]) < 90 or sum(d_[:3]) < 90) and r_[3] and d_[3] and (x + y) % 2 == 0:
                    c.px[y * c.w + x] = lerp(p, RIM, 0.4)
    quantize(c, 110)
    return c
