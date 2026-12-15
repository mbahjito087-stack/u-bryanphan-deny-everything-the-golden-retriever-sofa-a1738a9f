#!/usr/bin/env python3
"""Nothing Happened Here -- a retriever, a sofa, and total innocence.

The whole picture is painted by a tiny rasterizer written in this file:
scanline spans into an RGB bytearray, then a hand-rolled PNG encoder
(zlib for the image data, struct for the chunk headers).  Standard
library only, fixed seed, so every run emits exactly the same bytes.
"""

import math
import os
import random
import struct
import zlib

SIZE = 1024
dice = random.Random(48151623)

# Palette: warm room, teal sofa, honey-coloured dog, white stuffing.
BROWN = (71, 43, 31)
CREAM_WALL = (249, 230, 196)
WALL_SPECK = (241, 211, 168)
BOARDS = (193, 130, 82)
BOARD_GAP = (168, 107, 63)
CARPET = (176, 72, 64)
CARPET_RIM = (143, 52, 48)
CARPET_RING = (203, 106, 94)
TEAL = (36, 126, 127)
TEAL_DEEP = (25, 97, 101)
TEAL_PALE = (61, 152, 148)
TEAL_SEAT = (50, 142, 140)
LINING = (244, 234, 211)
CAVITY = (92, 68, 50)
STUFFING = (255, 253, 247)
STUFFING_SHADE = (230, 219, 200)
HONEY = (232, 166, 72)
HONEY_DEEP = (194, 122, 44)
HONEY_PALE = (247, 203, 120)
EAR_SHADE = (166, 100, 36)
MUZZLE = (252, 236, 203)
CHEST_LINE = (224, 194, 148)
TONGUE = (237, 138, 138)
TONGUE_LINE = (204, 102, 102)
NOSE = (50, 37, 37)
NOSE_GLINT = (118, 102, 102)
BLUSH = (243, 176, 130)
EYE_WHITE = (255, 252, 245)
PAPER = (255, 247, 230)
SUN = (243, 181, 72)
HILL_A = (94, 158, 108)
HILL_B = (68, 136, 94)
LEG_WOOD = (108, 66, 40)


