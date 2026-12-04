"""boss3: multi-part boss art, drawn the way Terraria draws its own: a body sprite plus separate head and neck sprites that move and can be shot.

Bold shapes, three to five tones per material, about 40 colours a sprite: simpler than the pass-2 bosses (saved in gdada references) so it sits with the game's art.
Entry points: BODIES (kind -> fn(frame, w, h)), PARTS (name -> fn(frame, w, h)), NECKS (name -> fn(w, h)), and their default sizes.
"""
import math
from . import art
from .art import ramp, lit_ellipse, lit_poly, lit_line, outline_sel, specular
from .psprite import Canvas, hexc

HIDE = ramp("#3f9a52")       # the green hide
BELLY = ramp("#c9c07a")      # pale belly plates
BONE = ramp("#e6dcc0")
FLESH = ramp("#b8453f")
MOSS = ramp("#2a5f4e")
EYE = hexc("#ffd23a")
BLACK = hexc("#101018")


def _sway(frame, k=1.0):
    return math.sin(frame * math.pi / 2) * k


def hydra_body(frame, w=210, h=170):
    """The Hydra's body: a coil of heavy rings half-sunk in the swamp, three thick neck bases rising from it where the heads attach."""
    c = Canvas(w, h)
    f = frame
    bob = _sway(f, 1.5)
    swamp = ramp("#26483f")
    lit_ellipse(c, w / 2, h - 14, w / 2 - 3, 16, swamp)
    lit_line(c, (w - 30, h - 36), (w - 8, h - 70 + bob), 11, 4, HIDE)                                     # the tail
    for i, (cx, cy, rx, ry) in enumerate(((w / 2 - 8, h - 30, 84, 20), (w / 2 + 4, h - 50, 72, 20), (w / 2 - 2, h - 68, 58, 18))):   # three stacked coils
        lit_ellipse(c, cx, cy, rx, ry, HIDE)
        for k in range(-3, 4):
            c.line(int(cx + k * rx / 3.6), int(cy + ry * 0.2), int(cx + k * rx / 3.2), int(cy + ry * 0.8), HIDE[1])
    for i in range(7):
        lit_ellipse(c, 36 + i * 23, h - 24 + (i % 2), 9, 5, BELLY)                                         # belly plates on the front coil
    for sx, top in ((-58, 52), (0, 34), (58, 52)):                                                           # the neck bases
        cx = w / 2 + sx
        lit_poly(c, [(cx - 17, h - 66), (cx - 12, top + 6), (cx + 12, top + 6), (cx + 17, h - 66)], HIDE)
        lit_ellipse(c, cx, top + 6, 13, 8, HIDE)
        for yy in range(top + 16, h - 70, 12):
            c.line(cx - 12, yy, cx + 12, yy + 2, HIDE[1])
    for i in range(5):
        x = 52 + i * 26
        lit_poly(c, [(x - 5, 98), (x, 84 - (i % 2) * 4), (x + 5, 98)], MOSS)
    for i, (bx, by) in enumerate(((20, h - 10), (60, h - 6), (150, h - 8), (186, h - 12))):
        r = 2 + ((i + f) % 3 == 0)
        c.ellipse(bx, by - ((f + i) % 4), r, r, swamp[4], fill=False)
    outline_sel(c, 0.3)
    art.quantize(c, 42)
    return c


