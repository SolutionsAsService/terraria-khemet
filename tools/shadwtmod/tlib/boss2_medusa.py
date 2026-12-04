"""boss2_medusa: Medusa, second pass (gdada boss pass, 2026-12-04).

One z-buffered layer holds every part. Limbs, coils and hair snakes are stamped along paths with a cylinder normal (so every coil is round and lit),
flat parts are filled from a distance-field height map. Eight-tone ramps shift cool in shadow and warm in light; a second, violet light rims the lower right.
The tail is a real coil stack (a helix: upper coils lie over lower ones) with a fixed tail tip; the breathing of the coils is a small periodic wobble.
The face is a petrifying gaze: glowing slit eyes, brows, lips, fangs and stone-grey cheek cracks. Hair snakes differ in size, pose, colour and head.
Glows are stepped (no semi-transparency). Four frames loop: the coil wobble, the hair, the orb swirl and the torso sway are all periodic in the frame index.
"""
import math
import colorsys
from . import art
from .psprite import Canvas, CLEAR

N = 8
LV = (-0.50, -0.62, 0.60)
_l = math.sqrt(sum(v * v for v in LV))
LV = tuple(v / _l for v in LV)
RV = (0.75, 0.45, 0.20)
_r = math.sqrt(sum(v * v for v in RV))
RV = tuple(v / _r for v in RV)


def _hx(s):
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def ramp8(base, cool=-0.05, warm=0.035, lo=0.26, hi=1.45, sat_lo=0.12, sat_hi=-0.28):
    """Eight tones from one colour: shadows drift cool and saturated, lights drift warm and pale."""
    r, g, b = [v / 255.0 for v in _hx(base)]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    out = []
    for i in range(N):
        t = i / (N - 1.0)
        k = (t - 0.4) / 0.6 if t >= 0.4 else (t - 0.4) / 0.4              # -1 deep .. 0 base .. +1 high
        hh = (h + (warm * k if k > 0 else cool * -k)) % 1.0
        ss = max(0.0, min(1.0, s + (sat_hi * k if k > 0 else sat_lo * -k)))
        vv = max(0.0, min(1.0, v * (1.0 + (hi - 1.0) * k if k > 0 else 1.0 + (1.0 - lo) * k)))
        rr, gg, bb = colorsys.hsv_to_rgb(hh, ss, vv)
        out.append((int(rr * 255), int(gg * 255), int(bb * 255), 255))
    return out


SCALE = ramp8("#3f8a3a", cool=-0.06, warm=0.04)
SCALE_B = ramp8("#2f7a4c", cool=-0.05, warm=0.03)
MARK = ramp8("#c0782a", cool=-0.04, warm=0.03)                         # amber diamond edges
MARKD = ramp8("#1e5648", cool=-0.05, warm=0.03)                        # dark jade diamond fill
BELLY = ramp8("#a8a44e", cool=-0.07, warm=0.02, lo=0.34, hi=1.15)
SKIN = ramp8("#92a874", cool=-0.08, warm=0.03, lo=0.30, hi=1.22)
STONE = ramp8("#8a8c94", cool=-0.05, warm=0.02, lo=0.30, hi=1.2, sat_lo=0.05, sat_hi=-0.1)
BRONZE = ramp8("#7a3a1e", cool=-0.05, warm=0.01, lo=0.24, hi=1.28, sat_hi=-0.12)
GOLD = ramp8("#c4923a", cool=-0.05, warm=0.025, lo=0.3, hi=1.2)
OLIVE = ramp8("#6e8a2c", cool=-0.06, warm=0.03)
TEAL = ramp8("#2a8a78", cool=-0.05, warm=0.03)
GLOW = ramp8("#b8f040", cool=-0.03, warm=0.03, lo=0.35, hi=1.2)
ORB = ramp8("#44e07a", cool=-0.05, warm=0.04, lo=0.22, hi=1.3)
RIM = ramp8("#8a64d8", cool=-0.02, warm=0.0, lo=0.45, hi=1.0)
RED = ramp8("#c02a38", cool=-0.03, warm=0.02)
HAIR_A = ramp8("#3a8a44", cool=-0.06, warm=0.04)
HAIR_B = ramp8("#6aa02e", cool=-0.06, warm=0.04)
HAIR_C = ramp8("#2c7f76", cool=-0.05, warm=0.04)
HAIR_D = ramp8("#b0782c", cool=-0.05, warm=0.03)                       # amber viper
HAIR_V = ramp8("#6a5a9c", cool=-0.05, warm=0.03)                       # violet viper
BONE = ramp8("#d8d0a0", cool=-0.06, warm=0.03, lo=0.34, hi=1.2)
EYEC = (250, 255, 120, 255)
DARKC = (24, 34, 24, 255)


def _hash(x, y, seed=1):
    return art._hash(x, y, seed)


class Layer:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.z = [-1e9] * (w * h)
        self.c = [None] * (w * h)
        self.glows = []

    def put(self, x, y, key, col):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = y * self.w + x
            if key >= self.z[i]:
                self.z[i] = key
                self.c[i] = col

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.c[y * self.w + x]
        return None


def light(n, rimk=1.0):
    d = n[0] * LV[0] + n[1] * LV[1] + n[2] * LV[2]
    rv = n[0] * RV[0] + n[1] * RV[1] + n[2] * RV[2]
    return 0.36 + 0.46 * d, (rv if n[2] < 0.80 else 0.0) * rimk


def tone(rp, t, rimv=0.0, rimk=0.0):
    i = max(0, min(N - 1, int(t * N)))
    c = rp[i]
    if rimk and rimv > 0.68 and t < 0.72:                              # a continuous violet bounce band, not speckle
        k = min(1.0, (rimv - 0.68) / 0.28)
        rc = RIM[min(6, 2 + int(k * 4.6))]
        m = 0.16 + 0.30 * k
        c = (int(c[0] + (rc[0] - c[0]) * m), int(c[1] + (rc[1] - c[1]) * m), int(c[2] + (rc[2] - c[2]) * m), 255)
    return c


