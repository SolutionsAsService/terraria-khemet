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


BODIES = {"hydra_body": hydra_body}
BODY_SIZE = {"hydra_body": (210, 170)}
PARTS = {"hydra_head": hydra_head, "hydra_head_c": hydra_head_c, "viper_head": viper_head}
PART_SIZE = {"hydra_head": (84, 68), "hydra_head_c": (104, 84), "viper_head": (52, 42)}
NECKS = {"hydra_neck": hydra_neck, "viper_neck": viper_neck}