class Sheet:
    """A 1024x1024 RGB framebuffer with scanline painting primitives."""

    def __init__(self, backdrop):
        self.pixels = bytearray(bytes(backdrop) * (SIZE * SIZE))

    def span(self, y, x_left, x_right, colour):
        """Paint one horizontal run, clipped to the canvas."""
        if y < 0 or y >= SIZE:
            return
        lo = max(0, int(math.ceil(x_left)))
        hi = min(SIZE - 1, int(math.floor(x_right)))
        if hi < lo:
            return
        start = (y * SIZE + lo) * 3
        count = hi - lo + 1
        self.pixels[start:start + count * 3] = bytes(colour) * count

    def rect(self, x0, y0, x1, y1, colour):
        for y in range(int(y0), int(y1) + 1):
            self.span(y, x0, x1, colour)

    @staticmethod
    def _oval_span(cx, cy, rx, ry, y):
        t = (y + 0.5 - cy) / ry
        if t <= -1.0 or t >= 1.0:
            return None
        reach = rx * math.sqrt(1.0 - t * t)
        return cx - reach, cx + reach

    def oval(self, cx, cy, rx, ry, fill, edge=None, edge_w=0):
        if edge is not None and edge_w:
            self._paint_oval(cx, cy, rx, ry, edge)
            rx, ry = rx - edge_w, ry - edge_w
        if fill is not None:
            self._paint_oval(cx, cy, rx, ry, fill)
        elif edge is not None and edge_w:
            # Ring only: knock the middle back out is impossible without
            # knowing what is underneath, so stroke the rim instead.
            self.arc(cx, cy, rx + edge_w / 2, ry + edge_w / 2,
                     0, 360, edge, edge_w)

    def _paint_oval(self, cx, cy, rx, ry, colour):
        for y in range(int(math.floor(cy - ry)), int(math.ceil(cy + ry)) + 1):
            ends = self._oval_span(cx, cy, rx, ry, y)
            if ends:
                self.span(y, ends[0], ends[1], colour)

    def oval_top_half(self, cx, cy, rx, ry, colour):
        """Upper half of an ellipse (used for the dog's heavy eyelids)."""
        for y in range(int(math.floor(cy - ry)), int(math.ceil(cy)) + 1):
            ends = self._oval_span(cx, cy, rx, ry, y)
            if ends:
                self.span(y, ends[0], ends[1], colour)

    @staticmethod
    def _rounded_span(x0, y0, x1, y1, radius, y):
        """Horizontal extent of a rounded rectangle on row y."""
        if y < y0 or y > y1:
            return None
        inset = 0.0
        if y < y0 + radius:
            dy = radius - (y + 0.5 - y0)
            inset = radius - math.sqrt(max(0.0, radius * radius - dy * dy))
        elif y > y1 - radius:
            dy = radius - (y1 - (y + 0.5))
            inset = radius - math.sqrt(max(0.0, radius * radius - dy * dy))
        return x0 + inset, x1 - inset

    def rounded(self, x0, y0, x1, y1, radius, fill, edge=None, edge_w=0):
        if edge is not None and edge_w:
            self._paint_rounded(x0, y0, x1, y1, radius, edge)
            if fill is None:
                # Hollow: repaint the interior is not an option, so the
                # caller pairs this with a fill; guard anyway.
                return
            shrink = edge_w
            x0, y0, x1, y1 = x0 + shrink, y0 + shrink, x1 - shrink, y1 - shrink
            radius = max(2.0, radius - shrink)
        if fill is not None:
            self._paint_rounded(x0, y0, x1, y1, radius, fill)

    def _paint_rounded(self, x0, y0, x1, y1, radius, colour):
        for y in range(int(math.floor(y0)), int(math.ceil(y1)) + 1):
            ends = self._rounded_span(x0, y0, x1, y1, radius, y)
            if ends:
                self.span(y, ends[0], ends[1], colour)

    def rounded_ring(self, x0, y0, x1, y1, radius, colour, width):
        """Outline of a rounded rectangle, leaving the inside untouched."""
        for y in range(int(math.floor(y0)), int(math.ceil(y1)) + 1):
            outer = self._rounded_span(x0, y0, x1, y1, radius, y)
            if not outer:
                continue
            inner = self._rounded_span(
                x0 + width, y0 + width, x1 - width, y1 - width,
                max(2.0, radius - width), y)
            if inner is None:
                self.span(y, outer[0], outer[1], colour)
            else:
                self.span(y, outer[0], inner[0] - 1, colour)
                self.span(y, inner[1] + 1, outer[1], colour)

    def polygon(self, points, fill, edge=None, edge_w=0):
        """Even-odd scanline polygon fill, optional stroked border."""
        if fill is not None:
            top = int(math.floor(min(p[1] for p in points)))
            bottom = int(math.ceil(max(p[1] for p in points)))
            count = len(points)
            for y in range(top, bottom + 1):
                probe = y + 0.5
                crossings = []
                for i in range(count):
                    ax, ay = points[i]
                    bx, by = points[(i + 1) % count]
                    if (ay <= probe < by) or (by <= probe < ay):
                        frac = (probe - ay) / (by - ay)
                        crossings.append(ax + frac * (bx - ax))
                crossings.sort()
                for i in range(0, len(crossings) - 1, 2):
                    self.span(y, crossings[i], crossings[i + 1], fill)
        if edge is not None and edge_w:
            self.stroke(points + points[:1], edge, edge_w)

    def stroke(self, points, colour, width):
        """Thick polyline: stamp filled discs along every segment."""
        radius = width / 2.0
        step = max(1.0, radius * 0.7)
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            length = math.hypot(bx - ax, by - ay)
            stamps = max(1, int(length / step))
            for i in range(stamps + 1):
                t = i / stamps
                self._paint_oval(ax + (bx - ax) * t, ay + (by - ay) * t,
                                 radius, radius, colour)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, colour, width):
        radius = width / 2.0
        sweep = abs(end_deg - start_deg)
        stamps = max(8, int(sweep * max(rx, ry) / 90.0))
        for i in range(stamps + 1):
            angle = math.radians(start_deg + (end_deg - start_deg) * i / stamps)
            self._paint_oval(cx + rx * math.cos(angle),
                             cy + ry * math.sin(angle),
                             radius, radius, colour)