def hydra_head(frame, w=84, h=68, mood=0, skin=None, belly=None):
    """A snake head in profile, facing right: a wedge skull, a hinged jaw, a lime slit eye, two horns. `mood` picks the horns and the jaw.
    Drawn in a 64 by 52 design space and scaled to the canvas."""
    c = Canvas(w, h)
    skin = skin or HIDE
    S = w / 64.0
    q = lambda pts: [(x * S, y * S) for x, y in pts]
    open_ = (0, 6, 3, 8)[frame % 4] if mood != 1 else (4, 8, 4, 2)[frame % 4]
    cy = 24.0
    lit_poly(c, q([(6, cy - 12), (40, cy - 16), (58, cy - 4), (58, cy + 1), (10, cy + 6)]), HIDE)                          # the skull and upper jaw
    lit_poly(c, q([(8, cy + 6), (52, cy + 3 + open_), (48, cy + 9 + open_), (12, cy + 16)]), HIDE)                       # the lower jaw
    lit_poly(c, q([(54, cy + 1), (58, cy + 2), (52, cy + 3 + open_)]), FLESH, flat=True)                                  # the mouth
    for tx in (50, 40, 30):
        lit_poly(c, q([(tx, cy + 1), (tx + 3, cy + 1), (tx + 1, cy + 7)]), BONE, flat=True)                              # upper fangs
    lit_poly(c, q([(44, cy + 4 + open_), (47, cy + 4 + open_), (46, cy - 1 + open_)]), BONE, flat=True)
    lit_poly(c, q([(12, cy - 12), (4, cy - 22 - mood * 3), (20, cy - 14)]), BONE)                                           # horns
    lit_poly(c, q([(26, cy - 15), (24, cy - 24), (34, cy - 16)]), BONE)
    ex, ey = int(38 * S), int((cy - 6) * S)
    for dx in range(int(2 * S)):
        for dy in range(int(2 * S)):
            c.set(ex + dx, ey + dy, EYE)
    c.set(ex + int(S), ey + int(S), BLACK)
    c.line(int(34 * S), int((cy - 9) * S), int(44 * S), int((cy - 8) * S), BLACK)                                            # an angry brow
    c.set(int(56 * S), int((cy - 2) * S), BLACK)                                                                           # a nostril
    outline_sel(c, 0.3)
    art.quantize(c, 36)
    return c


def hydra_head_c(frame, w=104, h=84):
    return hydra_head(frame, w, h, mood=1)


VIPER = ramp("#2f8f95")
VIPER_BELLY = ramp("#e8c860")


def viper_head(frame, w=52, h=42):
    return hydra_head(frame, w, h, mood=2, skin=VIPER)


def viper_neck(w=14, h=14):
    c = Canvas(w, h)
    lit_ellipse(c, w / 2, h / 2, w / 2 - 1, h / 2 - 1, VIPER)
    lit_ellipse(c, w / 2 - 1, h / 2 + 2, w / 2 - 4, 2, VIPER_BELLY)
    outline_sel(c, 0.3)
    return c


def hydra_neck(w=22, h=22):
    """One neck segment: a scaled disc with a pale belly stripe, stamped along the neck's curve by the game."""
    c = Canvas(w, h)
    lit_ellipse(c, w / 2, h / 2, w / 2 - 1, h / 2 - 1, HIDE)
    lit_ellipse(c, w / 2 - 1, h / 2 + 3, w / 2 - 6, 3, BELLY)
    c.line(3, 5, w - 5, 4, HIDE[1]); c.line(2, h - 6, w - 4, h - 5, HIDE[1])
    outline_sel(c, 0.3)
    return c


# ------------------------------------------------------------------------------------------------ worms: a head (the boss) and a chain of segments
APEP = ramp("#5a3a8e")
APEP_GOLD = ramp("#d9a93a")
APEP_RED = ramp("#c23a46")
NID = ramp("#6e8f4a")
NID_BRUISE = ramp("#6a4a8a")
NID_GLOW = hexc("#4ee4c6")


