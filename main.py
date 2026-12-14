#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted robot's first sourdough.

A tiny kitchen robot, white with flour from antenna to apron, hoists a
wooden board overhead. The loaf on it is gloriously lopsided -- tall on
one side, sagging over the edge on the other -- and the robot could not
be prouder. One glowing eye squints with pride; the other sparkles.

Everything is drawn with PIL shapes on a 3x canvas, then downscaled to
1024x1024 for clean, soft edges. No text anywhere in the picture.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

SS = 3
SIZE = 1024

# warm kitchen palette
WALL_TOP = (255, 226, 183)
WALL_BOT = (247, 183, 128)
TILE = (250, 205, 158)
COUNTER = (166, 98, 58)
COUNTER_DK = (128, 70, 40)
COUNTER_LT = (196, 128, 76)
WOOD = (188, 128, 72)
WOOD_DK = (146, 92, 48)

# robot enamel + accents
ENAMEL = (250, 246, 236)
ENAMEL_SH = (222, 214, 196)
TEAL = (43, 138, 142)
TEAL_DK = (28, 102, 110)
TEAL_LT = (110, 196, 196)
CORAL = (238, 96, 82)
CORAL_DK = (205, 66, 58)
FACE = (38, 52, 66)
EYE = (255, 205, 92)
EYE_HI = (255, 244, 200)
CHEEK = (250, 158, 138)
STEEL = (176, 190, 198)
STEEL_DK = (128, 146, 156)

# bread
CRUST = (214, 138, 62)
CRUST_DK = (172, 96, 40)
CRUST_LT = (240, 178, 96)
CRUMB = (252, 226, 176)
FLOUR = (255, 252, 246)
FLOUR_SH = (240, 232, 216)
INK = (74, 48, 36)
GLOW = (255, 176, 84)


def P(v):
    return v * SS


def bb(x0, y0, x1, y1):
    return [P(x0), P(y0), P(x1), P(y1)]


def ov(d, x0, y0, x1, y1, **kw):
    d.ellipse(bb(x0, y0, x1, y1), **kw)


def rr(d, x0, y0, x1, y1, r, **kw):
    d.rounded_rectangle(bb(x0, y0, x1, y1), radius=P(r), **kw)


def seg(d, points, fill, width):
    d.line([(P(x), P(y)) for x, y in points], fill=fill,
           width=max(1, int(P(width))), joint="curve")


def pg(d, points, **kw):
    d.polygon([(P(x), P(y)) for x, y in points], **kw)


def blob_pts(cx, cy, rx, ry, wobble=0.0, phase=0.0, n=56):
    """A closed, slightly wobbly ellipse outline (dough, flour, clouds)."""
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        k = 1.0 + wobble * math.sin(3 * t + phase) \
            + 0.5 * wobble * math.sin(5 * t + phase * 2)
        out.append((cx + rx * k * math.cos(t), cy + ry * k * math.sin(t)))
    return out


def bez(p0, p1, p2, n=28):
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        pts.append((x, y))
    return pts


def sparkle(d, cx, cy, r, color=(255, 214, 110)):
    pg(d, [(cx, cy - r), (cx + r * 0.24, cy - r * 0.24), (cx + r, cy),
           (cx + r * 0.24, cy + r * 0.24), (cx, cy + r),
           (cx - r * 0.24, cy + r * 0.24), (cx - r, cy),
           (cx - r * 0.24, cy - r * 0.24)], fill=color)


def flour_puff(d, cx, cy, r, alpha=235):
    """A soft cloud of flour: overlapping white lobes, flat-ish bottom."""
    for dx, dy, k in ((-0.62, 0.10, 0.55), (-0.28, -0.22, 0.72),
                      (0.12, -0.34, 0.82), (0.52, -0.12, 0.66),
                      (0.78, 0.14, 0.46), (0.0, 0.16, 0.8)):
        ov(d, cx + dx * r - k * r, cy + dy * r - k * r * 0.78,
           cx + dx * r + k * r, cy + dy * r + k * r * 0.78,
           fill=FLOUR + (alpha,))