def puff(sheet, cx, cy, radius, lobes=9, outlined=True):
    """A cloud of cushion stuffing built from overlapping discs."""
    for i in range(lobes):
        angle = 2 * math.pi * i / lobes + dice.uniform(-0.28, 0.28)
        offset = radius * dice.uniform(0.34, 0.6)
        lobe_r = radius * dice.uniform(0.42, 0.6)
        x = cx + offset * math.cos(angle)
        y = cy + offset * math.sin(angle) * 0.8
        sheet.oval(x, y, lobe_r, lobe_r * 0.85, STUFFING,
                   BROWN if outlined else None, 3 if outlined else 0)
    sheet.oval(cx, cy, radius * 0.72, radius * 0.58, STUFFING)
    for _ in range(max(2, lobes // 3)):
        x = cx + dice.uniform(-0.52, 0.52) * radius
        y = cy + dice.uniform(0.04, 0.42) * radius
        r = radius * dice.uniform(0.16, 0.3)
        sheet.arc(x, y, r, r * 0.7, 18, 162, STUFFING_SHADE, 4)


def torn_star(sheet, cx, cy, radius, colour):
    """Jagged burst of ripped lining behind the sitter."""
    points = []
    spikes = 28
    for i in range(spikes):
        angle = 2 * math.pi * i / spikes
        reach = radius if i % 2 == 0 else radius * dice.uniform(0.54, 0.71)
        points.append((cx + reach * math.cos(angle),
                       cy + reach * math.sin(angle) * 0.9))
    sheet.polygon(points, colour, BROWN, 5)


def tilted(points, cx, cy, degrees):
    """Rotate a point list around a centre (for the crooked picture)."""
    a = math.radians(degrees)
    cos_a, sin_a = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * cos_a - (y - cy) * sin_a,
             cy + (x - cx) * sin_a + (y - cy) * cos_a) for x, y in points]


def paint_room(sheet):
    # Dotted wallpaper above the skirting line.
    row = 0
    y = 48
    while y < 640:
        x = 48 + (37 if row % 2 else 0)
        while x < SIZE:
            sheet.oval(x, y, 5, 5, WALL_SPECK)
            x += 74
        y += 74
        row += 1

    # Framed landscape, knocked nine degrees askew by the incident.
    cx, cy = 192, 152
    frame = tilted([(98, 80), (286, 80), (286, 224), (98, 224)], cx, cy, 9)
    sheet.polygon(frame, PAPER, BROWN, 7)
    sun_at = tilted([(150, 128)], cx, cy, 9)[0]
    sheet.oval(sun_at[0], sun_at[1], 24, 24, SUN, BROWN, 4)
    hill_a = tilted([(110, 210), (172, 150), (216, 210)], cx, cy, 9)
    hill_b = tilted([(178, 210), (232, 160), (272, 210)], cx, cy, 9)
    sheet.polygon(hill_a, HILL_A)
    sheet.polygon(hill_b, HILL_B)

    # Floorboards with perspective-ish seams, then the oval rug.
    sheet.rect(0, 648, SIZE - 1, SIZE - 1, BOARDS)
    for plank_y in (716, 796, 884, 972):
        sheet.stroke([(0, plank_y), (SIZE, plank_y)], BOARD_GAP, 4)
    seam_x = -180
    while seam_x < 1200:
        sheet.stroke([(seam_x, 648), (seam_x - 90, SIZE)], BOARD_GAP, 3)
        seam_x += 260
    sheet.oval(512, 906, 420, 100, CARPET, CARPET_RIM, 6)
    sheet.arc(512, 906, 362, 71, 0, 360, CARPET_RING, 5)


def paint_sofa(sheet):
    for leg_x in (198, 792):
        sheet.rounded(leg_x, 740, leg_x + 34, 812, 8, LEG_WOOD, BROWN, 4)

    # Backrest and the two cushions that survived.
    sheet.rounded(150, 300, 874, 612, 58, TEAL, BROWN, 7)
    for left in (196, 620):
        sheet.rounded(left, 336, left + 208, 560, 40, TEAL_SEAT, BROWN, 5)
        sheet.rounded_ring(left + 18, 354, left + 190, 542, 30, TEAL_DEEP, 4)

    # The middle cushion did not survive: lining burst, dark hollow,
    # stuffing already escaping before the dog even sits down.
    torn_star(sheet, 512, 452, 166, LINING)
    sheet.oval(512, 456, 92, 84, CAVITY, BROWN, 5)
    puff(sheet, 452, 420, 56)
    puff(sheet, 574, 428, 52)
    puff(sheet, 512, 372, 60)

    # Seat row: intact sides, ruptured centre spilling its insides.
    sheet.rounded(196, 540, 404, 640, 34, TEAL_SEAT, BROWN, 5)
    sheet.rounded(620, 540, 828, 640, 34, TEAL_SEAT, BROWN, 5)
    sheet.rounded(404, 540, 620, 640, 34, TEAL_DEEP, BROWN, 5)
    torn_star(sheet, 512, 592, 102, LINING)
    puff(sheet, 448, 586, 54)
    puff(sheet, 578, 590, 54)

    # Base panel and chunky armrests with rounded caps.
    sheet.rounded(168, 624, 856, 760, 40, TEAL, BROWN, 7)
    sheet.stroke([(198, 676), (826, 676)], TEAL_DEEP, 5)
    sheet.rounded(118, 452, 232, 716, 52, TEAL_PALE, BROWN, 7)
    sheet.rounded(792, 452, 906, 716, 52, TEAL_PALE, BROWN, 7)
    sheet.oval(175, 477, 47, 35, TEAL_PALE, BROWN, 6)
    sheet.oval(849, 477, 47, 35, TEAL_PALE, BROWN, 6)


