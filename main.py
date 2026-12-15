"""Deny Everything: a golden retriever, an exploded sofa cushion,
and unshakeable innocence. Pure-stdlib editorial cartoon painter.
Renders at 2x and downscales to a 1024x1024 PNG for smooth edges.
"""

import math
import os
import struct
import zlib

SS = 2
W = H = 1024 * SS
buf = bytearray(W * H * 3)


def C(hexs):
    return tuple(int(hexs[i:i + 2], 16) for i in (0, 2, 4))


WALL = C("F3E3C8")
WALL_D = C("E8D2AE")
FLOOR = C("B07A4A")
FLOOR_D = C("965F36")
RUG = C("2E7D7B")
RUG_D = C("256664")
SOFA = C("3E6B7E")
SOFA_L = C("4E7F94")
SOFA_D = C("2F5464")
FLUFF = C("FFFFFF")
FLUFF_S = C("E9E2D2")
GOLD = C("E3A94E")
GOLD_D = C("C98A35")
GOLD_L = C("F2C57C")
CREAM = C("F7E3BC")
INK = C("2B2118")
PINK = C("E88CA0")


def px(x, y, col):
    x, y = int(x), int(y)
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(col)


def rect(x0, y0, x1, y1, col):
    x0, y0, x1, y1 = int(x0 * SS), int(y0 * SS), int(x1 * SS), int(y1 * SS)
    row = bytes(col) * max(0, x1 - x0)
    for y in range(max(0, y0), min(H, y1)):
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, col):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for y in range(int(cy - ry), int(cy + ry) + 1):
        if not 0 <= y < H:
            continue
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        x0, x1 = int(cx - dx), int(cx + dx)
        row = bytes(col) * max(0, x1 - x0)
        i = (y * W + max(0, x0)) * 3
        buf[i:i + len(row)] = row


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def poly(points, col):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        if not 0 <= y < H:
            continue
        nodes = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            x0, x1 = int(a), int(b)
            row = bytes(col) * max(0, x1 - x0)
            i = (y * W + max(0, x0)) * 3
            buf[i:i + len(row)] = row


def line(x0, y0, x1, y1, w, col):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * SS))
    for s in range(steps + 1):
        t = s / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, col)


def rrect(x0, y0, x1, y1, r, col):
    rect(x0 + r, y0, x1 - r, y1, col)
    rect(x0, y0 + r, x1, y1 - r, col)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, col)


def puff(cx, cy, r, col=FLUFF):
    """One blob of cushion fluff: overlapping circles, soft shadow."""
    circle(cx, cy + r * 0.18, r * 0.92, FLUFF_S)
    for dx, dy, rr in ((-0.55, 0.1, 0.62), (0.55, 0.1, 0.62),
                       (0, -0.35, 0.72), (-0.3, -0.15, 0.6),
                       (0.3, -0.15, 0.6), (0, 0.15, 0.7)):
        circle(cx + dx * r, cy + dy * r, rr * r, col)


# Tiny 5x7 bitmap font, only the letters the denial needs.
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    " ": ["....."] * 7,
}


def text(cx, y, s, scale, col=INK):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    for ch in s:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, cell in enumerate(row):
                if cell == "#":
                    rect(x + gx * scale, y + gy * scale,
                         x + (gx + 1) * scale, y + (gy + 1) * scale, col)
        x += 6 * scale


def room():
    rect(0, 0, 1024, 712, WALL)
    rect(0, 700, 1024, 1024, FLOOR)
    for x in range(0, 1025, 128):
        line(x, 712, x - 60, 1024, 4, FLOOR_D)
    line(0, 700, 1024, 700, 6, WALL_D)
    ellipse(512, 892, 448, 104, RUG)
    ellipse(512, 892, 398, 84, RUG_D)
    ellipse(512, 892, 348, 66, RUG)
    # Crooked picture frame, knocked askew by the incident.
    poly([(86, 128), (268, 104), (284, 252), (102, 276)], C("8A5A33"))
    poly([(104, 142), (254, 122), (266, 238), (116, 258)], C("BFE0E8"))
    circle(150, 162, 20, C("F6C453"))
    poly([(116, 258), (176, 196), (222, 238), (266, 204), (266, 238)], C("7FA663"))
    # Floor lamp, shade tilted, fluff caught on top.
    line(120, 700, 120, 330, 10, INK)
    ellipse(120, 706, 52, 12, INK)
    poly([(58, 330), (182, 318), (158, 222), (84, 232)], C("E8B04B"))
    puff(150, 216, 26)


def sofa():
    # Back and arms.
    rrect(150, 372, 874, 690, 46, SOFA)
    for i, x in enumerate((196, 402, 608)):
        rrect(x, 396, x + 188, 612, 34, SOFA_L if i != 1 else SOFA)
    rrect(118, 512, 238, 792, 42, SOFA)
    rrect(786, 512, 906, 792, 42, SOFA)
    ellipse(178, 528, 58, 26, SOFA_L)
    ellipse(846, 528, 58, 26, SOFA_L)
    # Seat cushions: the outer two survive. The middle one did not.
    rrect(226, 618, 420, 712, 26, SOFA_L)
    rrect(604, 618, 798, 712, 26, SOFA_L)
    rect(150, 690, 874, 792, SOFA_D)
    for x in (196, 800):
        rect(x, 792, x + 26, 836, INK)
    # Torn fabric flaps where the middle cushion used to be.
    poly([(420, 640), (486, 560), (508, 652)], SOFA_D)
    poly([(604, 640), (540, 552), (522, 652)], SOFA_D)
    poly([(452, 668), (512, 596), (566, 668)], SOFA)