def flour_specks(d, cx, cy, spread_x, spread_y, count, seed, rmax=7):
    rng = random.Random(seed)
    for _ in range(count):
        x = cx + rng.uniform(-spread_x, spread_x)
        y = cy + rng.uniform(-spread_y, spread_y)
        r = rng.uniform(2, rmax)
        ov(d, x - r, y - r * 0.7, x + r, y + r * 0.7,
           fill=FLOUR + (rng.randint(150, 255),))


# ---------------------------------------------------------------- kitchen
def draw_kitchen(img, d):
    # wall gradient
    for i in range(72):
        t = i / 71
        c = tuple(int(WALL_TOP[j] + (WALL_BOT[j] - WALL_TOP[j]) * t)
                  for j in range(3))
        d.rectangle(bb(0, i * 11, SIZE, i * 11 + 12), fill=c)
    # faint tile grid on the wall
    for x in range(64, SIZE, 128):
        seg(d, [(x, 0), (x, 792)], TILE, 4)
    for y in range(84, 792, 118):
        seg(d, [(0, y), (SIZE, y)], TILE, 4)

    # round window, upper left, morning light
    ov(d, 66, 62, 322, 318, fill=(146, 92, 54))
    ov(d, 84, 80, 304, 300, fill=(255, 238, 196))
    ov(d, 96, 92, 292, 288, fill=(190, 226, 228))
    ov(d, 196, 108, 268, 180, fill=(255, 214, 110))          # sun
    pg(d, blob_pts(152, 262, 56, 30, 0.08, 1.0), fill=(150, 196, 150))
    pg(d, blob_pts(240, 268, 50, 26, 0.08, 3.0), fill=(126, 180, 132))
    seg(d, [(194, 84), (194, 296)], (146, 92, 54), 12)
    seg(d, [(88, 190), (300, 190)], (146, 92, 54), 12)
    ov(d, 66, 62, 322, 318, outline=(120, 72, 40), width=int(P(10)))

    # shelf with jars, upper right
    rr(d, 688, 196, 972, 222, 8, fill=WOOD)
    rr(d, 688, 196, 972, 208, 8, fill=(214, 158, 96))
    for x, h, body, lid in ((724, 92, (244, 178, 92), CORAL),
                            (806, 118, (250, 240, 220), TEAL),
                            (892, 82, (196, 220, 196), CORAL_DK)):
        rr(d, x, 196 - h, x + 58, 198, 12, fill=body)
        rr(d, x - 3, 196 - h - 18, x + 61, 196 - h + 4, 8, fill=lid)
        rr(d, x + 8, 196 - h + 16, x + 20, 188, 6, fill=(255, 255, 255, 120))
    # little potted herb on the shelf end
    pg(d, [(936, 196), (944, 156), (978, 156), (986, 196)], fill=CORAL)
    for ang in (-50, -25, 0, 25, 50):
        a = math.radians(ang - 90)
        seg(d, [(961, 158), (961 + 34 * math.cos(a), 158 + 34 * math.sin(a))],
            (84, 158, 96), 9)

    # oven, right side, door glowing warm
    rr(d, 742, 470, 986, 800, 22, fill=(92, 104, 116))
    rr(d, 742, 470, 986, 512, 22, fill=(116, 130, 142))
    for i, x in enumerate((782, 842, 902)):
        ov(d, x, 480, x + 30, 510, fill=STEEL_DK)
        seg(d, [(x + 15, 486), (x + 15, 498)], (70, 82, 94), 5)
    rr(d, 770, 540, 958, 736, 18, fill=(52, 44, 48))
    rr(d, 788, 558, 940, 718, 14, fill=(255, 146, 60))
    rr(d, 788, 558, 940, 640, 14, fill=(255, 186, 92))
    for gy in (606, 652):                                    # oven racks
        seg(d, [(796, gy), (932, gy)], (214, 108, 44), 7)
    ov(d, 806, 668, 922, 706, fill=(255, 222, 150, 170))     # heat glow
    seg(d, [(770, 526), (958, 526)], STEEL, 12)              # handle
    rr(d, 742, 764, 986, 800, 10, fill=(74, 84, 96))

    # hanging utensils, left wall (kept simple, out of the way)
    seg(d, [(88, 392), (300, 392)], WOOD_DK, 10)
    # whisk
    seg(d, [(140, 392), (140, 440)], STEEL_DK, 10)
    for dx in (-26, -9, 9, 26):
        seg(d, bez((140, 440), (140 + dx * 1.7, 492), (140, 528)), STEEL, 6)
    # ladle
    seg(d, [(222, 392), (222, 486)], STEEL_DK, 10)
    ov(d, 192, 482, 252, 534, fill=STEEL)
    ov(d, 202, 490, 242, 522, fill=(140, 156, 166))

    # counter: warm wood slab the robot stands behind
    d.rectangle(bb(0, 792, SIZE, SIZE), fill=COUNTER)
    d.rectangle(bb(0, 792, SIZE, 828), fill=COUNTER_LT)
    seg(d, [(0, 828), (SIZE, 828)], COUNTER_DK, 5)
    for y in (884, 944):
        seg(d, [(0, y), (SIZE, y)], COUNTER_DK, 4)
    for x in range(90, SIZE, 230):
        seg(d, [(x, 828), (x - 26, SIZE)], (146, 84, 48), 4)
    # soft pool of light on the counter under the robot
    ov(d, 252, 806, 800, 908, fill=(255, 214, 150, 90))