def paint_dog(sheet):
    cx = 512  # the accused sits dead centre of the wreckage

    # Tail swept proudly across the rug, pale tip, a few fur strokes.
    tail = [(cx + 118, 710), (cx + 230, 740), (cx + 316, 804),
            (cx + 298, 850), (cx + 196, 810), (cx + 116, 774)]
    sheet.polygon(tail, HONEY, BROWN, 6)
    sheet.polygon([(cx + 316, 804), (cx + 298, 850),
                   (cx + 238, 822), (cx + 262, 784)], HONEY_PALE)
    for k in range(3):
        sheet.stroke([(cx + 168 + k * 34, 760 + k * 16),
                      (cx + 224 + k * 30, 798 + k * 14)], HONEY_DEEP, 4)

    # Body and haunches, planted squarely in the ruins.
    sheet.oval(cx, 683, 168, 123, HONEY, BROWN, 7)
    sheet.oval(cx - 110, 740, 66, 72, HONEY_DEEP, BROWN, 6)
    sheet.oval(cx + 110, 740, 66, 72, HONEY_DEEP, BROWN, 6)

    # Cream chest with a scalloped hem.
    sheet.oval(cx, 610, 82, 90, MUZZLE, BROWN, 5)
    for dx in (-58, -20, 20, 58):
        sheet.oval(cx + dx, 677, 30, 29, MUZZLE)
    sheet.arc(cx - 58, 667, 30, 45, 20, 160, BROWN, 5)
    sheet.arc(cx, 677, 30, 45, 20, 160, BROWN, 5)
    sheet.arc(cx + 58, 667, 30, 45, 20, 160, BROWN, 5)
    for top in (566, 606):
        sheet.arc(cx, top + 26, 34, 26, 25, 155, CHEST_LINE, 4)

    # Front legs straight down, paws forward, toes inked in.
    for dx in (-86, 30):
        sheet.rounded(cx + dx, 640, cx + dx + 56, 800, 26, HONEY, BROWN, 6)
        sheet.oval(cx + dx + 29, 801, 37, 25, HONEY_PALE, BROWN, 6)
        for toe in (14, 32, 50):
            sheet.stroke([(cx + dx + toe, 792), (cx + dx + toe, 814)],
                         BROWN, 4)

    # Long floppy ears tucked behind the head.
    for side in (-1, 1):
        ear = [(cx + side * 116, 302), (cx + side * 194, 374),
               (cx + side * 186, 518), (cx + side * 128, 564),
               (cx + side * 94, 468), (cx + side * 96, 350)]
        sheet.polygon(ear, HONEY_DEEP, BROWN, 6)
        for k in range(3):
            x = cx + side * (128 + k * 18)
            sheet.stroke([(x, 392 + k * 8),
                          (x + side * 6, 498 - k * 14)], EAR_SHADE, 4)

    # Head, forehead sheen, muzzle.
    sheet.oval(cx, 377, 142, 139, HONEY, BROWN, 7)
    sheet.oval(cx, 322, 96, 70, HONEY_PALE)
    sheet.oval(cx, 460, 86, 64, MUZZLE, BROWN, 6)

    # Nose with a glint, philtrum, and the unbothered smile.
    sheet.rounded(cx - 40, 404, cx + 40, 456, 22, NOSE, BROWN, 5)
    sheet.oval(cx - 15, 421, 11, 9, NOSE_GLINT)
    sheet.stroke([(cx, 456), (cx, 478)], BROWN, 5)
    sheet.arc(cx - 28, 477, 30, 29, 18, 96, BROWN, 6)
    sheet.arc(cx + 28, 477, 30, 29, 84, 162, BROWN, 6)

    # Tongue tip peeking out: relaxed, definitely not guilty.
    sheet.rounded(cx - 20, 486, cx + 24, 532, 18, TONGUE, BROWN, 5)
    sheet.stroke([(cx + 2, 496), (cx + 2, 520)], TONGUE_LINE, 4)

    # Half-lidded side-eye. The pupils glance away; the lids say the
    # whole performance is beneath notice.
    for dx in (-72, 72):
        sheet.oval(cx + dx, 364, 30, 28, EYE_WHITE, BROWN, 5)
        sheet.oval(cx + dx + 20, 365, 12, 19, NOSE)
        sheet.oval(cx + dx + 24, 356, 4, 4, (255, 255, 255))
        sheet.oval_top_half(cx + dx, 364, 32, 32, HONEY)
        sheet.stroke([(cx + dx - 32, 364), (cx + dx + 32, 364)], BROWN, 6)

    # Raised innocent brows and a blush of pure virtue.
    sheet.arc(cx - 73, 330, 35, 24, 195, 330, BROWN, 7)
    sheet.arc(cx + 73, 330, 35, 24, 210, 345, BROWN, 7)
    for dx in (-112, 112):
        sheet.oval(cx + dx, 436, 26, 16, BLUSH)


