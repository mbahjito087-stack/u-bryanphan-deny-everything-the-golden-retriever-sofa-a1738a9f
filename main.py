"""Deny Everything: a golden retriever, an exploded sofa cushion, total innocence.

Deterministic procedural editorial cartoon drawn with PIL at 2x and
downscaled to 1024x1024. No network, fixed seed: identical bytes every run.
"""
import math
import os
import random

from PIL import Image, ImageDraw

S = 2                      # supersampling factor
W = H = 1024
rng = random.Random(20261218)

INK = (74, 44, 32)         # warm brown outline
WALL = (250, 231, 199)
WALL_DOT = (243, 214, 172)
FLOOR = (196, 132, 84)
FLOOR_LINE = (172, 110, 66)
RUG = (178, 74, 66)
RUG_EDGE = (146, 54, 50)
SOFA = (38, 128, 128)
SOFA_DARK = (27, 99, 103)
SOFA_LIGHT = (63, 154, 150)
CUSHION = (52, 144, 142)
TORN = (245, 236, 214)     # cushion innards / fabric flaps
FLUFF = (255, 253, 248)
FLUFF_SHADE = (232, 222, 204)
GOLD = (233, 168, 74)
GOLD_DARK = (196, 124, 46)
GOLD_LIGHT = (248, 205, 122)
CREAM = (253, 238, 205)
PINK = (238, 140, 140)


def sc(v):
    return v * S


def box(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


def pts(seq):
    return [(sc(x), sc(y)) for x, y in seq]


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (W * S, H * S), WALL)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def ellipse(self, b, fill, outline=None, width=0):
        self.d.ellipse(box(*b), fill=fill,
                       outline=outline, width=sc(width) if width else 1)

    def rrect(self, b, r, fill, outline=None, width=0):
        self.d.rounded_rectangle(box(*b), radius=sc(r), fill=fill,
                                 outline=outline, width=sc(width) if width else 1)

    def poly(self, seq, fill, outline=None, width=0):
        self.d.polygon(pts(seq), fill=fill)
        if outline and width:
            self.d.line(pts(seq + seq[:1]), fill=outline, width=sc(width), joint="curve")

    def line(self, seq, fill, width):
        self.d.line(pts(seq), fill=fill, width=sc(width), joint="curve")

    def arc(self, b, a0, a1, fill, width):
        self.d.arc(box(*b), a0, a1, fill=fill, width=sc(width))

    def pieslice(self, b, a0, a1, fill, outline=None, width=0):
        self.d.pieslice(box(*b), a0, a1, fill=fill,
                        outline=outline, width=sc(width) if width else 1)


def fluff(c, cx, cy, r, n=9, outline=True):
    """One cloud of cushion stuffing: overlapping circles, scalloped edge."""
    for i in range(n):
        ang = 2 * math.pi * i / n + rng.uniform(-0.25, 0.25)
        dist = r * rng.uniform(0.35, 0.62)
        rr = r * rng.uniform(0.42, 0.62)
        x, y = cx + dist * math.cos(ang), cy + dist * math.sin(ang) * 0.82
        c.ellipse((x - rr, y - rr * 0.86, x + rr, y + rr * 0.86),
                  FLUFF, INK if outline else None, 3 if outline else 0)
    c.ellipse((cx - r * 0.72, cy - r * 0.6, cx + r * 0.72, cy + r * 0.6), FLUFF)
    # soft shading crescents so the cloud reads as stuffing, not snowballs
    for _ in range(max(2, n // 3)):
        x = cx + rng.uniform(-0.55, 0.55) * r
        y = cy + rng.uniform(0.05, 0.45) * r
        rr = r * rng.uniform(0.16, 0.3)
        c.arc((x - rr, y - rr * 0.7, x + rr, y + rr * 0.7), 15, 165, FLUFF_SHADE, 4)


def burst_star(c, cx, cy, r, fill):
    """Jagged torn-fabric star behind the dog."""
    seq = []
    for i in range(28):
        ang = 2 * math.pi * i / 28
        rad = r if i % 2 == 0 else r * rng.uniform(0.55, 0.72)
        seq.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang) * 0.9))
    c.poly(seq, fill, INK, 5)