# ----------------------------------------------------------------- stamped paths (coils, hair, limbs)
def stamp_path(L, pts, z, mat, rimk=1.0, zs=None, s0=0.0):
    """pts: list of (x, y, r) about one pixel apart. mat(s, u) -> (ramp, dt). The cross-section is a lit cylinder."""
    s = s0
    for k in range(len(pts)):
        x, y, r = pts[k]
        a, b = pts[max(0, k - 1)], pts[min(len(pts) - 1, k + 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, ty) or 1.0
        tx, ty = tx / ln, ty / ln
        px_, py_ = -ty, tx
        if k:
            s += math.hypot(x - pts[k - 1][0], y - pts[k - 1][1])
        zz = z if zs is None else zs[k]
        ir = int(r + 1)
        for yy in range(int(y) - ir, int(y) + ir + 2):
            for xx in range(int(x) - ir, int(x) + ir + 2):
                ox, oy = xx + 0.5 - x, yy + 0.5 - y
                if ox * ox + oy * oy > r * r:
                    continue
                perp = ox * px_ + oy * py_
                al = ox * tx + oy * ty
                u = max(-1.0, min(1.0, perp / max(r, 0.6)))
                nz = math.sqrt(max(0.0, 1.0 - u * u))
                n = (px_ * u, py_ * u, nz)
                t, rimv = light(n, rimk)
                rp, dt = mat(s + al, u)
                t += dt
                h = _hash(xx, yy, 3) % 100
                if h < 6:
                    t += 0.06
                elif h > 95:
                    t -= 0.06
                L.put(xx, yy, zz - 0.04 * abs(al) + nz * 0.01, tone(rp, t, rimv, rimk))


def interp(ctrl, step=0.9):
    """Densify a polyline of (x, y, r)."""
    out = []
    for i in range(len(ctrl) - 1):
        (x0, y0, r0), (x1, y1, r1) = ctrl[i], ctrl[i + 1]
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for j in range(n):
            f = j / n
            out.append((x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, r0 + (r1 - r0) * f))
    out.append(ctrl[-1])
    return out


def spline(ctrl, step=0.9):
    """Catmull-Rom through (x, y, r) controls, resampled about `step` apart."""
    P = [ctrl[0]] + list(ctrl) + [ctrl[-1]]
    dense = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        n = max(2, int(math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / 0.5))
        for j in range(n):
            t = j / float(n)
            t2, t3 = t * t, t * t * t
            dense.append(tuple(0.5 * ((2 * p1[q]) + (-p0[q] + p2[q]) * t + (2 * p0[q] - 5 * p1[q] + 4 * p2[q] - p3[q]) * t2 + (-p0[q] + 3 * p1[q] - 3 * p2[q] + p3[q]) * t3) for q in range(3)))
    dense.append(ctrl[-1])
    return resample(dense, step)


def resample(pts, step):
    out = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) >= step:
            out.append(p)
    return out


def scale_mat(body, belly, mark, sp, bw, plate=1.5):
    def m(s, u):
        au = abs(u)
        if au < bw:
            pf = (s / (sp * plate) + 0.35 * u * u) % 1.0
            dt = -0.2 if pf < 0.16 else (0.07 if pf < 0.36 else 0.0)
            return belly, dt
        if au < bw + 0.1:
            return body, -0.22
        row = s / sp
        cb = int((u + 1.0) * 1.6)
        f = (row + 0.34 * au + (0.5 if cb % 2 else 0.0)) % 1.0
        idx = int(row + 0.34 * au + (0.5 if cb % 2 else 0.0))
        rp = mark if (idx + cb * 2) % 5 == 0 else body
        if f < 0.2:
            return rp, -0.2
        if f < 0.4:
            return rp, 0.09
        return rp, 0.0
    return m


def scale_mat2(body, belly, sp, sgn=1.0, bl=0.56, diamonds=True):
    """Keeled scales with dorsal diamonds (jade fill, amber edge) and a narrow belly band on the lower side (sgn flips it with the travel direction)."""
    def m(s, u):
        ub = u * sgn
        if ub > bl:
            pf = (s / (sp * 1.5) + 0.3 * u * u) % 1.0
            dt = -0.24 if (pf < 0.14 or ub < bl + 0.09) else (0.05 if pf < 0.34 else -0.04)
            return belly, dt
        row = s / sp
        cb = int((u + 1.0) * 1.7)
        v = row + 0.3 * abs(u) + (0.5 if cb % 2 else 0.0)
        f = v % 1.0
        rp = body
        if diamonds:
            bp = s / (sp * 3.6)
            ph_ = bp % 1.0
            wd = 0.46 * (1.0 - abs(ph_ - 0.5) * 2.0)
            uc = u + 0.28 * sgn
            if abs(uc) < wd:
                rp = MARKD if abs(uc) < wd - 0.13 else MARK
        if f < 0.2:
            return rp, -0.2
        if f < 0.4:
            return rp, 0.10
        return rp, 0.0
    return m


def flat_mat(rp, dt=0.0):
    return lambda s, u: (rp, dt)


def band_mat(rp, edge, per=4.2):
    def m(s, u):
        f = (s / per) % 1.0
        if f < 0.16:
            return edge, 0.05
        if f < 0.30:
            return rp, -0.26
        return rp, 0.0
    return m


# ----------------------------------------------------------------- filled regions with a height-field normal
def poly_cells(pts):
    return art._mask(pts)


def ell_cells(cx, cy, rx, ry):
    out = set()
    for y in range(int(cy - ry - 1), int(cy + ry + 2)):
        for x in range(int(cx - rx - 1), int(cx + rx + 2)):
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1.0:
                out.add((x, y))
    return out


def dist_field(cells, cap):
    dist = {}
    fr = []
    for (x, y) in cells:
        if any((x + dx, y + dy) not in cells for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            dist[(x, y)] = 1.0
            fr.append((x, y))
    nb = ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.41), (-1, 1, 1.41), (1, -1, 1.41), (-1, -1, 1.41))
    while fr:
        nxt = []
        for (x, y) in fr:
            d0 = dist[(x, y)]
            if d0 >= cap:
                continue
            for dx, dy, w in nb:
                q = (x + dx, y + dy)
                if q in cells and dist.get(q, 1e9) > d0 + w:
                    dist[q] = d0 + w
                    nxt.append(q)
        fr = nxt
    return dist


def region(L, cells, rp, z, cap=6, tweak=None, rimk=1.0, bump=1.0):
    dist = dist_field(cells, cap)

    def hh(p):
        d = min(dist.get(p, 0.0), cap)
        return math.sin(d / cap * math.pi / 2)
    for (x, y) in cells:
        gx = hh((x + 1, y)) - hh((x - 1, y))
        gy = hh((x, y + 1)) - hh((x, y - 1))
        k = 1.6 * bump
        nx, ny, nz = -gx * k * cap / 3.0, -gy * k * cap / 3.0, 1.0
        ln = math.sqrt(nx * nx + ny * ny + nz * nz)
        n = (nx / ln, ny / ln, nz / ln)
        t, rimv = light(n, rimk)
        col = None
        rpp = rp
        if tweak:
            r = tweak(x, y, t, dist.get((x, y), 1.0), n)
            if r is not None:
                if len(r) == 4:
                    col = r
                else:
                    rpp, t = r
        if col is None:
            h = _hash(x, y, 7) % 100
            if h < 5:
                t += 0.06
            elif h > 96:
                t -= 0.06
            col = tone(rpp, t, rimv, rimk)
        L.put(x, y, z, col)