def scatter_evidence(sheet):
    # Torn flaps bursting out at seat level, pale undersides showing.
    sheet.polygon([(412, 556), (332, 522), (358, 578), (302, 596),
                   (364, 622), (412, 644)], TEAL_DEEP, BROWN, 5)
    sheet.polygon([(412, 576), (354, 552), (370, 590), (334, 604),
                   (380, 622), (412, 632)], LINING, BROWN, 4)
    sheet.polygon([(612, 556), (692, 522), (666, 578), (722, 596),
                   (660, 622), (612, 644)], TEAL_DEEP, BROWN, 5)
    sheet.polygon([(612, 576), (670, 552), (654, 590), (690, 604),
                   (644, 622), (612, 632)], LINING, BROWN, 4)

    # Ripped seams zig-zagging across both surviving seat cushions.
    sheet.stroke([(224, 566), (264, 592), (302, 564),
                  (342, 594), (382, 568)], BROWN, 5)
    sheet.stroke([(642, 568), (682, 594), (720, 564),
                  (760, 592), (800, 566)], BROWN, 5)

    # Drifts of stuffing on the seat, the armrests, the rug, the floor.
    for x, y, r, lobes in ((300, 596, 72, 11), (724, 596, 72, 11),
                           (238, 660, 56, 9), (786, 660, 56, 9),
                           (172, 468, 44, 9), (852, 468, 44, 9),
                           (330, 856, 76, 11), (700, 862, 82, 11),
                           (512, 912, 64, 9), (178, 790, 52, 9),
                           (852, 796, 54, 9), (122, 916, 46, 9),
                           (906, 922, 48, 9)):
        puff(sheet, x, y, r, lobes)

    # Tufts still drifting down through the air.
    for x, y, r in ((238, 238, 38), (792, 222, 42), (150, 392, 32),
                    (880, 380, 34), (330, 140, 30), (700, 128, 32),
                    (512, 96, 36), (96, 560, 28), (932, 556, 28)):
        puff(sheet, x, y, r, 7)

    # Tiny stray bits everywhere, because of course there are.
    for _ in range(46):
        x = dice.uniform(50, 974)
        y = dice.uniform(60, 940)
        r = dice.uniform(5, 13)
        sheet.oval(x, y, r, r * 0.8, STUFFING, BROWN, 2)

    # The crowning evidence: one tuft worn as a hat, one on the nose.
    puff(sheet, 512, 230, 52)
    puff(sheet, 452, 266, 28, 7)
    puff(sheet, 560, 428, 20, 7)


def encode_png(sheet):
    """Serialize the framebuffer as an 8-bit RGB PNG, filter 0 per row."""
    raw = bytearray()
    row_bytes = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += sheet.pixels[y * row_bytes:(y + 1) * row_bytes]

    def chunk(kind, payload):
        return (struct.pack(">I", len(payload)) + kind + payload
                + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    sheet = Sheet(CREAM_WALL)
    paint_room(sheet)
    paint_sofa(sheet)
    paint_dog(sheet)
    scatter_evidence(sheet)
    png = encode_png(sheet)

    target = None
    if os.path.isdir("/output") and os.access("/output", os.W_OK):
        target = "/output/entry.png"
    if target is not None:
        try:
            with open(target, "wb") as handle:
                handle.write(png)
        except OSError:
            target = None
    if target is None:
        os.makedirs("output", exist_ok=True)
        target = os.path.join("output", "entry.png")
        with open(target, "wb") as handle:
            handle.write(png)
    os.chmod(target, 0o644)
    print("Nothing Happened Here: wrote %s (%dx%d PNG, %d bytes)"
          % (target, SIZE, SIZE, len(png)))


if __name__ == "__main__":
    main()