def draw_counter_props(d):
    # tipped flour sack, lower left, spilling its guts
    pg(d, [(96, 952), (104, 836), (150, 796), (236, 796), (268, 850),
           (262, 952)], fill=(232, 214, 182))
    pg(d, [(96, 952), (104, 836), (140, 806), (146, 952)], fill=(214, 194, 158))
    # rolled-open mouth with flour mounded inside
    ov(d, 140, 772, 262, 830, fill=(196, 172, 134))
    ov(d, 152, 764, 252, 822, fill=FLOUR)
    pg(d, blob_pts(202, 782, 44, 22, 0.12, 0.5), fill=FLOUR)
    # wheat sprig printed on the sack (no words, just a stalk)
    seg(d, [(182, 930), (182, 862)], (196, 150, 74), 7)
    for i, dy in enumerate(range(0, 56, 14)):
        for sgn in (-1, 1):
            pg(d, blob_pts(182 + sgn * 17, 916 - dy, 17, 9, 0.05, i),
               fill=(222, 176, 92))
    # the spill: a generous white drift crawling toward the robot
    pg(d, blob_pts(322, 950, 108, 32, 0.12, 2.0), fill=FLOUR)
    pg(d, blob_pts(264, 930, 72, 28, 0.12, 4.0), fill=FLOUR)
    pg(d, blob_pts(392, 938, 52, 20, 0.12, 5.1), fill=FLOUR)
    # two little robot footprints tracked through the spill
    for fx, fy in ((300, 946), (366, 928)):
        ov(d, fx - 22, fy - 9, fx + 22, fy + 9, fill=(232, 222, 204))
        for toe in (-13, 0, 13):
            ov(d, fx + toe - 5, fy - 17, fx + toe + 5, fy - 7,
               fill=(232, 222, 204))
    flour_specks(d, 380, 930, 190, 34, 46, seed=7)

    # rolling pin, lower right, dusted
    seg(d, [(806, 928), (972, 892)], WOOD, 44)
    seg(d, [(806, 928), (972, 892)], (214, 158, 96), 30)
    seg(d, [(772, 936), (812, 927)], WOOD_DK, 20)
    seg(d, [(966, 894), (1004, 886)], WOOD_DK, 20)
    flour_specks(d, 890, 906, 80, 16, 22, seed=11, rmax=6)

    # mixing bowl with dough scraps, mid right on the counter
    pg(d, [(612, 838), (724, 838), (700, 896), (636, 896)], fill=TEAL)
    ov(d, 606, 820, 730, 856, fill=TEAL_LT)
    ov(d, 618, 824, 718, 850, fill=(250, 236, 210))
    pg(d, blob_pts(668, 830, 34, 15, 0.14, 1.2), fill=(246, 226, 192))
    flour_specks(d, 668, 826, 44, 10, 14, seed=5, rmax=5)