def sphere(L, cx, cy, rx, ry, rp, z, tw=None, rimk=1.0):
    for y in range(int(cy - ry - 1), int(cy + ry + 2)):
        for x in range(int(cx - rx - 1), int(cx + rx + 2)):
            nx, ny = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            d2 = nx * nx + ny * ny
            if d2 <= 1.0:
                n = (nx, ny, math.sqrt(1 - d2))
                t, rimv = light(n, rimk)
                if tw:
                    t = tw(x, y, t, nx, ny)
                L.put(x, y, z, tone(rp, t, rimv, rimk))


def px(L, x, y, z, col):
    L.put(int(round(x)), int(round(y)), z, col)


def fill(L, cells, z, col):
    for (x, y) in cells:
        L.put(x, y, z, col)


# ----------------------------------------------------------------- the hair snake
def snake_head(L, ctrl, a, body, z, frame, hs=1.3, jaw=0.4, tongue=3, belly_side=1.0):
    """A fanged viper head at the end of ctrl, pointing along angle a: spade skull, optional open lower jaw, mouth, fangs, slit eye, brow, tongue."""
    tx, ty = math.cos(a), math.sin(a)
    qx, qy = -ty, tx
    dsd = 1.0 if qy >= 0 else -1.0                                       # the side of the jaw: toward the screen bottom
    hx, hy = ctrl[-1][0], ctrl[-1][1]
    skull = [(-1.0, 2.9), (1.2, 3.8), (3.4, 3.7), (5.6, 2.9), (7.6, 2.0), (9.0, 1.4)]
    sp = [(hx + tx * s * hs, hy + ty * s * hs, r * hs * 0.95) for s, r in skull]
    stamp_path(L, interp(sp, 0.6), z + 0.5, scale_mat(body, BELLY, MARK, 2.2, 0.0), 0.9)
    # brow ridge: a darker bar over the eye, then the glowing slit eye
    eyx, eyy = hx + tx * 3.2 * hs - qx * dsd * 1.5 * hs, hy + ty * 3.2 * hs - qy * dsd * 1.5 * hs
    if hs >= 1.25:
        for k in (-1, 0, 1):
            px(L, eyx + tx * k - qx * dsd * 1.3, eyy + ty * k - qy * dsd * 1.3, z + 1, body[1])
    px(L, eyx, eyy, z + 1.2, EYEC)
    px(L, eyx + tx, eyy + ty, z + 1.2, GLOW[5])
    px(L, eyx - tx, eyy - ty, z + 1.2, GLOW[3])
    if hs >= 1.4:
        px(L, eyx + qx * dsd, eyy + qy * dsd, z + 1.2, GLOW[4])
    px(L, eyx + tx * 0.4, eyy + ty * 0.4, z + 1.4, DARKC)
    L.glows.append((int(round(eyx)), int(round(eyy)), 1, EYEC))
    # snout nostril
    px(L, hx + tx * 7.6 * hs - qx * dsd * 0.8, hy + ty * 7.6 * hs - qy * dsd * 0.8, z + 1, body[0])
    mx, my = hx + tx * 8.4 * hs, hy + ty * 8.4 * hs                         # the mouth tip
    if jaw > 0.05:
        dx_, dy_ = math.cos(a + dsd * jaw), math.sin(a + dsd * jaw)
        lj = [(hx + tx * 0.8 * hs + qx * dsd * 1.8 * hs, hy + ty * 0.8 * hs + qy * dsd * 1.8 * hs, 2.0 * hs),
              (hx + tx * 0.8 * hs + qx * dsd * 1.8 * hs + dx_ * 3.4 * hs, hy + ty * 0.8 * hs + qy * dsd * 1.8 * hs + dy_ * 3.4 * hs, 1.7 * hs),
              (hx + tx * 0.8 * hs + qx * dsd * 1.8 * hs + dx_ * 7.0 * hs, hy + ty * 0.8 * hs + qy * dsd * 1.8 * hs + dy_ * 7.0 * hs, 1.1 * hs)]
        jx, jy = lj[-1][0], lj[-1][1]
        # the dark red mouth between the jaws
        fill(L, poly_cells([(hx + tx * 1.0 * hs, hy + ty * 1.0 * hs), (mx, my), (jx, jy), (lj[0][0], lj[0][1])]), z + 0.2, RED[1])
        stamp_path(L, interp(lj, 0.6), z + 0.3, scale_mat(body, BELLY, MARK, 2.2, 0.0), 0.8)
        # a lower fang and the upper fangs reaching toward it
        px(L, jx - dx_ * 0.2, jy - dy_ * 0.2, z + 1, BONE[6])
        mx, my = (mx + jx) / 2.0, (my + jy) / 2.0
        for sd in (0.0, 1.8):
            fx, fy = hx + tx * (7.0 - sd) * hs + qx * dsd * 0.9 * hs, hy + ty * (7.0 - sd) * hs + qy * dsd * 0.9 * hs
            for k in range(int(1 + hs)):
                px(L, fx + qx * dsd * k * 0.9, fy + qy * dsd * k * 0.9, z + 1, BONE[7] if k == 0 else BONE[5])
    else:
        for sd in (-1, 1):
            px(L, hx + tx * 7.2 * hs + qx * sd * 1.5 * hs, hy + ty * 7.2 * hs + qy * sd * 1.5 * hs, z + 1, BONE[7])
        mx, my = hx + tx * 9.0 * hs, hy + ty * 9.0 * hs
    ln = tongue + (2 if frame % 2 else 0)
    for k in range(1, ln + 1):
        px(L, mx + tx * (k + 0.2), my + ty * (k + 0.2), z + 1, RED[4])
    fx, fy = mx + tx * (ln + 0.6), my + ty * (ln + 0.6)
    px(L, fx + qx * 1.1 + tx, fy + qy * 1.1 + ty, z + 1, RED[5])
    px(L, fx - qx * 1.1 + tx, fy - qy * 1.1 + ty, z + 1, RED[5])


def snake_body(L, pts, hair, z, sp=3.0, sgn=1.0, diamonds=True):
    stamp_path(L, pts, z, scale_mat2(hair, BELLY, sp, sgn, 0.6, diamonds), 0.9)


def snake(L, x0, y0, ang, length, phase, amp, curl, r0, r1, hair, z, frame, hs=1.3, jaw=0.4, freq=0.30, sp=3.0, tongue=3, sgn=1.0, diamonds=True, still=False):
    a = ang
    x, y = x0, y0
    ctrl = [(x, y, r0)]
    n = int(length)
    for j in range(1, n + 1):
        f = j / float(n)
        wav = 0.0 if still else amp * math.sin(phase + j * freq - frame * math.pi / 2) * (0.25 + 0.75 * f)
        a = ang + curl * f ** 1.3 + wav
        x += math.cos(a)
        y += math.sin(a)
        ctrl.append((x, y, r0 + (r1 - r0) * f))
    snake_body(L, ctrl, hair, z, sp, sgn, diamonds)
    snake_head(L, ctrl, a, hair, z, frame, hs, jaw, tongue)
    return ctrl[-1]


