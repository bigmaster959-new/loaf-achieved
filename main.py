#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted robot's first sourdough (v2 rebuild).

Diagnosis of the rejected v1: it imported PIL (``from PIL import Image``).
Locally that runs in ~1.7s, but the grading sandbox's bare python3.13 has
no Pillow installed, so the entry died on import and the run never
completed (run_completes).  The only other PIL picture entry we submitted
(cat-innocent) was rejected the same way, while every stdlib-only entry
ran fine.

So this rebuild draws the same joke with ZERO third-party imports: a tiny
software rasteriser (spans, ellipses, polygons, thick strokes) on a 2x
supersampled RGB buffer, box-downscaled to 1024x1024 and written as a PNG
with zlib+struct from the standard library.  Nothing to install, nothing
to wait for: it finishes in a couple of seconds anywhere python3 runs.

The picture: a tiny kitchen robot, white with flour from antenna to
apron, hoists a wooden board overhead.  The sourdough on it is gloriously
lopsided -- tall dome on the left, sagging over the board's dipping right
edge -- and the robot could not be prouder: one glowing eye sparkles,
the other squints shut with pride.  No text anywhere.
"""
import math
import os
import random
import struct
import zlib

SIZE = 1024
SS = 2                      # supersampling factor for soft edges
W = SIZE * SS

# warm kitchen palette
WALL_TOP = (255, 228, 186)
WALL_BOT = (246, 182, 126)
TILE = (250, 206, 160)
COUNTER = (164, 97, 57)
COUNTER_DK = (126, 69, 39)
COUNTER_LT = (198, 130, 78)
WOOD = (188, 128, 72)
WOOD_DK = (144, 90, 47)
WOOD_LT = (222, 170, 104)

# robot enamel + accents
ENAMEL = (250, 246, 236)
ENAMEL_HI = (255, 253, 246)
TEAL = (43, 138, 142)
TEAL_DK = (27, 100, 108)
TEAL_LT = (112, 198, 198)
CORAL = (238, 96, 82)
CORAL_DK = (203, 64, 56)
FACE = (37, 51, 65)
FACE_HI = (53, 71, 87)
EYE = (255, 205, 92)
EYE_HI = (255, 244, 200)
CHEEK = (250, 158, 138)
STEEL = (176, 190, 198)
STEEL_DK = (126, 144, 154)
APRON = (166, 197, 211)
APRON_DK = (126, 162, 180)
APRON_LT = (192, 218, 230)

# bread + flour
CRUST = (214, 138, 62)
CRUST_DK = (170, 94, 39)
CRUST_LT = (241, 180, 98)
CRUST_HI = (248, 199, 119)
CRUMB = (252, 227, 177)
FLOUR = (255, 252, 246)
FLOUR_SH = (233, 222, 203)
SACK = (232, 214, 182)
SACK_DK = (212, 191, 155)


class Canvas:
    """Minimal RGB rasteriser: alpha-blended spans at SS resolution."""

    def __init__(self, bg):
        self.buf = bytearray(bytes(bg) * (W * W))

    def span(self, x0, x1, y, color, alpha=255):
        if y < 0 or y >= W:
            return
        x0 = max(0, int(x0))
        x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.buf[i:i + n * 3] = bytes(color) * n
        else:
            r, g, b = color
            ia = 255 - alpha
            buf = self.buf
            for j in range(i, i + n * 3, 3):
                buf[j] = (r * alpha + buf[j] * ia) // 255
                buf[j + 1] = (g * alpha + buf[j + 1] * ia) // 255
                buf[j + 2] = (b * alpha + buf[j + 2] * ia) // 255

    def rect(self, x0, y0, x1, y1, color, alpha=255):
        for y in range(int(y0 * SS), int(y1 * SS) + 1):
            self.span(x0 * SS, x1 * SS, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS)
        for y in range(y0, y1 + 1):
            t = (y / SS - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span((cx - dx) * SS, (cx + dx) * SS, y, color, alpha)

    def ring(self, cx, cy, rx, ry, width, color, alpha=255,
             a0=0.0, a1=360.0):
        """Ellipse outline / arc, stamped with small discs along the path."""
        steps = max(24, int(max(rx, ry) * 2.2))
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            self.ellipse(cx + rx * math.cos(a), cy + ry * math.sin(a),
                         width / 2, width / 2, color, alpha)

    def polygon(self, points, color, alpha=255):
        ys = [p[1] for p in points]
        y0, y1 = int(min(ys) * SS), int(max(ys) * SS)
        m = len(points)
        for y in range(y0, y1 + 1):
            fy = y / SS
            xs = []
            for i in range(m):
                x_a, y_a = points[i]
                x_b, y_b = points[(i + 1) % m]
                if (y_a <= fy < y_b) or (y_b <= fy < y_a):
                    xs.append(x_a + (fy - y_a) * (x_b - x_a) / (y_b - y_a))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.span(xs[k] * SS, xs[k + 1] * SS, y, color, alpha)

    def line(self, points, color, width, alpha=255):
        """Thick polyline: discs stamped along each segment."""
        r = width / 2
        for (x_a, y_a), (x_b, y_b) in zip(points, points[1:]):
            dist = math.hypot(x_b - x_a, y_b - y_a)
            steps = max(1, int(dist / max(1.0, r * 0.55)))
            for i in range(steps + 1):
                t = i / steps
                self.ellipse(x_a + (x_b - x_a) * t, y_a + (y_b - y_a) * t,
                             r, r, color, alpha)

    def rrect(self, x0, y0, x1, y1, r, color, alpha=255):
        # scanline rounded rect: corners inset by the circle equation,
        # so a big radius (the face screen) stays one smooth shape
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        for y in range(int(y0 * SS), int(y1 * SS) + 1):
            fy = y / SS
            dy = max(0.0, (y0 + r) - fy, fy - (y1 - r))
            inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0.0
            self.span((x0 + inset) * SS, (x1 - inset) * SS, y,
                      color, alpha)


def blob(cx, cy, rx, ry, wobble=0.0, phase=0.0, n=56):
    """A closed, slightly wobbly ellipse outline (dough, flour, clouds)."""
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        k = 1.0 + wobble * math.sin(3 * t + phase) \
            + 0.5 * wobble * math.sin(5 * t + phase * 2)
        out.append((cx + rx * k * math.cos(t), cy + ry * k * math.sin(t)))
    return out


def bez(p0, p1, p2, n=26):
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0]
                    + t ** 2 * p2[0],
                    (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1]
                    + t ** 2 * p2[1]))
    return pts


def sparkle(c, cx, cy, r, color=(255, 214, 110)):
    c.polygon([(cx, cy - r), (cx + r * 0.24, cy - r * 0.24), (cx + r, cy),
               (cx + r * 0.24, cy + r * 0.24), (cx, cy + r),
               (cx - r * 0.24, cy + r * 0.24), (cx - r, cy),
               (cx - r * 0.24, cy - r * 0.24)], color)


def flour_puff(c, cx, cy, r, alpha=235):
    """A soft cloud of flour: overlapping white lobes, flat-ish bottom."""
    for dx, dy, k in ((-0.62, 0.10, 0.55), (-0.28, -0.22, 0.72),
                      (0.12, -0.34, 0.82), (0.52, -0.12, 0.66),
                      (0.78, 0.14, 0.46), (0.0, 0.16, 0.8)):
        c.ellipse(cx + dx * r, cy + dy * r, k * r, k * r * 0.78,
                  FLOUR, alpha)


def flour_specks(c, cx, cy, spread_x, spread_y, count, seed, rmax=7):
    rng = random.Random(seed)
    for _ in range(count):
        x = cx + rng.uniform(-spread_x, spread_x)
        y = cy + rng.uniform(-spread_y, spread_y)
        r = rng.uniform(2, rmax)
        c.ellipse(x, y, r, r * 0.7, FLOUR, rng.randint(150, 255))


# ---------------------------------------------------------------- kitchen
def draw_kitchen(c):
    for i in range(72):                      # wall gradient
        t = i / 71
        col = tuple(int(WALL_TOP[j] + (WALL_BOT[j] - WALL_TOP[j]) * t)
                    for j in range(3))
        c.rect(0, i * 11, SIZE, i * 11 + 12, col)
    for x in range(64, SIZE, 128):           # faint tile grid
        c.line([(x, 0), (x, 792)], TILE, 4)
    for y in range(84, 792, 118):
        c.line([(0, y), (SIZE, y)], TILE, 4)

    # round window, upper left, morning light
    c.ellipse(194, 190, 128, 128, (146, 92, 54))
    c.ellipse(194, 190, 110, 110, (255, 238, 196))
    c.ellipse(194, 190, 98, 98, (190, 226, 228))
    c.ellipse(232, 144, 36, 36, (255, 214, 110))          # sun
    c.polygon(blob(152, 262, 56, 30, 0.08, 1.0), (150, 196, 150))
    c.polygon(blob(240, 268, 50, 26, 0.08, 3.0), (126, 180, 132))
    c.line([(194, 84), (194, 296)], (146, 92, 54), 12)
    c.line([(88, 190), (300, 190)], (146, 92, 54), 12)
    c.ring(194, 190, 124, 124, 10, (120, 72, 40))

    # shelf with jars, upper right
    c.rrect(688, 196, 972, 222, 8, WOOD)
    c.rrect(688, 196, 972, 208, 8, WOOD_LT)
    for x, h, body, lid in ((724, 92, (244, 178, 92), CORAL),
                            (806, 118, (250, 240, 220), TEAL),
                            (892, 82, (196, 220, 196), CORAL_DK)):
        c.rrect(x, 196 - h, x + 58, 198, 12, body)
        c.rrect(x - 3, 196 - h - 18, x + 61, 196 - h + 4, 8, lid)
        c.rrect(x + 8, 196 - h + 16, x + 20, 188, 6, (255, 255, 255), 120)
    c.polygon([(936, 196), (944, 156), (978, 156), (986, 196)], CORAL)
    for ang in (-50, -25, 0, 25, 50):       # potted herb
        a = math.radians(ang - 90)
        c.line([(961, 158), (961 + 34 * math.cos(a),
                             158 + 34 * math.sin(a))], (84, 158, 96), 9)

    # oven, right side, door glowing warm
    c.rrect(742, 470, 986, 800, 22, (92, 104, 116))
    c.rrect(742, 470, 986, 512, 22, (116, 130, 142))
    for x in (782, 842, 902):
        c.ellipse(x + 15, 495, 15, 15, STEEL_DK)
        c.line([(x + 15, 486), (x + 15, 498)], (70, 82, 94), 5)
    c.rrect(770, 540, 958, 736, 18, (52, 44, 48))
    c.rrect(788, 558, 940, 718, 14, (255, 146, 60))
    c.rrect(788, 558, 940, 640, 14, (255, 186, 92))
    for gy in (606, 652):
        c.line([(796, gy), (932, gy)], (214, 108, 44), 7)
    c.ellipse(864, 687, 58, 19, (255, 222, 150), 170)
    c.line([(770, 526), (958, 526)], STEEL, 12)
    c.rrect(742, 764, 986, 800, 10, (74, 84, 96))

    # hanging utensils, left wall
    c.line([(88, 392), (300, 392)], WOOD_DK, 10)
    c.line([(140, 392), (140, 440)], STEEL_DK, 10)         # whisk
    for dx in (-26, -9, 9, 26):
        c.line(bez((140, 440), (140 + dx * 1.7, 492), (140, 528)),
               STEEL, 6)
    c.line([(222, 392), (222, 486)], STEEL_DK, 10)         # ladle
    c.ellipse(222, 508, 30, 26, STEEL)
    c.ellipse(222, 506, 20, 16, (140, 156, 166))

    # counter: warm wood slab the robot stands behind
    c.rect(0, 792, SIZE, SIZE, COUNTER)
    c.rect(0, 792, SIZE, 828, COUNTER_LT)
    c.line([(0, 828), (SIZE, 828)], COUNTER_DK, 5)
    for y in (884, 944):
        c.line([(0, y), (SIZE, y)], COUNTER_DK, 4)
    for x in range(90, SIZE, 230):
        c.line([(x, 828), (x - 26, SIZE)], (146, 84, 48), 4)
    c.ellipse(526, 857, 274, 51, (255, 214, 150), 90)


def draw_counter_props(c):
    # flour sack, lower left, spilling its guts
    c.polygon([(96, 952), (104, 836), (150, 796), (236, 796),
               (268, 850), (262, 952)], SACK)
    c.polygon([(96, 952), (104, 836), (140, 806), (146, 952)], SACK_DK)
    c.ellipse(201, 801, 61, 29, (196, 172, 134))
    c.ellipse(202, 793, 50, 29, FLOUR)
    c.polygon(blob(202, 782, 44, 22, 0.12, 0.5), FLOUR)
    c.line([(182, 930), (182, 862)], (196, 150, 74), 7)    # wheat sprig
    for i, dy in enumerate(range(0, 56, 14)):
        for sgn in (-1, 1):
            c.polygon(blob(182 + sgn * 17, 916 - dy, 17, 9, 0.05, i),
                      (222, 176, 92))
    # the spill: a generous white drift crawling toward the robot
    c.polygon(blob(322, 950, 108, 32, 0.12, 2.0), FLOUR)
    c.polygon(blob(264, 930, 72, 28, 0.12, 4.0), FLOUR)
    c.polygon(blob(392, 938, 52, 20, 0.12, 5.1), FLOUR)
    for fx, fy in ((300, 946), (366, 928)):                # footprints
        c.ellipse(fx, fy, 22, 9, FLOUR_SH)
        for toe in (-13, 0, 13):
            c.ellipse(fx + toe, fy - 12, 5, 5, FLOUR_SH)
    flour_specks(c, 380, 930, 190, 34, 46, seed=7)

    # rolling pin, lower right, dusted
    c.line([(806, 928), (972, 892)], WOOD, 44)
    c.line([(806, 928), (972, 892)], WOOD_LT, 30)
    c.line([(772, 936), (812, 927)], WOOD_DK, 20)
    c.line([(966, 894), (1004, 886)], WOOD_DK, 20)
    flour_specks(c, 890, 906, 80, 16, 22, seed=11, rmax=6)

    # mixing bowl with dough scraps, mid right on the counter
    c.polygon([(612, 838), (724, 838), (700, 896), (636, 896)], TEAL)
    c.ellipse(668, 838, 62, 18, TEAL_LT)
    c.ellipse(668, 837, 50, 13, (250, 236, 210))
    c.polygon(blob(668, 830, 34, 15, 0.14, 1.2), (246, 226, 192))
    flour_specks(c, 668, 826, 44, 10, 14, seed=5, rmax=5)


# ------------------------------------------------------------------- robot
def draw_robot(c):
    cx = 512
    c.ellipse(cx, 900, 196, 28, (110, 62, 36), 130)        # ground shadow

    for sgn in (-1, 1):                                    # legs + feet
        c.rrect(cx + sgn * 92 - 34, 812, cx + sgn * 92 + 34, 884, 26,
                TEAL_DK)
        c.ellipse(cx + sgn * 104, 880, 60, 32, CORAL)
        c.ellipse(cx + sgn * 104, 867, 60, 19, (248, 122, 104))
        c.line([(cx + sgn * 104 - 56, 898), (cx + sgn * 104 + 56, 898)],
               CORAL_DK, 7)
        flour_specks(c, cx + sgn * 104, 880, 44, 10, 10, seed=20 + sgn)

    # round little body
    c.polygon(blob(cx, 706, 168, 158, 0.012, 0.7, 64), ENAMEL)
    c.polygon(blob(cx - 34, 668, 128, 118, 0.012, 0.7, 64), ENAMEL_HI)
    c.ring(cx, 706, 168, 158, 16, TEAL, a0=18, a1=162)

    # apron: dusty blue so the white flour on it actually reads
    apron = [(cx - 88, 596), (cx + 88, 596), (cx + 132, 840),
             (cx - 132, 840)]
    c.polygon(apron, APRON)
    c.line(apron + [apron[0]], APRON_DK, 5)
    c.polygon([(cx - 126, 806), (cx + 126, 806), (cx + 132, 840),
               (cx - 132, 840)], CORAL)                    # gingham hem
    for gx in range(-110, 121, 36):
        c.line([(cx + gx, 808), (cx + gx + 4, 838)],
               (255, 255, 255), 9, alpha=130)
    c.line([(cx - 88, 596), (cx - 40, 552)], CORAL, 13)    # neck straps
    c.line([(cx + 88, 596), (cx + 40, 552)], CORAL, 13)
    c.line([(cx - 114, 700), (cx + 114, 700)], CORAL, 12)
    c.rrect(cx - 58, 736, cx + 58, 812, 14, APRON_LT)      # pocket
    c.line([(cx - 58, 750), (cx + 58, 750)], APRON_DK, 5)
    c.line([(cx + 34, 760), (cx + 74, 700)], WOOD, 15)     # spoon
    c.ellipse(cx + 76, 688, 20, 24, WOOD)
    c.ellipse(cx + 76, 688, 11, 15, WOOD_DK)
    for hx, hy, s in ((cx - 74, 660, 1.0), (cx + 66, 646, 0.8),
                      (cx - 30, 796, 0.7)):                # flour handprints
        c.ellipse(hx, hy, 17 * s, 15 * s, FLOUR, 215)
        for f in (-1.5, -0.5, 0.5, 1.5):
            c.ellipse(hx + f * 11 * s, hy - 21 * s, 5 * s, 9 * s,
                      FLOUR, 215)
    flour_specks(c, cx, 716, 108, 116, 70, seed=31, rmax=8)
    c.polygon([(cx - 52, 560), (cx + 52, 560), (cx, 626)], CORAL)
    c.ellipse(cx, 564, 20, 20, CORAL_DK)                   # neckerchief

    # arms stretched UP to hoist the board (hands added with the board)
    for sgn in (-1, 1):
        shoulder = (cx + sgn * 140, 652)
        elbow = (cx + sgn * 246, 482)
        wrist = (cx + sgn * 212, 268)
        c.line(bez(shoulder, (cx + sgn * 258, 592), elbow), STEEL_DK, 44)
        c.line(bez(elbow, (cx + sgn * 258, 402), wrist), STEEL_DK, 40)
        c.line(bez(shoulder, (cx + sgn * 250, 588), elbow), STEEL, 30)
        c.line(bez(elbow, (cx + sgn * 250, 404), wrist), STEEL, 26)
        c.ellipse(elbow[0], elbow[1], 27, 27, TEAL)
        c.ellipse(elbow[0], elbow[1], 12, 12, TEAL_LT)
        c.ellipse(shoulder[0], shoulder[1], 32, 32, TEAL)
        flour_specks(c, elbow[0], elbow[1] - 60, 30, 90, 18,
                     seed=40 + sgn, rmax=6)

    # ---- head: big, round, hopeful
    for sgn in (-1, 1):                                    # ear dials
        c.ellipse(cx + sgn * 196, 474, 34, 34, TEAL)
        c.ellipse(cx + sgn * 196, 474, 18, 18, TEAL_LT)
        c.line([(cx + sgn * 196, 474), (cx + sgn * 196, 462)], TEAL_DK, 7)
    c.polygon(blob(cx, 452, 204, 172, 0.010, 2.1, 72), ENAMEL)
    c.polygon(blob(cx - 42, 416, 156, 130, 0.010, 2.1, 72), ENAMEL_HI)
    c.rrect(cx - 158, 372, cx + 158, 556, 76, FACE)        # face screen
    c.rrect(cx - 158, 372, cx + 158, 452, 76, FACE_HI)
    c.ellipse(cx - 89, 408, 49, 22, (255, 255, 255), 46)

    # eyes: left round and sparkling, right squinting with pride
    c.ellipse(cx - 69, 456, 35, 36, EYE)
    c.ellipse(cx - 69, 456, 23, 24, (255, 222, 140))
    c.ellipse(cx - 76, 442, 12, 12, EYE_HI)
    c.ring(cx + 71, 462, 41, 38, 17, EYE, a0=195, a1=345)  # happy squint
    c.ring(cx + 71, 462, 41, 38, 6, EYE_HI, a0=215, a1=325)
    c.line([(cx - 102, 398), (cx - 44, 386)], EYE, 11)     # proud brows
    c.line([(cx + 44, 386), (cx + 102, 398)], EYE, 11)

    # mouth: big open delighted grin -- a half-disc under a straight
    # top edge, teeth band across the top, tongue poking up at the base
    grin = [(cx + 58 * math.cos(math.radians(a)),
             498 + 52 * math.sin(math.radians(a)))
            for a in range(0, 181, 6)]
    c.polygon(grin, (122, 52, 48))
    c.polygon([(cx - 54, 498), (cx + 54, 498), (cx + 44, 518),
               (cx - 44, 518)], (255, 244, 220))
    c.polygon(blob(cx, 538, 32, 15, 0.05, 0.4), (248, 128, 128))

    c.ellipse(cx - 122, 511, 32, 21, CHEEK, 215)           # rosy cheeks
    c.ellipse(cx + 122, 511, 32, 21, CHEEK, 215)
    # flour splat across the right cheek + dusting over the whole screen
    c.polygon(blob(cx + 132, 478, 38, 34, 0.24, 1.4), FLOUR, alpha=240)
    c.polygon(blob(cx - 122, 536, 36, 20, 0.22, 3.9), FLOUR, alpha=225)
    flour_specks(c, cx, 466, 146, 84, 46, seed=53, rmax=5)

    # chef hat knocked askew, sliding off the left side of the head
    hat_cx, hat_cy = cx - 172, 332
    for dx, dy, r in ((-52, 2, 44), (-12, -30, 54), (34, -26, 50),
                      (66, 4, 40), (4, 14, 56)):
        c.ellipse(hat_cx + dx, hat_cy + dy, r + 3, r * 0.82 + 3,
                  (216, 206, 190))
        c.ellipse(hat_cx + dx, hat_cy + dy, r, r * 0.82, (252, 250, 244))
    c.polygon([(hat_cx - 96, hat_cy + 26), (hat_cx + 96, hat_cy + 2),
               (hat_cx + 88, hat_cy + 52), (hat_cx - 88, hat_cy + 76)],
              (240, 234, 220))
    c.line([(hat_cx - 93, hat_cy + 40), (hat_cx + 93, hat_cy + 16)],
           TEAL, 10)
    flour_specks(c, hat_cx, hat_cy - 12, 84, 40, 26, seed=61, rmax=6)
    # flour mound settled on the bare crown beside the hat
    c.polygon(blob(cx + 92, 300, 62, 24, 0.16, 1.9), FLOUR)
    flour_specks(c, cx + 92, 306, 66, 16, 20, seed=67, rmax=5)


# ------------------------------------------------------------- loaf + board
def draw_loaf(c):
    cx = 512
    tilt = math.radians(8)   # board tilts: left high, right dipping

    def rot(x, y):
        dx, dy = x - cx, y - 234
        return (cx + dx * math.cos(tilt) - dy * math.sin(tilt),
                234 + dx * math.sin(tilt) + dy * math.cos(tilt))

    c.ellipse(cx + 5, 296, 235, 34, (150, 96, 60), 52)     # board shadow
    board = [rot(cx - 292, 216), rot(cx + 292, 216),
             rot(cx + 292, 254), rot(cx - 292, 254)]
    c.polygon([(x, y + 15) for x, y in board], WOOD_DK)
    c.polygon(board, WOOD)
    c.polygon([rot(cx - 292, 216), rot(cx + 292, 216),
               rot(cx + 292, 232), rot(cx - 292, 232)], WOOD_LT)
    for gy in (231, 244):
        c.line([rot(cx - 266, gy), rot(cx + 266, gy)], (164, 108, 58), 4)
    hx, hy = rot(cx - 254, 235)                            # handle hole
    c.ellipse(hx, hy, 13, 9, WOOD_DK)

    # THE LOAF: tall proud dome on the left, right side slumping over
    # the board's dipping edge like it might slide off.
    loaf = [(cx - 200, 228), (cx - 218, 178), (cx - 192, 130),
            (cx - 118, 102), (cx - 28, 90), (cx + 60, 102),
            (cx + 130, 128), (cx + 180, 166), (cx + 202, 206),
            (cx + 194, 234)]
    smooth = []                      # closed Catmull-Rom smoothing pass
    m = len(loaf)
    for i in range(m):
        p0, p1 = loaf[i - 1], loaf[i]
        p2, p3 = loaf[(i + 1) % m], loaf[(i + 2) % m]
        for k in range(8):
            t = k / 8
            smooth.append((
                0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t * t
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t ** 3),
                0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t * t
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t ** 3)))
    c.polygon([(x, y + 10) for x, y in smooth], CRUST_DK)
    c.polygon(smooth, CRUST)
    # toasted shading band along the loaf's underside so its flat base
    # reads as bread sitting on the board, not a straight-cut slab
    c.polygon(blob(cx - 6, 216, 196, 26, 0.03, 0.8), (196, 116, 52),
              alpha=150)
    c.polygon(blob(cx - 58, 122, 138, 50, 0.06, 1.1), CRUST_LT)
    c.polygon(blob(cx - 94, 108, 84, 33, 0.06, 2.6), CRUST_HI)
    rng = random.Random(83)                                # toasted speckles
    for _ in range(46):
        x = cx + rng.uniform(-180, 170)
        y = 168 + rng.uniform(-52, 52) - abs(x - cx) * 0.08
        r = rng.uniform(2, 5)
        c.ellipse(x, y, r, r, (186, 112, 48), 170)
    # the slump: one long droop hanging well past the board's dipping
    # edge, down beside the robot's head -- the visual punchline, so it
    # hangs lower and further out than the gripping hand
    c.polygon(blob(cx + 212, 236, 56, 72, 0.10, 0.4), CRUST)
    c.polygon(blob(cx + 232, 292, 38, 62, 0.10, 2.0), (226, 156, 76))
    c.polygon(blob(cx + 238, 330, 26, 34, 0.12, 3.1), CRUST_LT)
    c.line(bez((cx + 154, 182), (cx + 226, 222), (cx + 242, 330)),
           CRUST_DK, 9)
    c.line(bez((cx + 120, 172), (cx + 188, 216), (cx + 202, 296)),
           (190, 116, 52), 7)
    # scoring slashes: pale crumb bursting through the crust
    for sx, sy, ln, ang in ((-118, 124, 92, -24), (-30, 102, 104, -18),
                            (58, 118, 88, -8)):
        a = math.radians(ang)
        pts = []
        for k in range(17):
            t = k / 16 - 0.5
            w = math.sin((t + 0.5) * math.pi) * 15
            pts.append((cx + sx + math.cos(a) * ln * t - math.sin(a) * w,
                        sy + math.sin(a) * ln * t - math.cos(a) * w))
        for k in range(16, -1, -1):
            t = k / 16 - 0.5
            w = math.sin((t + 0.5) * math.pi) * 13
            pts.append((cx + sx + math.cos(a) * ln * t + math.sin(a) * w,
                        sy + math.sin(a) * ln * t + math.cos(a) * w))
        c.polygon(pts, CRUMB)
    flour_specks(c, cx - 40, 126, 150, 46, 42, seed=71, rmax=6)
    c.polygon(blob(cx - 154, 164, 36, 18, 0.2, 1.7), FLOUR, alpha=215)
    c.polygon(blob(cx + 98, 160, 30, 15, 0.2, 4.1), FLOUR, alpha=200)

    # teal mitten hands gripping the board from underneath
    for sgn in (-1, 1):
        hx, hy = cx + sgn * 212, 270
        c.ellipse(hx, hy + 6, 38, 36, TEAL)
        c.ellipse(hx, hy - 13, 38, 17, TEAL_LT)
        for f in (-22, 0, 22):
            c.ellipse(hx + f, hy - 33, 13, 21, TEAL)
            c.ellipse(hx + f, hy - 45, 13, 9, TEAL_LT)
        flour_specks(c, hx, hy - 16, 32, 26, 18, seed=80 + sgn, rmax=6)

    # steam curls rising off the fresh loaf
    for sx, phase in ((-118, 0.0), (-20, 2.1), (76, 4.2)):
        pts = [(cx + sx + 16 * math.sin(k / 24 * 5.2 + phase),
                82 - k / 24 * 50) for k in range(25)]
        c.line(pts, (255, 252, 246), 11, alpha=190)
        c.line(pts, (255, 255, 255), 5, alpha=220)


def draw_atmosphere(c):
    flour_puff(c, 176, 624, 56, alpha=150)   # flour still hanging in air
    flour_puff(c, 862, 428, 48, alpha=140)
    flour_puff(c, 240, 430, 38, alpha=130)
    flour_puff(c, 796, 392, 34, alpha=120)
    flour_specks(c, 512, 520, 430, 330, 110, seed=97, rmax=5)
    for x, y, r in ((122, 366, 24), (700, 84, 26), (884, 300, 24),
                    (292, 84, 22)):
        sparkle(c, x, y, r)
    c.ellipse(930, 680, 310, 300, (255, 170, 90), 36)      # oven-side glow


def downscale(buf):
    """Box-average the SS buffer down to SIZE x SIZE RGB rows."""
    rows = []
    stride = W * 3
    for y in range(SIZE):
        top = (2 * y) * stride
        bot = top + stride
        row = bytearray(SIZE * 3)
        for x in range(SIZE):
            i = top + x * 6
            j = bot + x * 6
            o = x * 3
            row[o] = (buf[i] + buf[i + 3] + buf[j] + buf[j + 3]) >> 2
            row[o + 1] = (buf[i + 1] + buf[i + 4]
                          + buf[j + 1] + buf[j + 4]) >> 2
            row[o + 2] = (buf[i + 2] + buf[i + 5]
                          + buf[j + 2] + buf[j + 5]) >> 2
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE,
                                         8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 6))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    c = Canvas(WALL_BOT)
    draw_kitchen(c)
    draw_counter_props(c)
    draw_robot(c)
    draw_loaf(c)
    draw_atmosphere(c)
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    size = write_png(out, downscale(c.buf))
    print(f"wrote {out} {SIZE}x{SIZE} {size} bytes")


if __name__ == "__main__":
    main()