# ------------------------------------------------------------------- robot
def draw_robot(d):
    cx = 512
    # ground shadow on the counter
    ov(d, cx - 196, 872, cx + 196, 928, fill=(110, 62, 36, 130))

    # stubby legs + feet peeking below the apron, planted wide with pride
    for sgn in (-1, 1):
        rr(d, cx + sgn * 92 - 34, 812, cx + sgn * 92 + 34, 884, 26,
           fill=TEAL_DK)
        ov(d, cx + sgn * 104 - 60, 848, cx + sgn * 104 + 60, 912, fill=CORAL)
        ov(d, cx + sgn * 104 - 60, 848, cx + sgn * 104 + 60, 886,
           fill=(248, 122, 104))
        seg(d, [(cx + sgn * 104 - 56, 898), (cx + sgn * 104 + 56, 898)],
            CORAL_DK, 7)
        flour_specks(d, cx + sgn * 104, 880, 44, 10, 10, seed=20 + sgn)

    # round little body
    pg(d, blob_pts(cx, 706, 168, 158, 0.012, 0.7, 64), fill=ENAMEL)
    pg(d, blob_pts(cx - 34, 668, 128, 118, 0.012, 0.7, 64),
       fill=(255, 252, 244))
    # teal belly panel edge peeking at the sides
    d.arc(bb(cx - 168, 548, cx + 168, 864), start=18, end=162,
          fill=TEAL, width=int(P(16)))

    # apron: dusty-blue bib + skirt so the white flour on it actually
    # reads, tied at the neck, thoroughly floured
    pg(d, [(cx - 88, 596), (cx + 88, 596), (cx + 132, 840),
           (cx - 132, 840)], fill=(168, 198, 212))
    pg(d, [(cx - 88, 596), (cx + 88, 596), (cx + 132, 840),
           (cx - 132, 840)], outline=(128, 164, 182), width=int(P(5)))
    # gingham hem + waistband in coral
    pg(d, [(cx - 126, 806), (cx + 126, 806), (cx + 132, 840),
           (cx - 132, 840)], fill=CORAL)
    for gx in range(-110, 121, 36):
        seg(d, [(cx + gx, 808), (cx + gx + 4, 838)], (255, 255, 255, 130), 9)
    seg(d, [(cx - 88, 596), (cx - 40, 552)], CORAL, 13)     # neck straps
    seg(d, [(cx + 88, 596), (cx + 40, 552)], CORAL, 13)
    seg(d, [(cx - 114, 700), (cx + 114, 700)], CORAL, 12)
    # apron pocket with a wooden spoon poking out
    rr(d, cx - 58, 736, cx + 58, 812, 14, fill=(190, 216, 228),
       outline=(128, 164, 182), width=int(P(5)))
    seg(d, [(cx + 34, 760), (cx + 74, 700)], WOOD, 15)
    ov(d, cx + 56, 664, cx + 96, 712, fill=WOOD)
    ov(d, cx + 65, 673, cx + 87, 703, fill=WOOD_DK)
    # flour handprints + smears all over the apron
    for hx, hy, s in ((cx - 74, 660, 1.0), (cx + 66, 646, 0.8),
                      (cx - 30, 796, 0.7)):
        ov(d, hx - 17 * s, hy - 14 * s, hx + 17 * s, hy + 16 * s,
           fill=FLOUR + (215,))
        for f in (-1.5, -0.5, 0.5, 1.5):
            ov(d, hx + f * 11 * s - 5 * s, hy - 30 * s,
               hx + f * 11 * s + 5 * s, hy - 12 * s, fill=FLOUR + (215,))
    flour_specks(d, cx, 716, 108, 116, 70, seed=31, rmax=8)
    # red neckerchief knot at the throat
    pg(d, [(cx - 52, 560), (cx + 52, 560), (cx, 626)], fill=CORAL)
    ov(d, cx - 20, 544, cx + 20, 584, fill=CORAL_DK)

    # arms: segmented, stretched UP to hoist the board (drawn before head
    # so the shoulders tuck behind it; hands are added with the board)
    for sgn in (-1, 1):
        shoulder = (cx + sgn * 140, 652)
        elbow = (cx + sgn * 246, 482)
        wrist = (cx + sgn * 212, 268)
        seg(d, bez(shoulder, (cx + sgn * 258, 592), elbow), STEEL_DK, 44)
        seg(d, bez(elbow, (cx + sgn * 258, 402), wrist), STEEL_DK, 40)
        seg(d, bez(shoulder, (cx + sgn * 250, 588), elbow), STEEL, 30)
        seg(d, bez(elbow, (cx + sgn * 250, 404), wrist), STEEL, 26)
        ov(d, elbow[0] - 27, elbow[1] - 27, elbow[0] + 27, elbow[1] + 27,
           fill=TEAL)
        ov(d, elbow[0] - 12, elbow[1] - 12, elbow[0] + 12, elbow[1] + 12,
           fill=TEAL_LT)
        ov(d, shoulder[0] - 32, shoulder[1] - 32, shoulder[0] + 32,
           shoulder[1] + 32, fill=TEAL)
        flour_specks(d, elbow[0], elbow[1] - 60, 30, 90, 18,
                     seed=40 + sgn, rmax=6)

    # ---- head: big, round, hopeful
    # ear dials
    for sgn in (-1, 1):
        ov(d, cx + sgn * 196 - 34, 440, cx + sgn * 196 + 34, 508, fill=TEAL)
        ov(d, cx + sgn * 196 - 18, 456, cx + sgn * 196 + 18, 492,
           fill=TEAL_LT)
        seg(d, [(cx + sgn * 196, 474), (cx + sgn * 196, 462)], TEAL_DK, 7)
    pg(d, blob_pts(cx, 452, 204, 172, 0.010, 2.1, 72), fill=ENAMEL)
    pg(d, blob_pts(cx - 42, 416, 156, 130, 0.010, 2.1, 72),
       fill=(255, 253, 246))
    # face screen
    rr(d, cx - 158, 372, cx + 158, 556, 76, fill=FACE)
    rr(d, cx - 158, 372, cx + 158, 452, 76, fill=(52, 70, 86))
    ov(d, cx - 138, 386, cx - 40, 430, fill=(255, 255, 255, 46))

    # eyes: left one round and sparkling, right one squinting with pride
    ov(d, cx - 104, 420, cx - 34, 492, fill=EYE)
    ov(d, cx - 92, 432, cx - 46, 480, fill=(255, 222, 140))
    ov(d, cx - 88, 430, cx - 64, 454, fill=EYE_HI)
    # squint: a happy glowing arc, squeezed shut
    d.arc(bb(cx + 30, 424, cx + 112, 500), start=195, end=345,
          fill=EYE, width=int(P(17)))
    d.arc(bb(cx + 30, 424, cx + 112, 500), start=215, end=325,
          fill=EYE_HI, width=int(P(6)))
    # raised proud brows (little light bars above the screen edge)
    seg(d, [(cx - 102, 398), (cx - 44, 386)], EYE, 11)
    seg(d, [(cx + 44, 386), (cx + 102, 398)], EYE, 11)

    # mouth: a big open delighted grin, tongue showing
    d.pieslice(bb(cx - 58, 472, cx + 58, 566), start=10, end=170,
               fill=(122, 52, 48))
    d.pieslice(bb(cx - 58, 472, cx + 58, 530), start=10, end=170,
               fill=(255, 244, 220))
    pg(d, blob_pts(cx, 534, 34, 17, 0.05, 0.4), fill=(248, 128, 128))

    # rosy cheeks glowing through the flour
    ov(d, cx - 154, 490, cx - 90, 532, fill=CHEEK + (215,))
    ov(d, cx + 90, 490, cx + 154, 532, fill=CHEEK + (215,))

    # flour: one splat smacked across the right cheek (kept clear of
    # the grin) and a dusting over the whole face screen
    pg(d, blob_pts(cx + 132, 478, 38, 34, 0.24, 1.4), fill=FLOUR + (240,))
    pg(d, blob_pts(cx - 122, 536, 36, 20, 0.22, 3.9), fill=FLOUR + (225,))
    flour_specks(d, cx, 466, 146, 84, 46, seed=53, rmax=5)

    # chef hat knocked askew by the effort, sliding off the left side
    # of the head -- it lost the fight with the flour too
    hat_cx, hat_cy = cx - 136, 316
    for dx, dy, r in ((-52, 2, 44), (-12, -30, 54), (34, -26, 50),
                      (66, 4, 40), (4, 14, 56)):
        ov(d, hat_cx + dx - r, hat_cy + dy - r * 0.82,
           hat_cx + dx + r, hat_cy + dy + r * 0.82, fill=(252, 250, 244),
           outline=(216, 206, 190), width=int(P(4)))
    pg(d, [(hat_cx - 96, hat_cy + 26), (hat_cx + 96, hat_cy + 2),
           (hat_cx + 88, hat_cy + 52), (hat_cx - 88, hat_cy + 76)],
       fill=(240, 234, 220))
    seg(d, [(hat_cx - 93, hat_cy + 40), (hat_cx + 93, hat_cy + 16)], TEAL, 10)
    seg(d, [(hat_cx - 92, hat_cy + 58), (hat_cx + 92, hat_cy + 34)],
        (216, 206, 190), 6)
    flour_specks(d, hat_cx, hat_cy - 12, 84, 40, 26, seed=61, rmax=6)
    # a mound of flour settled on the bare crown beside the hat, and
    # the head's panel seam, so the white-on-white still reads
    pg(d, blob_pts(cx + 92, 300, 62, 24, 0.16, 1.9), fill=FLOUR)
    flour_specks(d, cx + 92, 306, 66, 16, 20, seed=67, rmax=5)