def snake_path(L, ctrl, hair, z, frame, hs=1.6, jaw=0.5, sp=3.2, sgn=1.0, wave=0.0, phase=0.0, tongue=3):
    """A snake along a spline of (x, y, r) controls, with a sideways travelling wave of `wave` pixels."""
    pts = spline(ctrl, 0.9)
    out = []
    n = len(pts)
    for i, (x, y, r) in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, ty) or 1.0
        d = wave * math.sin(phase + i * 0.32 - frame * math.pi / 2) * min(1.0, i / 14.0)
        out.append((x - ty / ln * d, y + tx / ln * d, r))
    snake_body(L, out, hair, z, sp, sgn, True)
    a, b = out[-4], out[-1]
    snake_head(L, out, math.atan2(b[1] - a[1], b[0] - a[0]), hair, z, frame, hs, jaw, tongue)


# ----------------------------------------------------------------- face
def petrified_cheek(L, HX, HY, f):
    """Grey stone spreading over the viewer's-left cheek and temple: a ragged patch, grain, and cracks running onto the skin."""
    patch = poly_cells([(HX - 14, HY - 5), (HX - 9, HY - 8), (HX - 5, HY - 4), (HX - 3, HY + 1), (HX - 5, HY + 6), (HX - 8, HY + 11), (HX - 11, HY + 10), (HX - 14, HY + 4)])
    dist = dist_field(patch, 3)
    keep = set()
    for p in patch:
        if dist.get(p, 3) <= 1.0 and _hash(p[0], p[1], 21) % 3 == 0:
            continue
        keep.add(p)

    def tw(x, y, t, d, n):
        h = _hash(x // 2, y // 2, 33) % 9
        return (STONE, t - 0.1 + (0.1 if h == 0 else (-0.12 if h == 1 else 0.0)))
    region(L, keep, STONE, 93, cap=4, tweak=tw, rimk=0.0)
    crack = [(-4, -2), (-5, 0), (-7, 1), (-8, 3), (-7, 5), (-9, 7), (-9, 9)]
    for (a, b) in crack:
        px(L, HX + a, HY + b, 95, STONE[0])
    for (a, b) in ((-8, 3), (-10, 3), (-11, 4), (-12, 6), (-5, 0), (-5, -2), (-6, -4), (-7, -6), (-7, 5), (-5, 6), (-4, 8)):
        px(L, HX + a, HY + b, 95, STONE[1])
    # hairline cracks continuing across the skin
    for (a, b) in ((-3, 2), (-2, 3), (-2, 4), (-1, 5), (-3, 8), (-3, 9), (-2, 10)):
        px(L, HX + a, HY + b, 94, SKIN[0])
    for (a, b) in ((-12, 7), (-13, 8), (-13, 9), (-12, 10)):
        px(L, HX + a, HY + b, 94, SKIN[1])
    # the stone catches the light on its upper edge and the eye glow on its lower one
    for (a, b) in ((-12, -4), (-11, -5), (-10, -6), (-9, -7)):
        px(L, HX + a, HY + b, 95, STONE[6])
    px(L, HX - 7, HY - 1, 95, STONE[5])
    px(L, HX - 6, HY + 3, 95, GLOW[2])
    # a second, smaller patch at the jaw on the other side
    patch2 = ell_cells(HX + 8, HY + 9, 2.6, 2.4)
    region(L, patch2, STONE, 93, cap=2, rimk=0.0)
    px(L, HX + 8, HY + 9, 95, STONE[0])
    px(L, HX + 9, HY + 10, 95, STONE[1])


def eye(L, HX, HY, sgn, f):
    """An almond slit eye, glowing yellow-green, with a dark vertical pupil, heavy upper lid and a catch-light."""
    for k in range(0, 12):
        dx = 2 + k
        u = k / 11.0
        hh = 2.7 * math.sin(math.pi * (u * 0.9 + 0.05)) ** 0.8
        cy = -3.0 - 1.9 * u                                              # the outer corner sits higher: a hard, tilted gaze
        top, bot = cy - hh, cy + hh * 0.85
        y0 = int(round(top))
        y1 = int(round(bot))
        for yy in range(y0, y1 + 1):
            col = EYEC if abs(yy - cy) < 1.0 else GLOW[5]
            if yy == y0:
                col = SKIN[0] if (dx % 2 or True) else col                   # heavy upper lid
            elif yy == y1 and y1 > y0 + 1:
                col = GLOW[2]
            elif abs(dx - 8) > 3:
                col = GLOW[4]
            px(L, HX + sgn * dx, HY + yy, 96, col)
    for dy in (-6, -5, -4, -3, -2):                                       # vertical slit pupil
        px(L, HX + sgn * 8, HY + dy + 1 - 1, 97, DARKC)
    px(L, HX + sgn * 7, HY - 4, 97, (255, 255, 235, 255))
    L.glows.append((HX + sgn * 7, HY - 3, 3, GLOW[6]))
    for k in range(1, 12):                                                # lower lid line
        pass


def face(L, HX, HY, f):
    def F(dx, dy):
        return (HX + dx, HY + dy)
    cells = poly_cells([F(-9, -17), F(0, -19), F(9, -17), F(15, -11), F(16, -2), F(14, 6), F(10, 13), F(5, 18), F(0, 20), F(-5, 18), F(-10, 13), F(-14, 6), F(-16, -2), F(-15, -11)])

    def tw(x, y, t, d, n):
        dx, dy = x - HX, y - HY
        adx = abs(dx)
        # eye sockets: sunken, in shadow under the brow
        for sg in (-1, 1):
            e = ((dx - sg * 8.5) / 7.5) ** 2 + ((dy + 3.5) / 4.6) ** 2
            if e < 1.0:
                return (SKIN, t - 0.16)
        # cheekbone catch-light and the hollow under it
        if 6 < adx < 13 and 2 <= dy <= 4 and dx < 0:
            return (SKIN, t + 0.12)
        if 7 < adx < 13 and 6 <= dy <= 8:
            return (SKIN, t - 0.12)
        if dy >= 15:                                                       # chin
            return (SKIN, t + (0.06 if dx < 0 else -0.08))
        return None
    region(L, cells, SKIN, 90, cap=9, tweak=tw)
    # rosy lips and a flush on the cheeks (local colour)
    for sg in (-1, 1):
        for (a, b) in ((9, 4), (10, 4), (11, 5), (10, 5), (9, 5)):
            px(L, HX + sg * a, HY + b, 91, RED[5] if sg < 0 else RED[3])
    # diadem: a gold band with a peak and a glowing gem
    dia = poly_cells([F(-13, -14), F(-8, -17), F(-3, -18), F(0, -22), F(3, -18), F(8, -17), F(13, -14), F(14, -10), F(8, -12), F(0, -13), F(-8, -12), F(-14, -10)])

    def dtw(x, y, t, d, n):
        dx, dy = x - HX, y - HY
        if d <= 1.2:
            return (GOLD, t + 0.1)
        if dy > -15 and abs(dx) % 4 == 2:
            return (BRONZE, t - 0.2)
        return None
    region(L, dia, GOLD, 91, cap=3, tweak=dtw)
    sphere(L, HX, HY - 16.5, 2.6, 2.4, ORB, 93, tw=lambda x, y, t, nx, ny: t + 0.2)
    px(L, HX - 1, HY - 17, 94, (235, 255, 235, 255))
    L.glows.append((HX, HY - 16, 2, ORB[5]))
    # brows: thick, dark, slanted hard toward the nose
    for sg in (-1, 1):
        for (a, b) in ((3, -6), (4, -7), (5, -7), (6, -8), (7, -8), (8, -9), (9, -9), (10, -10), (11, -10), (12, -10), (13, -9)):
            px(L, HX + sg * a, HY + b, 97, DARKC if not (sg < 0 and a > 9) else SKIN[0])
            if a < 9:
                px(L, HX + sg * a, HY + b + 1, 97, SKIN[0] if a > 4 else DARKC)
    for sg in (-1, 1):
        eye(L, HX, HY, sg, f)
    # nose: bridge shading, nostrils and the shadow under the tip
    for dy in range(-3, 6):
        px(L, HX - 1, HY + dy, 95, SKIN[6])
        px(L, HX + 1, HY + dy, 95, SKIN[2])
    px(L, HX, HY + 6, 95, SKIN[5])
    for sg in (-1, 1):
        px(L, HX + sg * 2, HY + 6, 95, SKIN[1])
        px(L, HX + sg * 3, HY + 5, 95, SKIN[3] if sg < 0 else SKIN[2])
    for dx in (-2, -1, 0, 1, 2):
        px(L, HX + dx, HY + 7, 95, SKIN[1])
    # mouth: a snarl showing teeth and fangs, full lips
    for dx in range(-7, 8):
        px(L, HX + dx, HY + 10 - (1 if abs(dx) > 4 else 0) - (1 if abs(dx) > 6 else 0), 96, RED[1] if abs(dx) > 1 else RED[0])      # upper lip, curled at the corners
    for dx in range(-5, 6):
        px(L, HX + dx, HY + 11 - (1 if abs(dx) > 4 else 0), 96, (34, 8, 16, 255))                                                  # open mouth
        px(L, HX + dx, HY + 12, 96, (34, 8, 16, 255))
    for dx in range(-5, 6):
        if dx % 2 == 0 or abs(dx) > 3:
            px(L, HX + dx, HY + 11 - (1 if abs(dx) > 4 else 0), 97, BONE[6] if dx < 0 else BONE[4])                               # upper teeth
    for dx in range(-3, 4):
        if dx % 2:
            px(L, HX + dx, HY + 12, 97, BONE[4])
    for sg in (-1, 1):                                                                                                                # fangs
        px(L, HX + sg * 3, HY + 12, 97, BONE[7])
        px(L, HX + sg * 3, HY + 13, 97, BONE[6])
    for dx in range(-6, 7):
        px(L, HX + dx, HY + 13 + (1 if abs(dx) < 4 else 0) + (0 if abs(dx) < 5 else 0) - (1 if abs(dx) > 5 else 0), 96, RED[3] if dx > 0 else RED[4])          # lower lip
        if abs(dx) < 4:
            px(L, HX + dx, HY + 15, 96, RED[2])
    px(L, HX - 2, HY + 14, 97, RED[6])
    px(L, HX - 1, HY + 14, 97, RED[7])
    for dx in range(-3, 4):                                               # chin dimple shadow
        px(L, HX + dx, HY + 16, 95, SKIN[2])
    petrified_cheek(L, HX, HY, f)


# ----------------------------------------------------------------- armour engraving
def engr(dx, dy, d):
    """True where the bronze is engraved (dx, dy relative to the sternum centre, d the distance to the plate edge)."""
    if 2.4 <= d < 3.2 and ((dx // 2) + (dy // 2)) % 3 != 0:                 # key-pattern border
        return True
    adx = abs(dx)
    if adx <= 0 and dy > 4:                                               # sternum groove
        return True
    if 2 <= adx <= 5 and dy > 15 and (dy - 2 * adx) % 5 == 0:             # chevrons down the stomach
        return True
    for sg in (-1, 1):                                                    # breast cups: a ring and an inner scroll
        cx, cy = sg * 11, 11
        dd = math.hypot((dx - cx) / 9.0, (dy - cy) / 8.0)
        if 0.90 < dd < 1.06 and dy > 9:
            return True
        if 0.50 < dd < 0.60 and ((dx - cx + dy) % 3 != 0):
            return True
    if dy > 21 and dy % 3 == 0 and adx < 21:                              # lamellar rows below
        return True
    return False


# ----------------------------------------------------------------- the boss
def boss_medusa(frame, w=180, h=230):
    f = frame % 4
    ph = f * math.pi / 2
    wb = ph + 0.9                                                         # phase for the breathing so frames 0 and 2 differ
    L = Layer(w, h)
    sway = [0, 3, 0, -3][f]
    bob = [0, 1, 2, 1][f]
    CX = w // 2                                                           # the coil stack is fixed
    X0 = CX + sway * 0.6
    TY = 82 + bob                                                         # torso top
    HX = int(round(X0 + 3 + sway * 0.4))                                  # the head leans a little to the viewer's right and follows the shoulders
    HY = 60 + bob

    # ---- the coil stack: a helix, upper coils lying over lower ones, belly plates on the underside
    turns = 2.5
    NS = 1100
    hp, hz, hg = [], [], []
    for i in range(NS + 1):
        p = i / float(NS)
        a = -math.pi / 2 + p * turns * 2 * math.pi + 0.11 * math.sin(wb) * p
        R = 21.0 + 41.0 * p ** 0.85 + 1.4 * math.sin(wb + 6.0 * p) * p
        yc = 128.0 + p * 60.0 + 1.3 * math.sin(wb - 5.0 * p)
        x = CX - R * math.cos(a)
        y = yc + 0.27 * R * math.sin(a)
        r = 12.4 + 1.8 * p
        hp.append((x, y, r))
        hz.append(40.0 * math.sin(a) + 22.0 * (1.0 - p))
        hg.append(1.0 if math.sin(a) > 0 else -1.0)
    # resample about 1 px, then stamp front and back runs separately so the belly stays on the lower side
    keep = [0]
    for i in range(1, len(hp)):
        if math.hypot(hp[i][0] - hp[keep[-1]][0], hp[i][1] - hp[keep[-1]][1]) >= 1.0:
            keep.append(i)
    keep.append(NS)
    runs = []
    cur = [keep[0]]
    for i in keep[1:]:
        if hg[i] != hg[cur[-1]]:
            cur.append(i)
            runs.append(cur)
            cur = [i]
        else:
            cur.append(i)
    runs.append(cur)
    s0 = 0.0
    for run in runs:
        pts_ = [hp[i] for i in run]
        zs_ = [hz[i] for i in run]
        sg = hg[run[len(run) // 2]]
        stamp_path(L, pts_, 0, scale_mat2(SCALE, BELLY, 3.5, sg, 0.58), 1.0, zs=zs_, s0=s0)
        for k in range(1, len(pts_)):
            s0 += math.hypot(pts_[k][0] - pts_[k - 1][0], pts_[k][1] - pts_[k - 1][1])
    # the tail leaves the front of the stack, sweeps to the right, and curls up to a fixed tip with a rattle
    ex, ey, _r = hp[-1]
    tip = (166.0, 192.0)
    sw = 2.6 * math.sin(wb)
    P = [(ex, ey), (ex + 30.0, ey + 8.0 + sw), (tip[0] - 4.0, tip[1] + 24.0 - sw), tip]
    tail = []
    for i in range(0, 61):
        t = i / 60.0
        mt = 1.0 - t
        x = mt ** 3 * P[0][0] + 3 * mt * mt * t * P[1][0] + 3 * mt * t * t * P[2][0] + t ** 3 * P[3][0]
        y = mt ** 3 * P[0][1] + 3 * mt * mt * t * P[1][1] + 3 * mt * t * t * P[2][1] + t ** 3 * P[3][1]
        tail.append((x, y, 2.4 + 11.4 * (1.0 - t) ** 0.85))
    tail = resample(tail, 1.0)
    stamp_path(L, tail, 55, scale_mat2(SCALE, BELLY, 3.4, 1.0, 0.58), 1.0, s0=s0)
    # rattle: bronze beads on the tip, fixed
    tx_, ty_ = tail[-1][0] - tail[-6][0], tail[-1][1] - tail[-6][1]
    ln = math.hypot(tx_, ty_) or 1.0
    tx_, ty_ = tx_ / ln, ty_ / ln
    for k in range(5):
        cx_, cy_ = tail[-1][0] + tx_ * (2.2 + k * 4.2), tail[-1][1] + ty_ * (2.2 + k * 4.2)
        rr = 3.8 - k * 0.42
        sphere(L, cx_, cy_, rr * 1.1, rr, BRONZE if k % 2 == 0 else GOLD, 62 + k)
        px(L, cx_ - tx_ * 1.5, cy_ - ty_ * 1.5, 70 + k, BRONZE[0])
    L.glows.append((int(tail[-1][0] + tx_ * 21), int(tail[-1][1] + ty_ * 21), 2, GLOW[6]))

    # ---- hair snakes behind the head: sizes, poses, colours and heads all differ
    base = [  # ang deg, length, curl, phase, ramp, r0, r1, head scale, jaw, z, sgn, still
        (168, 74, -2.0, 0.0, HAIR_A, 5.4, 2.6, 1.7, 0.60, 7.0, 1, False),
        (188, 60, -1.3, 1.3, HAIR_C, 4.6, 2.2, 1.35, 0.30, 8.0, -1, False),
        (206, 56, -1.0, 2.6, HAIR_D, 4.4, 2.0, 1.55, 0.65, 9.0, 1, False),
        (226, 36, -0.7, 3.9, HAIR_B, 4.0, 2.0, 1.25, 0.25, 6.0, -1, False),
        (246, 30, -0.2, 5.1, STONE, 4.2, 2.2, 1.45, 0.0, 10.0, 1, True),          # one snake already turned to stone
        (266, 28, 0.4, 0.7, HAIR_A, 3.8, 1.9, 1.2, 0.35, 5.0, -1, False),
        (284, 36, 0.9, 2.1, HAIR_V, 4.2, 2.0, 1.4, 0.55, 9.0, 1, False),
        (304, 46, 1.2, 3.3, HAIR_B, 4.4, 2.0, 1.3, 0.30, 8.0, -1, False),
        (326, 64, 1.5, 4.7, HAIR_C, 4.8, 2.2, 1.6, 0.60, 7.0, 1, False),
        (352, 70, 1.9, 1.9, HAIR_A, 5.2, 2.4, 1.5, 0.45, 6.0, -1, False),
        (14, 62, 1.8, 3.1, HAIR_D, 4.6, 2.2, 1.3, 0.35, 4.0, 1, False),
        (236, 28, -0.9, 4.2, HAIR_C, 3.2, 1.7, 1.1, 0.2, 3.0, 1, False),
        (258, 30, 0.8, 0.4, HAIR_V, 3.2, 1.7, 1.1, 0.2, 3.0, -1, False),
    ]
    for k, (ad, ln_, cu, phs, hr, r0, r1, hs, jw, zz, sg, still) in enumerate(base):
        a = math.radians(ad)
        sx_ = HX + math.cos(a) * 13.0
        sy_ = HY - 7 + math.sin(a) * 13.0
        snake(L, sx_, sy_, a, ln_, phs, 0.30 + 0.04 * (k % 3), cu, r0, r1, hr, zz, f, hs=hs, jaw=jw, freq=0.24 + 0.03 * (k % 4), sp=2.8 + 0.3 * (k % 3), tongue=3 + k % 2, sgn=sg, diamonds=(hr is not STONE), still=still)

    # ---- torso (skin): shoulders, ribs, a narrow waist
    def T(dx, dy):
        return (X0 + dx, TY + dy)
    torso = poly_cells([T(-26, 0), T(-9, -3), T(9, -3), T(26, 0), T(25, 14), T(20, 26), T(13, 38), T(15, 46), T(-15, 46), T(-13, 38), T(-20, 26), T(-25, 14)])

    def skin_tw(x, y, t, d, n):
        if abs(x - X0) < 1 and y > TY + 26:                            # abdominal line
            return (SKIN, t - 0.1)
        if y > TY + 30 and abs(x - X0) in (5, 6) and (y - TY) % 5 in (0, 1):
            return (SKIN, t - 0.12)
        return None
    region(L, torso, SKIN, 60, cap=7, tweak=skin_tw)
    region(L, poly_cells([(HX - 6, 70 + bob), (HX + 6, 70 + bob), (X0 + 8, TY + 2), (X0 - 8, TY + 2)]), SKIN, 61, cap=4)

    # ---- bronze cuirass: copper tones, gold trim, engraved border, breast scrolls, chevrons and lamellar rows, verdigris in the recesses
    cu = poly_cells([T(-24, 1), T(-9, -2), T(0, 3), T(9, -2), T(24, 1), T(23, 14), T(15, 25), T(7, 31), T(0, 28), T(-7, 31), T(-15, 25), T(-23, 14)])
    rv_abs = {(X0 + a, TY + b) for a, b in {(-19, 6), (-12, 3), (12, 3), (19, 6), (-17, 18), (17, 18), (-9, 26), (9, 26), (-19, 11), (19, 11)}}
    cdist = dist_field(cu, 6)

    def cu_tw(x, y, t, d, n):
        if d <= 1.3:
            return (GOLD, t + 0.04)
        dx, dy = x - X0, y - TY
        dxi, dyi = int(round(dx)), int(round(dy))
        if engr(dxi, dyi, d):
            return (BRONZE, t - 0.34)
        if engr(dxi - 1, dyi - 1, cdist.get((x - 1, y - 1), 9.0)):          # the lit lower-right lip of each groove
            return (BRONZE, t + 0.24)
        h = _hash(x // 3, y // 3, 51) % 13
        if h == 0 and t < 0.62:
            return (TEAL, t - 0.04)                                        # verdigris patina
        return (BRONZE, t - 0.24)
    region(L, cu, BRONZE, 80, cap=6, tweak=cu_tw)
    for (rx_, ry_) in rv_abs:
        px(L, rx_, ry_, 82, GOLD[7])
        px(L, rx_, ry_ + 1, 82, BRONZE[1])
    # gorgoneion gem in the chest, glowing, in a gold bezel
    gx, gy = int(round(X0)), TY + 10
    sphere(L, gx, gy, 5.0, 5.0, GOLD, 84)
    sphere(L, gx, gy, 3.0, 3.0, GLOW, 85, tw=lambda x, y, t, nx, ny: t + 0.2)
    px(L, gx - 1, gy - 1, 86, (255, 255, 220, 255))
    L.glows.append((gx, gy, 3, GLOW[6]))

    # ---- girdle with studs and tattered cloth strips
    gird = poly_cells([T(-16, 40), T(16, 40), T(17, 49), T(-17, 49)])

    def gird_tw(x, y, t, d, n):
        if (x - X0) % 5 == 0 and d > 1.5:
            return (GOLD, t + 0.15)
        if d <= 1.2:
            return (GOLD, t)
        return None
    region(L, gird, BRONZE, 83, cap=4, tweak=gird_tw)
    for i in range(-3, 4):
        px(L, X0 + i * 5, TY + 44, 86, GOLD[6])
    for k, (ox, ln_, ph0) in enumerate(((-11, 20, 0.0), (-3, 25, 1.1), (5, 22, 2.2), (12, 18, 3.3))):
        pts_ = []
        for j in range(ln_):
            sx = 2.0 * math.sin(ph0 + wb + j * 0.18) * (j / float(ln_)) + (ox * 0.35) * (j / float(ln_))
            pts_.append((X0 + ox + sx, TY + 49 + j, 4.2 - 3.3 * (j / float(ln_))))
        stamp_path(L, pts_, 82, band_mat(RED, RED, 7.0), 0.8)
        px(L, pts_[-1][0], pts_[-1][1] + 1, 83, GOLD[6])

    # ---- pauldrons with spikes and engraved edge
    for sgn in (-1, 1):
        sx0 = X0 + sgn * 27
        sy0 = TY + 1
        shape = ell_cells(sx0, sy0, 12, 8)
        for (a0, b0, a1, b1, a2, b2) in ((sgn * -3, -5, sgn * 4, -18, sgn * 6, -4), (sgn * 5, -3, sgn * 16, -13, sgn * 12, 1), (sgn * 9, 2, sgn * 23, -1, sgn * 11, 6)):
            shape |= poly_cells([(sx0 + a0, sy0 + b0), (sx0 + a1, sy0 + b1), (sx0 + a2, sy0 + b2)])
        sd = dist_field(shape, 5)

        def pw_tw(x, y, t, d, n, sx0=sx0, sy0=sy0, sd=sd):
            if d <= 1.3:
                return (GOLD, t + 0.04)
            rr = math.hypot(x - sx0, y - sy0)
            if 2.6 <= d < 3.5 and (x + y) % 3 != 0 and rr < 11:
                return (BRONZE, t - 0.3)
            if rr < 9 and (int(rr) % 3 == 1) and 0 < sgn * (x - sx0) + 9:
                return (BRONZE, t - 0.26)
            if _hash(x // 3, y // 3, 17) % 11 == 0 and t < 0.6:
                return (TEAL, t - 0.04)
            return (BRONZE, t - 0.2)
        region(L, shape, BRONZE, 88, cap=5, tweak=pw_tw)
        px(L, sx0, sy0 - 1, 90, GOLD[7])
        px(L, sx0, sy0, 90, BRONZE[1])

    # ---- the lowered arm (viewer's left): shoulder, bicep, elbow, engraved bracer, clawed hand, a viper wound about it
    sh = (X0 - 27, TY + 4)
    el = (X0 - 46, TY + 30 + (f % 2) * 0.5)
    wr = (X0 - 53, TY + 54)
    arm = spline([(sh[0], sh[1], 6.8), (X0 - 38, TY + 17, 6.2), (el[0], el[1], 5.4), (X0 - 51, TY + 43, 4.6), (wr[0], wr[1], 3.9)], 0.8)
    stamp_path(L, arm, 70, flat_mat(SKIN), 1.0)
    brc = spline([(X0 - 49, TY + 40, 5.2), (X0 - 51, TY + 47, 5.0), (wr[0], wr[1] - 1, 4.5)], 0.7)
    stamp_path(L, brc, 74, band_mat(BRONZE, GOLD, 3.6), 1.0)
    sphere(L, wr[0], wr[1] + 4, 4.8, 5.2, SKIN, 72)
    for k, (dx, ln_) in enumerate(((-4, 7), (-1.5, 9), (1, 9), (3.5, 7))):                  # splayed claws
        fx0, fy0 = wr[0] + dx * 0.9, wr[1] + 7
        fp = spline([(fx0, fy0, 1.7), (fx0 + dx * 0.5, fy0 + ln_ * 0.55, 1.4), (fx0 + dx * 0.4 - 0.8, fy0 + ln_, 1.1)], 0.6)
        stamp_path(L, fp, 73, flat_mat(SKIN), 0.9)
        px(L, fp[-1][0] - 0.6, fp[-1][1] + 1.5, 74, BONE[7])
        px(L, fp[-1][0] - 0.8, fp[-1][1] + 2.4, 74, BONE[5])
    snake_path(L, [(X0 - 36, TY + 12, 3.0), (X0 - 27, TY + 26, 3.0), (X0 - 40, TY + 31, 2.9), (X0 - 54, TY + 36, 2.9), (X0 - 45, TY + 47, 2.7), (X0 - 58, TY + 53, 2.4), (X0 - 67, TY + 44, 2.2), (X0 - 70, TY + 33, 2.0)],
               HAIR_C, 76, f, hs=1.4, jaw=0.5, sp=2.8, sgn=-1.0, wave=0.0, tongue=3)

    # ---- the raised arm (viewer's right) offering the orb
    hand = (X0 + 55 + sway * 0.5, TY - 30 - [0, 1, 0, 1][f])
    elb = (X0 + 48, TY + 22)
    arm2 = spline([(X0 + 27, TY + 4, 6.8), (X0 + 40, TY + 12, 6.0), (elb[0], elb[1], 5.4), (X0 + 52, TY + 2, 4.9), (X0 + 54, TY - 14, 4.2), (hand[0], hand[1] + 4, 3.8)], 0.8)
    stamp_path(L, arm2, 70, flat_mat(SKIN), 1.0)
    brc2 = spline([(X0 + 54, TY - 14, 4.9), (X0 + 55, TY - 20, 4.7), (hand[0], hand[1] + 6, 4.4)], 0.7)
    stamp_path(L, brc2, 74, band_mat(BRONZE, GOLD, 3.6), 1.0)
    sphere(L, hand[0], hand[1], 5.2, 4.8, SKIN, 72)
    ocx, ocy = hand[0] + 4, hand[1] - 18
    orad = 12 + [0, 1.0, 0, -1.0][f] * 0.8
    for k, dx in enumerate((-5, -2, 1, 4)):                                # fingers curling around the orb, with claws
        fp = spline([(hand[0] + dx * 0.8, hand[1] - 2, 1.6), (hand[0] + dx * 1.4 - 1, hand[1] - 8 - (k % 2), 1.4), (ocx + dx * 1.8, ocy + 8, 1.2)], 0.6)
        stamp_path(L, fp, 100, flat_mat(SKIN), 1.0)
        px(L, fp[-1][0], fp[-1][1] - 1, 101, BONE[7])

    # ---- the orb of stone-magic
    def orb_tw(x, y, t, nx, ny):
        a = math.atan2(ny, nx)
        r = math.hypot(nx, ny)
        v = math.sin(3 * a + r * 4.5 - ph)
        t = t + 0.14 * v
        t += (1.0 - r) * 0.22
        if r > 0.55 and 0.82 < abs(math.sin(5 * a + ph * 2 + r * 3)):
            t -= 0.16
        return t
    sphere(L, ocx, ocy, orad, orad, ORB, 104, tw=orb_tw, rimk=0.6)
    px(L, ocx - orad * 0.45, ocy - orad * 0.5, 106, (240, 255, 235, 255))
    px(L, ocx - orad * 0.45 + 1, ocy - orad * 0.5, 106, (200, 255, 210, 255))
    L.glows.append((int(ocx), int(ocy), int(orad), ORB[5]))
    for k in range(3):                                   # shards of petrified stone orbiting
        aa = ph + k * 2.094
        sx_, sy_ = ocx + math.cos(aa) * (orad + 8), ocy + math.sin(aa) * (orad + 8) * 0.8
        z_ = 110 if math.sin(aa) > 0 else 3
        for (dx, dy, tt) in ((0, -2, 5), (-1, -1, 4), (0, -1, 6), (1, -1, 3), (-1, 0, 3), (0, 0, 5), (1, 0, 2), (0, 1, 2)):
            px(L, sx_ + dx, sy_ + dy, z_, STONE[tt] if k else BRONZE[tt])

    # ---- a big viper draped over the viewer's-left shoulder and chest, in front of the armour
    snake_path(L, [(HX - 20, HY - 8, 3.2), (HX - 27, HY + 6, 4.4), (X0 - 36, TY - 6, 5.0), (X0 - 26, TY + 12, 4.8), (X0 - 14, TY + 21, 4.2), (X0 - 8, TY + 30, 3.4), (X0 + 2, TY + 33, 2.8)],
               HAIR_B, 96, f, hs=1.8, jaw=0.55, sp=3.4, sgn=1.0, wave=1.2, phase=0.5, tongue=4)

    # ---- head: the petrifying gaze
    face(L, HX, HY, f)
    # crown of scalp scales at the hairline
    for k in range(-6, 7):
        px(L, HX + k * 2, HY - 18 + abs(k) // 2 + (1 if abs(k) > 4 else 0), 91, HAIR_A[2 + (k % 3)])

    # ---- compose
    c = Canvas(w, h)
    for i in range(w * h):
        if L.c[i] is not None:
            c.px[i] = L.c[i]
    # contact shadows: a pixel that sits well behind a neighbour is darkened (it reads as the occluded edge of coil-on-coil and part-on-part)
    zz_ = L.z
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            i = y * w + x
            if L.c[i] is None:
                continue
            zi = zz_[i]
            hit = 0
            for j in (i - 1, i - w, i - w - 1, i + 1, i + w):
                if L.c[j] is not None and zz_[j] > zi + 14.0:
                    hit = 2 if (j == i - 1 or j == i - w) else 1
                    break
            if hit:
                p = c.px[i]
                k = 0.58 if hit == 2 else 0.74
                c.px[i] = (int(p[0] * k * 0.92), int(p[1] * k), int(p[2] * k * 1.08 + 3), 255)
    # outline: dark violet-green derived from the neighbour, never teal-bright
    src = list(c.px)
    for y in range(h):
        for x in range(w):
            if src[y * w + x][3] == 0:
                best = None
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx_, ny_ = x + dx, y + dy
                    if 0 <= nx_ < w and 0 <= ny_ < h and src[ny_ * w + nx_][3] > 0:
                        nb = src[ny_ * w + nx_]
                        if best is None or sum(nb[:3]) < sum(best[:3]):
                            best = nb
                if best is not None:
                    c.px[y * w + x] = (int(best[0] * 0.30 + 12), int(best[1] * 0.24 + 6), int(best[2] * 0.34 + 20), 255)
    # glows: stepped, never translucent. occupied pixels lift toward the glow; empty pixels take a dithered halo.
    for (gx_, gy_, gr, gc) in L.glows:
        gx_, gy_, gr = int(round(gx_)), int(round(gy_)), int(round(gr))
        for yy in range(gy_ - gr - 7, gy_ + gr + 8):
            for xx in range(gx_ - gr - 7, gx_ + gr + 8):
                d = math.hypot(xx - gx_, yy - gy_)
                if d <= gr or not (0 <= xx < w and 0 <= yy < h):
                    continue
                p = c.get(xx, yy)
                e = d - gr
                if p[3] == 0:
                    if gr >= 4:
                        if e <= 2.6:
                            c.set(xx, yy, ORB[1] if e <= 1.4 else ORB[2])
                        elif e <= 5.2 and (xx + yy) % 2 == 0:
                            c.set(xx, yy, ORB[0])
                        elif e <= 7 and (xx % 2 == 0 and yy % 2 == 0):
                            c.set(xx, yy, ORB[0])
                elif e <= 3 and gr < 4:
                    k = 0.42 if e <= 1.6 else 0.2
                    c.set(xx, yy, tuple(int(p[i] + (gc[i] - p[i]) * k) for i in range(3)) + (255,))
    art.quantize(c, 118)
    return c