def _worm_head(frame, w, h, skin, gold, eye, hood=None, horns=2):
    """A serpent head facing left (the game's native facing), a hinged jaw, big fangs, a crest. `hood` draws Apep's flared hood behind."""
    c = Canvas(w, h)
    S = w / 120.0
    q = lambda pts: [(x * S, y * S) for x, y in pts]
    op = (4, 12, 20, 9)[frame % 4]
    cy = 58.0
    if hood:
        fan = [(112, 84), (118, 40), (104, 12), (88, 6), (74, 14), (60, 4), (46, 16), (32, 10), (26, 34), (40, 70)]       # a flared cobra hood, scalloped on top
        lit_poly(c, q(fan), hood)
        for k in range(6):
            c.line(int((96 - k * 4) * S), int(70 * S), int((112 - k * 16) * S), int((22 + abs(k - 2) * 4) * S), APEP_GOLD[2])      # ribs
        for ex, ey in ((52, 36), (74, 28), (96, 36)):                                 # eye marks on the hood
            lit_ellipse(c, ex * S, ey * S, 5 * S, 5 * S, APEP_RED)
            c.set(int(ex * S), int(ey * S), hexc("#ffe27a"))
    elif horns:
        lit_poly(c, q([(104, 80), (112, 60), (84, 30), (70, 52)]), skin)             # a heavy neck mass behind the head
    lit_poly(c, q([(104, cy - 14), (60, cy - 26), (12, cy - 8), (6, cy + 2), (60, cy + 6), (104, cy + 4)]), skin)        # skull and upper jaw
    lit_poly(c, q([(104, cy + 6), (60, cy + 8 + op), (14, cy + 6 + op), (20, cy + 16 + op), (60, cy + 20 + op), (100, cy + 18)]), skin)   # lower jaw
    lit_poly(c, q([(14, cy + 3), (60, cy + 6), (60, cy + 8 + op), (14, cy + 6 + op)]), APEP_RED if hood else FLESH, flat=True)     # mouth
    lit_poly(c, q([(30, cy - 17), (96, cy - 22), (98, cy - 18), (32, cy - 12)]), gold, flat=True)                     # a gold crest stripe
    for tx in (16, 28, 40, 52):
        lit_poly(c, q([(tx, cy + 3), (tx + 5, cy + 4), (tx + 1, cy + 14)]), BONE, flat=True)                                # upper fangs
        lit_poly(c, q([(tx + 4, cy + 7 + op), (tx + 8, cy + 7 + op), (tx + 6, cy - 1 + op)]), BONE, flat=True)               # lower teeth
    if horns:
        lit_poly(c, q([(80, cy - 24), (96, cy - 54), (92, cy - 20)]), gold)
        lit_poly(c, q([(64, cy - 26), (70, cy - 50), (76, cy - 24)]), gold)
    ex, ey = int(30 * S), int((cy - 14) * S)
    for dx in range(int(4 * S)):
        for dy in range(int(3 * S)):
            c.set(ex + dx, ey + dy, eye)
    c.set(ex + int(2 * S), ey + int(S), BLACK)
    c.line(int(24 * S), int((cy - 20) * S), int(42 * S), int((cy - 16) * S), BLACK)                                         # a heavy brow
    outline_sel(c, 0.3)
    art.quantize(c, 44)
    return c


def apep_head(frame, w=150, h=140):
    return _worm_head(frame, w, h, APEP, APEP_GOLD, hexc("#ffd23a"), hood=ramp("#9a5bd8"))


def nidhogg_head(frame, w=150, h=120):
    return _worm_head(frame, w, h, NID, BONE, NID_GLOW, hood=None, horns=2)


def _seg(w, h, skin, stripe):
    c = Canvas(w, h)
    lit_ellipse(c, w / 2, h / 2, w / 2 - 1, h / 2 - 1, skin)
    lit_ellipse(c, w / 2 - 2, h * 0.7, w / 2 - 7, h * 0.2, stripe)                 # a belly plate
    for k in (-1, 1):
        c.line(int(w / 2 + k * (w / 2 - 6)), 4, int(w / 2 + k * (w / 2 - 4)), h - 5, skin[1])
    outline_sel(c, 0.3)
    return c


def _tip(w, h, skin, tipc):
    c = Canvas(w, h)
    lit_poly(c, [(2, 2), (w - 2, 2), (w - 5, h * 0.5), (w / 2, h - 1), (5, h * 0.5)], skin)
    lit_poly(c, [(w / 2 - 4, h * 0.55), (w / 2 + 4, h * 0.55), (w / 2, h - 1)], tipc, flat=True)
    outline_sel(c, 0.3)
    return c


def apep_seg(frame=0, w=44, h=44):
    return _seg(w, h, APEP, APEP_GOLD)


def apep_tail(frame=0, w=44, h=44):
    return _tip(w, h, APEP, APEP_GOLD)


def nidhogg_seg(frame=0, w=44, h=44):
    return _seg(w, h, NID, NID_BRUISE)


def nidhogg_tail(frame=0, w=44, h=44):
    return _tip(w, h, NID, BONE)


# ------------------------------------------------------------------------------------------------ the Forgotten Pharaoh's soul-hands and Fenrir's chains
WRAP = ramp("#d9cfa8")
WRAP_STAIN = ramp("#9a7a4a")
IRON = ramp("#8a929c")
TEAL = hexc("#5fe8d8")