# ------------------------------------------------------------- loaf + board
def draw_loaf(d):
    cx = 512
    # the board, tilted: left end high, right end dipping under the loaf
    tilt = math.radians(8)

    def rot(x, y):
        dx, dy = x - cx, y - 234
        return (cx + dx * math.cos(tilt) - dy * math.sin(tilt),
                234 + dx * math.sin(tilt) + dy * math.cos(tilt))

    # soft shadow the hoisted board casts on the robot's crown
    ov(d, cx - 230, 262, cx + 240, 330, fill=(150, 96, 60, 52))
    board = [rot(cx - 292, 216), rot(cx + 292, 216),
             rot(cx + 292, 254), rot(cx - 292, 254)]
    pg(d, [(x, y + 15) for x, y in board], fill=WOOD_DK)
    pg(d, board, fill=WOOD)
    pg(d, [rot(cx - 292, 216), rot(cx + 292, 216), rot(cx + 292, 232),
           rot(cx - 292, 232)], fill=(222, 170, 104))
    for gy in (231, 244):
        seg(d, [rot(cx - 266, gy), rot(cx + 266, gy)], (164, 108, 58), 4)
    # handle hole at the high end
    hx, hy = rot(cx - 254, 235)
    ov(d, hx - 13, hy - 9, hx + 13, hy + 9, fill=WOOD_DK)

    # THE LOAF: lopsided hero, hoisted clear above the head. Tall proud
    # dome on the left, then the whole right side slumps and droops
    # over the board's dipping edge like it might slide off.
    loaf = [(cx - 200, 228), (cx - 218, 178), (cx - 192, 130),
            (cx - 118, 102), (cx - 28, 90), (cx + 60, 102),
            (cx + 130, 128), (cx + 180, 166), (cx + 202, 206),
            (cx + 194, 234)]
    # smooth the outline with a closed catmull-rom-ish pass
    smooth = []
    m = len(loaf)
    for i in range(m):
        p0, p1 = loaf[i - 1], loaf[i]
        p2, p3 = loaf[(i + 1) % m], loaf[(i + 2) % m]
        for k in range(8):
            t = k / 8
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t * t
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t ** 3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t * t
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t ** 3)
            smooth.append((x, y))
    pg(d, [(x, y + 10) for x, y in smooth], fill=CRUST_DK)
    pg(d, smooth, fill=CRUST)
    # golden top light, following the dome
    pg(d, blob_pts(cx - 58, 122, 138, 50, 0.06, 1.1), fill=CRUST_LT)
    pg(d, blob_pts(cx - 94, 108, 84, 33, 0.06, 2.6), fill=(248, 198, 118))
    # toasted speckles on the crust
    rng = random.Random(83)
    for _ in range(46):
        x = cx + rng.uniform(-180, 170)
        y = 168 + rng.uniform(-52, 52) - abs(x - cx) * 0.08
        r = rng.uniform(2, 5)
        ov(d, x - r, y - r, x + r, y + r, fill=(186, 112, 48, 170))
    # the slump: a soft fold sagging over the right edge of the board,
    # hanging down past it in one long droop beside the robot's head
    pg(d, blob_pts(cx + 204, 228, 54, 64, 0.10, 0.4), fill=CRUST)
    pg(d, blob_pts(cx + 218, 268, 36, 54, 0.10, 2.0), fill=(226, 156, 76))
    seg(d, bez((cx + 154, 182), (cx + 214, 214), (cx + 224, 292)),
        CRUST_DK, 9)
    seg(d, bez((cx + 120, 172), (cx + 174, 208), (cx + 182, 264)),
        (190, 116, 52), 7)
    # scoring slashes: pale crumb bursting through the crust
    for sx, sy, ln, ang in ((-118, 124, 92, -24), (-30, 102, 104, -18),
                            (58, 118, 88, -8)):
        a = math.radians(ang)
        pts = []
        for k in range(17):
            t = k / 16 - 0.5
            w = math.sin((t + 0.5) * math.pi) * 15
            px = cx + sx + math.cos(a) * ln * t - math.sin(a) * w
            py = sy + math.sin(a) * ln * t - math.cos(a) * w
            pts.append((px, py))
        for k in range(16, -1, -1):
            t = k / 16 - 0.5
            w = math.sin((t + 0.5) * math.pi) * 13
            px = cx + sx + math.cos(a) * ln * t + math.sin(a) * w
            py = sy + math.sin(a) * ln * t + math.cos(a) * w
            pts.append((px, py))
        pg(d, pts, fill=CRUMB)
    # flour dusting still sitting on the crust
    flour_specks(d, cx - 40, 126, 150, 46, 42, seed=71, rmax=6)
    pg(d, blob_pts(cx - 154, 164, 36, 18, 0.2, 1.7), fill=FLOUR + (215,))
    pg(d, blob_pts(cx + 98, 160, 30, 15, 0.2, 4.1), fill=FLOUR + (200,))

    # teal mitten hands gripping the board from underneath, fingers
    # curled over the front edge (teal so they read against the flour)
    for sgn in (-1, 1):
        hx, hy = cx + sgn * 212, 270
        ov(d, hx - 38, hy - 30, hx + 38, hy + 42, fill=TEAL)
        ov(d, hx - 38, hy - 30, hx + 38, hy + 4, fill=TEAL_LT)
        for f in (-22, 0, 22):
            ov(d, hx + f - 13, hy - 54, hx + f + 13, hy - 12, fill=TEAL)
            ov(d, hx + f - 13, hy - 54, hx + f + 13, hy - 36, fill=TEAL_LT)
        flour_specks(d, hx, hy - 16, 32, 26, 18, seed=80 + sgn, rmax=6)

    # steam curls rising off the fresh loaf
    for sx, phase in ((-118, 0.0), (-20, 2.1), (76, 4.2)):
        pts = []
        for k in range(25):
            t = k / 24
            pts.append((cx + sx + 16 * math.sin(t * 5.2 + phase),
                        82 - t * 50))
        seg(d, pts, (255, 252, 246, 190), 11)
        seg(d, pts, (255, 255, 255, 220), 5)