def draw_room(c):
    # wallpaper dots
    for gy in range(46, 640, 74):
        for gx in range(46 + (37 if (gy // 74) % 2 else 0), 1024, 74):
            c.ellipse((gx - 5, gy - 5, gx + 5, gy + 5), WALL_DOT)
    # framed picture, knocked crooked by the blast
    pic = Image.new("RGBA", (sc(190), sc(150)), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pic)
    pd.rounded_rectangle([0, 0, sc(190), sc(150)], radius=sc(8),
                         fill=(255, 248, 232), outline=INK, width=sc(7))
    pd.ellipse(box(28, 26, 78, 76), fill=(244, 183, 74), outline=INK, width=sc(4))
    pd.polygon(pts([(14, 132), (78, 70), (122, 132)]), fill=(96, 160, 110))
    pd.polygon(pts([(82, 132), (138, 82), (176, 132)]), fill=(70, 138, 96))
    pic = pic.rotate(9, resample=Image.BICUBIC, expand=True)
    c.img.paste(pic, (sc(96), sc(74)), pic)
    c.d = ImageDraw.Draw(c.img, "RGBA")
    # floor + rug
    c.d.rectangle(box(0, 648, 1024, 1024), fill=FLOOR)
    for y in (716, 796, 884, 972):
        c.line([(0, y), (1024, y)], FLOOR_LINE, 4)
    for x in range(-200, 1200, 260):
        c.line([(x, 648), (x - 90, 1024)], FLOOR_LINE, 3)
    c.ellipse((92, 806, 932, 1006), RUG, RUG_EDGE, 6)
    c.ellipse((150, 836, 874, 978), None, (205, 108, 96), 5)


def draw_sofa_back(c):
    # legs
    for x in (196, 792):
        c.rrect((x, 742, x + 34, 812), 8, (110, 68, 42), INK, 4)
    # backrest
    c.rrect((150, 300, 874, 612), 58, SOFA, INK, 7)
    # side cushions (intact), centre cushion is the crime scene
    c.rrect((196, 336, 404, 560), 40, CUSHION, INK, 5)
    c.rrect((620, 336, 828, 560), 40, CUSHION, INK, 5)
    for b in ((196, 336, 404, 560), (620, 336, 828, 560)):
        c.rrect((b[0] + 18, b[1] + 18, b[2] - 18, b[3] - 18), 30, None, SOFA_DARK, 4)
    # exploded centre: torn star + dark cavity + flaps
    burst_star(c, 512, 452, 168, TORN)
    c.ellipse((420, 372, 604, 540), (94, 70, 52), INK, 5)
    fluff(c, 452, 420, 58)
    fluff(c, 574, 428, 54)
    fluff(c, 512, 372, 62)
    # seat cushions
    c.rrect((196, 540, 404, 640), 34, CUSHION, INK, 5)
    c.rrect((620, 540, 828, 640), 34, CUSHION, INK, 5)
    # centre seat: ripped open, stuffing spilling out
    c.rrect((404, 540, 620, 640), 34, SOFA_DARK, INK, 5)
    burst_star(c, 512, 592, 104, TORN)
    fluff(c, 448, 586, 56)
    fluff(c, 578, 590, 56)
    # sofa base
    c.rrect((168, 624, 856, 760), 40, SOFA, INK, 7)
    c.line([(196, 676), (828, 676)], SOFA_DARK, 5)
    # armrests
    c.rrect((118, 452, 232, 716), 52, SOFA_LIGHT, INK, 7)
    c.rrect((792, 452, 906, 716), 52, SOFA_LIGHT, INK, 7)
    c.ellipse((128, 442, 222, 512), SOFA_LIGHT, INK, 6)
    c.ellipse((802, 442, 896, 512), SOFA_LIGHT, INK, 6)


def draw_dog(c):
    cx = 512
    # tail sweeping proudly across the rug to the right
    tail = [(cx + 120, 712), (cx + 232, 742), (cx + 318, 806),
            (cx + 300, 852), (cx + 196, 812), (cx + 116, 776)]
    c.poly(tail, GOLD, INK, 6)
    c.poly([(cx + 318, 806), (cx + 300, 852), (cx + 238, 824), (cx + 262, 786)], GOLD_LIGHT)
    for k in range(3):
        c.line([(cx + 170 + k * 34, 762 + k * 16), (cx + 226 + k * 30, 800 + k * 14)],
               GOLD_DARK, 4)
    # haunches + body, sitting square in the wreckage
    c.ellipse((cx - 168, 560, cx + 168, 806), GOLD, INK, 7)
    c.ellipse((cx - 176, 668, cx - 44, 812), GOLD_DARK, INK, 6)   # left haunch
    c.ellipse((cx + 44, 668, cx + 176, 812), GOLD_DARK, INK, 6)   # right haunch
    # soft cream chest with a scalloped lower edge
    c.ellipse((cx - 82, 520, cx + 82, 700), CREAM, INK, 5)
    for dx in (-58, -20, 20, 58):
        c.ellipse((cx + dx - 30, 648, cx + dx + 30, 706), CREAM)
    c.arc((cx - 88, 622, cx - 28, 712), 20, 160, INK, 5)
    c.arc((cx - 30, 632, cx + 30, 722), 20, 160, INK, 5)
    c.arc((cx + 28, 622, cx + 88, 712), 20, 160, INK, 5)
    for dy in (566, 606):
        c.arc((cx - 34, dy, cx + 34, dy + 52), 25, 155, (226, 196, 150), 4)
    # front legs planted, paws forward
    for dx in (-86, 30):
        c.rrect((cx + dx, 640, cx + dx + 56, 800), 26, GOLD, INK, 6)
        c.ellipse((cx + dx - 8, 776, cx + dx + 66, 826), GOLD_LIGHT, INK, 6)
        for t in (14, 32, 50):
            c.line([(cx + dx + t, 792), (cx + dx + t, 814)], INK, 4)
    # ears first (behind head), long and floppy
    c.poly([(cx - 118, 300), (cx - 196, 372), (cx - 188, 520),
            (cx - 128, 566), (cx - 92, 470), (cx - 96, 348)], GOLD_DARK, INK, 6)
    c.poly([(cx + 118, 300), (cx + 196, 372), (cx + 188, 520),
            (cx + 128, 566), (cx + 92, 470), (cx + 96, 348)], GOLD_DARK, INK, 6)
    for sgn in (-1, 1):
        for k in range(3):
            x = cx + sgn * (128 + k * 18)
            c.line([(x, 392 + k * 8), (x + sgn * 6, 500 - k * 14)], (168, 102, 38), 4)
    # head
    c.ellipse((cx - 142, 238, cx + 142, 516), GOLD, INK, 7)
    c.ellipse((cx - 96, 252, cx + 96, 392), GOLD_LIGHT)          # forehead sheen
    # muzzle
    c.ellipse((cx - 86, 396, cx + 86, 524), CREAM, INK, 6)
    # nose
    c.rrect((cx - 40, 404, cx + 40, 456), 22, (52, 38, 38), INK, 5)
    c.ellipse((cx - 26, 412, cx - 4, 430), (120, 104, 104))
    c.line([(cx, 456), (cx, 478)], INK, 5)
    # the smug, unbothered smile
    c.arc((cx - 58, 448, cx + 2, 506), 18, 96, INK, 6)
    c.arc((cx - 2, 448, cx + 58, 506), 84, 162, INK, 6)
    # tongue tip, just peeking out, utterly relaxed
    c.rrect((cx - 20, 486, cx + 24, 532), 18, PINK, INK, 5)
    c.line([(cx + 2, 494), (cx + 2, 522)], (206, 104, 104), 4)
    # half-lidded eyes glancing sideways: "I saw nothing."
    for dx in (-72, 72):
        c.ellipse((cx + dx - 30, 336, cx + dx + 30, 392), (255, 252, 246), INK, 5)
        c.ellipse((cx + dx + 8, 346, cx + dx + 32, 384), (52, 38, 38))   # pupil, side-eye
        c.ellipse((cx + dx + 19, 351, cx + dx + 28, 360), (255, 255, 255))
        # heavy calm eyelid across the top half
        c.pieslice((cx + dx - 32, 332, cx + dx + 32, 396), 180, 360, GOLD)
        c.line([(cx + dx - 32, 364), (cx + dx + 32, 364)], INK, 6)
    # raised innocent brows
    c.arc((cx - 108, 300, cx - 38, 348), 195, 330, INK, 7)
    c.arc((cx + 38, 300, cx + 108, 348), 210, 345, INK, 7)
    # cheek blush of pure innocence
    for dx in (-112, 112):
        c.ellipse((cx + dx - 26, 420, cx + dx + 26, 452), (244, 178, 132))


def draw_fluff_everywhere(c):
    # torn cushion flaps bursting out either side of the dog at seat level:
    # teal fabric outside, pale underside, jagged points
    c.poly([(412, 556), (330, 522), (356, 578), (300, 596), (362, 622),
            (412, 644)], SOFA_DARK, INK, 5)
    c.poly([(412, 576), (352, 552), (368, 590), (332, 604), (378, 622),
            (412, 632)], TORN, INK, 4)
    c.poly([(612, 556), (694, 522), (668, 578), (724, 596), (662, 622),
            (612, 644)], SOFA_DARK, INK, 5)
    c.poly([(612, 576), (672, 552), (656, 590), (692, 604), (646, 622),
            (612, 632)], TORN, INK, 4)
    # ripped seam zig-zagging across the left seat cushion
    c.line([(222, 566), (262, 592), (300, 564), (340, 594), (382, 568)], INK, 5)
    c.line([(642, 568), (682, 594), (722, 564), (762, 592), (802, 566)], INK, 5)
    # big drifts on the seat either side of the dog
    fluff(c, 300, 596, 74, 11)
    fluff(c, 724, 596, 74, 11)
    fluff(c, 238, 660, 58)
    fluff(c, 786, 660, 58)
    # on the armrests
    fluff(c, 172, 470, 46)
    fluff(c, 852, 470, 46)
    # spilling onto the rug and floor
    fluff(c, 330, 856, 78, 11)
    fluff(c, 700, 862, 84, 11)
    fluff(c, 512, 912, 66)
    fluff(c, 178, 790, 54)
    fluff(c, 852, 796, 56)
    fluff(c, 120, 916, 48)
    fluff(c, 908, 922, 50)
    # airborne tufts, still settling
    for (x, y, r) in [(238, 238, 40), (792, 222, 44), (150, 392, 34),
                      (880, 380, 36), (330, 140, 32), (700, 128, 34),
                      (512, 96, 38), (96, 560, 30), (932, 556, 30)]:
        fluff(c, x, y, r, 7)
    # tiny drifting bits
    for _ in range(46):
        x, y = rng.uniform(50, 974), rng.uniform(60, 940)
        r = rng.uniform(5, 13)
        c.ellipse((x - r, y - r * 0.8, x + r, y + r * 0.8), FLUFF, INK, 2)
    # the crowning evidence: a tuft worn like a hat, one on the nose
    fluff(c, 512, 232, 54, 9)
    fluff(c, 452, 268, 30, 7)
    fluff(c, 560, 430, 22, 7)


def main():
    c = Canvas()
    draw_room(c)
    draw_sofa_back(c)
    draw_dog(c)
    draw_fluff_everywhere(c)
    img = c.img.resize((W, H), Image.LANCZOS)
    saved = []
    try:
        os.makedirs("/output", exist_ok=True)
        img.save("/output/entry.png", optimize=True)
        saved.append("/output/entry.png")
    except OSError:
        pass
    os.makedirs("output", exist_ok=True)
    img.save(os.path.join("output", "entry.png"), optimize=True)
    saved.append("output/entry.png")
    print("wrote " + ", ".join(saved))


if __name__ == "__main__":
    main()