def fluff_field():
    # The crater: a proud mound of stuffing on the middle seat.
    for cx, cy, r in ((368, 676, 62), (452, 646, 78), (512, 626, 88),
                      (576, 646, 78), (656, 676, 62), (420, 706, 66),
                      (604, 706, 66), (512, 700, 84)):
        puff(cx, cy, r)
    # Fallout: armrests, rug, floor, mid-air.
    puff(182, 506, 34)
    puff(848, 500, 30)
    for cx, cy, r in ((196, 862, 44), (320, 918, 54), (700, 924, 58),
                      (836, 856, 42), (512, 952, 48), (120, 946, 36),
                      (912, 944, 38), (262, 800, 30), (768, 806, 32)):
        puff(cx, cy, r)
    for cx, cy, r in ((300, 420, 24), (716, 398, 28), (648, 300, 20),
                      (352, 296, 18), (788, 470, 20), (238, 486, 18)):
        puff(cx, cy, r)


def dog():
    """Planted proudly in the crater. Chin up. Conscience clear."""
    # Tail curling out of the fluff, tip wearing a puff like a trophy.
    line(606, 668, 700, 700, 40, GOLD)
    line(700, 700, 736, 646, 34, GOLD)
    puff(742, 636, 30)
    # Body and cream chest.
    ellipse(512, 596, 118, 132, GOLD)
    ellipse(512, 616, 74, 104, CREAM)
    # Front legs standing in the stuffing, paws planted wide.
    line(448, 640, 432, 742, 46, GOLD)
    line(576, 640, 592, 742, 46, GOLD)
    ellipse(428, 752, 40, 20, GOLD_L)
    ellipse(596, 752, 40, 20, GOLD_L)
    for x in (412, 432, 452, 580, 600, 620):
        line(x, 742, x, 758, 4, GOLD_D)
    # Ears first, then the head held high.
    ellipse(404, 452, 44, 92, GOLD_D)
    ellipse(620, 452, 44, 92, GOLD_D)
    circle(512, 438, 116, GOLD)
    ellipse(512, 368, 84, 52, GOLD_L)
    # Muzzle, nose, and a small, satisfied smile.
    ellipse(512, 492, 66, 48, CREAM)
    ellipse(512, 466, 30, 22, INK)
    circle(500, 458, 8, C("5A4A3A"))
    line(512, 488, 512, 506, 5, INK)
    for a in range(15, 166, 6):
        t = math.radians(a)
        circle(512 + 34 * math.cos(t), 500 + 20 * math.sin(t), 3.4, INK)
    ellipse(512, 532, 20, 12, PINK)
    # Eyes glancing away, brows raised: who, me?
    for cx in (462, 562):
        ellipse(cx, 424, 24, 28, FLUFF)
        circle(cx - 9, 416, 12, INK)
        circle(cx - 13, 411, 4, FLUFF)
    line(430, 380, 486, 366, 9, GOLD_D)
    line(538, 366, 594, 380, 9, GOLD_D)
    # Cheek blush and the evidence: fluff on head and nose.
    ellipse(420, 486, 26, 15, PINK)
    ellipse(604, 486, 26, 15, PINK)
    puff(512, 330, 34)
    puff(558, 474, 15)


def bubble():
    poly([(612, 196), (470, 330), (668, 222)], FLUFF)
    rrect(548, 52, 986, 224, 42, FLUFF)
    for x0, y0, x1, y1 in ((590, 52, 944, 52), (590, 224, 944, 224)):
        line(x0, y0, x1, y1, 5, INK)
    for a in range(0, 360, 4):
        t = math.radians(a)
        for cx, cy, ph in ((590, 94, 180), (944, 94, 270),
                           (944, 182, 0), (590, 182, 90)):
            if ph <= a < ph + 90:
                circle(cx + 42 * math.cos(t), cy + 42 * math.sin(t), 2.6, INK)
    line(548, 94, 548, 182, 5, INK)
    line(986, 94, 986, 182, 5, INK)
    text(767, 76, "I HAVE NO IDEA", 5)
    text(767, 122, "WHAT HAPPENED", 5)
    text(767, 168, "HERE.", 5)


def write_png(path):
    # Box-downscale 2048 -> 1024, then encode a plain RGB PNG.
    out = bytearray()
    for y in range(1024):
        out.append(0)
        for x in range(1024):
            acc = [0, 0, 0]
            for dy in (0, 1):
                base = ((2 * y + dy) * W + 2 * x) * 3
                for dx in (0, 1):
                    i = base + dx * 3
                    acc[0] += buf[i]
                    acc[1] += buf[i + 1]
                    acc[2] += buf[i + 2]
            out += bytes((acc[0] // 4, acc[1] // 4, acc[2] // 4))

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(out), 9))
    png += chunk(b"IEND", b"")
    assert len(png) <= 1048576, len(png)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main() -> None:
    room()
    sofa()
    fluff_field()
    dog()
    bubble()
    os.makedirs("/output", exist_ok=True)
    size = write_png("/output/entry.png")
    print("entry.png", size, "bytes, 1024x1024")


if __name__ == "__main__":
    main()