def draw_atmosphere(d):
    # flour cloud still hanging in the air around the robot
    flour_puff(d, 176, 624, 56, alpha=150)
    flour_puff(d, 862, 428, 48, alpha=140)
    flour_puff(d, 240, 430, 38, alpha=130)
    flour_puff(d, 796, 392, 34, alpha=120)
    flour_specks(d, 512, 520, 430, 330, 110, seed=97, rmax=5)
    # pride sparkles around loaf and face
    for x, y, r in ((122, 366, 24), (700, 84, 26), (884, 300, 24),
                    (150, 348, 20), (292, 84, 22)):
        sparkle(d, x, y, r)
    # warm vignette glow from the oven side
    ov(d, 620, 380, 1240, 980, fill=(255, 170, 90, 36))


def main():
    img = Image.new("RGB", (SIZE * SS, SIZE * SS), WALL_BOT)
    d = ImageDraw.Draw(img, "RGBA")
    draw_kitchen(img, d)
    draw_counter_props(d)
    draw_robot(d)
    draw_loaf(d)
    draw_atmosphere(d)
    # gentle softening pass keeps the 3D-film softness, then downscale
    img = img.filter(ImageFilter.GaussianBlur(radius=1.1))
    img = img.resize((SIZE, SIZE), Image.LANCZOS)
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    img.save(out, "PNG", optimize=True)
    print(f"wrote {out} {img.size[0]}x{img.size[1]}")


if __name__ == "__main__":
    main()