def forgotten_body(frame, w=190, h=230):
    """The pass-2 Forgotten Pharaoh without his streamers (they are separate shootable parts now)."""
    from . import boss2_khemet_forgotten as m
    m.NO_PARTS = True
    try:
        return m.boss_forgotten(frame, w, h)
    finally:
        m.NO_PARTS = False


def fenrir_body(frame, w=272, h=176):
    """The pass-2 Fenrir with his collar and cuffs but without the snapped chains (separate parts now)."""
    from . import boss2_asgard_fenrir as m
    m.NO_PARTS = True
    try:
        return m.boss_fenrir(frame, w, h)
    finally:
        m.NO_PARTS = False


def soul_hand(frame=0, w=44, h=44):
    """A spectral bandaged hand reaching left: a wrapped palm, four bony fingers, a teal soul-ember in the palm."""
    c = Canvas(w, h)
    lit_ellipse(c, 28, 22, 12, 11, WRAP)
    for i, y in enumerate((9, 16, 23, 30)):
        lit_line(c, (22, y), (4 + (i % 2) * 3, y + (i - 1.5) * 2), 3.0, 1.6, BONE)
    lit_poly(c, [(36, 14), (44, 18), (44, 28), (36, 32)], WRAP_STAIN)
    for k in range(3):
        c.line(20 + k * 5, 14, 22 + k * 5, 32, WRAP[1])
    c.set(26, 22, TEAL); c.set(27, 22, TEAL); c.set(26, 23, TEAL); c.set(27, 21, hexc("#d6fff8"))
    outline_sel(c, 0.3)
    return c


def bandage_link(w=16, h=12):
    c = Canvas(w, h)
    lit_ellipse(c, w / 2, h / 2, w / 2 - 1, h / 2 - 1, WRAP)
    c.line(2, h // 2, w - 3, h // 2 + 1, WRAP_STAIN[2])
    outline_sel(c, 0.3)
    return c


def shackle(frame=0, w=30, h=30):
    """Gleipnir's snapped end: an iron cuff with a half-open link and a frost-blue glint."""
    c = Canvas(w, h)
    lit_ellipse(c, w / 2, h / 2, 12, 12, IRON)
    lit_ellipse(c, w / 2, h / 2, 6, 6, [(0, 0, 0, 0)] * 5)
    lit_poly(c, [(w / 2 - 4, 1), (w / 2 + 4, 1), (w / 2 + 3, 7), (w / 2 - 3, 7)], IRON)
    c.set(8, 8, hexc("#bfe8ff")); c.set(9, 8, hexc("#bfe8ff"))
    outline_sel(c, 0.3)
    return c


def chain_link(w=16, h=10):
    c = Canvas(w, h)
    lit_ellipse(c, w / 2, h / 2, w / 2 - 1, h / 2 - 1, IRON)
    lit_ellipse(c, w / 2, h / 2, w / 2 - 5, h / 2 - 3, [(0, 0, 0, 0)] * 5)
    outline_sel(c, 0.3)
    return c


BODIES = {"hydra_body": hydra_body, "apep_head": apep_head, "nidhogg_head": nidhogg_head, "forgotten_body": forgotten_body, "fenrir_body": fenrir_body}
SOFT_BODIES = {"forgotten_body", "fenrir_body"}     # pass-2 art in a body-only form: they take the same palette softening as the pass-2 bosses
BODY_SIZE = {"hydra_body": (210, 170), "apep_head": (150, 140), "nidhogg_head": (150, 120), "forgotten_body": (190, 230), "fenrir_body": (272, 176)}
PARTS = {"hydra_head": hydra_head, "hydra_head_c": hydra_head_c, "viper_head": viper_head, "apep_seg": apep_seg, "apep_tail": apep_tail, "nidhogg_seg": nidhogg_seg, "nidhogg_tail": nidhogg_tail, "soul_hand": soul_hand, "shackle": shackle}
PART_SIZE = {"hydra_head": (84, 68), "hydra_head_c": (104, 84), "viper_head": (52, 42), "apep_seg": (44, 44), "apep_tail": (44, 44), "nidhogg_seg": (44, 44), "nidhogg_tail": (44, 44), "soul_hand": (44, 44), "shackle": (30, 30)}
NECKS = {"hydra_neck": hydra_neck, "viper_neck": viper_neck, "bandage": bandage_link, "chain": chain_link}
