#!/usr/bin/env python3
"""Sofa Fluff Denial: an original editorial-cartoon scene drawn in code.

Pure standard library only (the grader runs `python3 -P -s`, no site
packages), so this file carries its own tiny scanline rasterizer and PNG
writer.  The scene is rendered at 2x and box-downscaled for anti-aliasing,
then written to /output/entry.png at exactly 1024x1024.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
SS = 2                      # supersample factor
RW, RH = W * SS, H * SS
buf = bytearray(RW * RH * 3)

# ---------------------------------------------------------------- palette
INK = (74, 44, 32)          # warm brown outline
WALL_TOP = (253, 238, 205)
WALL_BOT = (247, 214, 160)
FLOOR = (176, 116, 72)
FLOOR_D = (150, 94, 56)
RUG = (178, 62, 58)
RUG_RING = (222, 154, 92)
SOFA = (38, 128, 134)
SOFA_D = (26, 96, 104)
SOFA_L = (66, 158, 162)
CUSHION = (238, 166, 74)
CUSHION_D = (214, 138, 52)
HOLE = (44, 34, 40)
FLUFF = (255, 252, 244)
FLUFF_SH = (214, 222, 232)
GOLD = (232, 170, 82)
GOLD_D = (198, 128, 52)
GOLD_L = (250, 206, 130)
CREAM = (255, 240, 210)
NOSE = (52, 36, 36)
PINK = (244, 150, 150)
HALO = (250, 196, 60)


# ---------------------------------------------------------------- raster
def _row(y, x0, x1, color):
    if y < 0 or y >= RH:
        return
    x0 = max(0, x0)
    x1 = min(RW, x1)
    if x1 <= x0:
        return
    i = (y * RW + x0) * 3
    buf[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)


def rect(x, y, w, h, color):
    for yy in range(int(y * SS), int((y + h) * SS)):
        _row(yy, int(x * SS), int((x + w) * SS), color)


def ellipse(cx, cy, rx, ry, color):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _row(yy, int(cx - dx), int(cx + dx), color)


def ellipse_alpha(cx, cy, rx, ry, color, alpha):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        if yy < 0 or yy >= RH:
            continue
        t = (yy - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        for xx in range(max(0, int(cx - dx)), min(RW, int(cx + dx))):
            i = (yy * RW + xx) * 3
            for c in range(3):
                buf[i + c] = int(buf[i + c] * (1 - alpha) + color[c] * alpha)


def polygon(points, color):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _row(yy, int(nodes[i]), int(nodes[i + 1]), color)


def line(x1, y1, x2, y2, width, color):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist / max(1.0, width * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                width / 2, width / 2, color)


def polyline(points, width, color, closed=False):
    pts = list(points) + ([points[0]] if closed else [])
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], width, color)


def arc(cx, cy, rx, ry, a0, a1, width, color):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / max(1.0, width * 0.4)))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, color)
        prev = p


def rrect(x, y, w, h, r, color):
    rect(x + r, y, w - 2 * r, h, color)
    rect(x, y + r, w, h - 2 * r, color)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        ellipse(cx, cy, r, r, color)


def o_ellipse(cx, cy, rx, ry, fill, ow=5):
    ellipse(cx, cy, rx + ow / 2, ry + ow / 2, INK)
    ellipse(cx, cy, rx - ow / 2, ry - ow / 2, fill)


def o_rrect(x, y, w, h, r, fill, ow=5):
    rrect(x - ow / 2, y - ow / 2, w + ow, h + ow, r + ow / 2, INK)
    rrect(x + ow / 2, y + ow / 2, w - ow, h - ow, max(2, r - ow / 2), fill)


def o_polygon(points, fill, ow=5):
    polygon(points, fill)
    polyline(points, ow, INK, closed=True)


# ---------------------------------------------------------------- pieces
def puff(cx, cy, r, rng):
    """One cloud of sofa stuffing: shadowed overlapping white lobes."""
    lobes = [(0, 0, 1.0), (-0.62, 0.18, 0.66), (0.62, 0.16, 0.7),
              (-0.3, -0.34, 0.62), (0.34, -0.36, 0.66), (0, 0.34, 0.72)]
    for dx, dy, s in lobes:
        ellipse(cx + dx * r, cy + dy * r + r * 0.14, r * s, r * s * 0.82,
                FLUFF_SH)
    for dx, dy, s in lobes:
        ellipse(cx + dx * r, cy + dy * r, r * s, r * s * 0.82, FLUFF)
    arc(cx - r * 0.28, cy - r * 0.05, r * 0.3, r * 0.2,
        math.pi * 1.05, math.pi * 1.75, max(2.0, r * 0.07), FLUFF_SH)
    arc(cx + r * 0.34, cy + r * 0.16, r * 0.26, r * 0.17,
        math.pi * 0.1, math.pi * 0.8, max(2.0, r * 0.07), FLUFF_SH)


FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    " ": ["....."] * 7,
}


def text(cx, cy, s, scale, color):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    for ch in s:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "#":
                    rect(x + col * scale, cy + row * scale, scale, scale,
                         color)
        x += 6 * scale


# ---------------------------------------------------------------- scene
def draw():
    rng = random.Random(20261219)

    # wall gradient + floor
    for yy in range(0, 760):
        t = yy / 760
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                  for i in range(3))
        rect(0, yy, W, 1, c)
    rect(0, 760, W, H - 760, FLOOR)
    for i, yy in enumerate(range(792, H, 52)):
        rect(0, yy, W, 4, FLOOR_D)
    for xx in range(90, W, 210):
        rect(xx, 760, 4, H - 760, FLOOR_D)
    rect(0, 748, W, 14, (255, 246, 226))          # skirting board

    # crooked picture frame, knocked askew by the "accident"
    frame = [(96, 96), (300, 70), (322, 240), (118, 268)]
    o_polygon(frame, (250, 248, 238), 7)
    inner = [(122, 118), (282, 98), (298, 222), (140, 244)]
    polygon(inner, (168, 214, 224))
    ellipse(214, 150, 34, 34, (250, 205, 90))     # sun in the picture
    polygon([(128, 238), (200, 168), (258, 232), (292, 196), (296, 226),
             (140, 246)], (96, 166, 110))

    # rug
    ellipse(512, 892, 452, 128, RUG)
    ellipse(512, 892, 452, 128, RUG)
    arc(512, 892, 414, 104, 0, math.tau, 7, RUG_RING)
    arc(512, 892, 330, 76, 0, math.tau, 5, RUG_RING)

    # ------------------------------------------------------------ sofa
    ellipse_alpha(512, 812, 430, 42, (90, 50, 30), 0.35)
    o_rrect(128, 330, 768, 330, 64, SOFA, 7)      # back
    for x in (300, 512, 724):                     # back seams
        line(x, 356, x, 560, 5, SOFA_D)
    # seat cushions: left intact, right exploded
    o_rrect(196, 548, 300, 118, 30, SOFA_L, 6)
    o_rrect(528, 548, 300, 118, 30, SOFA_L, 6)
    # jagged tear in the right cushion, dark hollow inside
    tear = [(636, 560), (692, 588), (662, 620), (724, 612), (700, 652),
            (766, 646), (750, 592), (808, 602), (782, 556), (722, 574),
            (688, 544)]
    polygon(tear, HOLE)
    polyline(tear, 6, INK, closed=True)
    # torn fabric flaps curling back from the hole
    o_polygon([(636, 560), (688, 544), (664, 594), (618, 598)], CUSHION, 5)
    o_polygon([(782, 556), (830, 570), (812, 622), (764, 608)], CUSHION, 5)
    o_polygon([(700, 652), (766, 646), (782, 688), (712, 692)], CUSHION_D, 5)
    # exposed springs boinging out of the hole
    for sx in (692, 736):
        pts = [(sx + (14 if i % 2 else -14), 640 - i * 13) for i in range(6)]
        polyline(pts, 5, (120, 124, 140))
    # arms + base + feet
    o_rrect(92, 452, 128, 268, 52, SOFA, 7)
    o_rrect(804, 452, 128, 268, 52, SOFA, 7)
    ellipse(156, 470, 58, 34, SOFA_L)
    ellipse(868, 470, 58, 34, SOFA_L)
    o_rrect(150, 650, 724, 92, 26, SOFA_D, 6)
    rect(196, 738, 34, 44, INK)
    rect(794, 738, 34, 44, INK)
    # a throw cushion that survived, slumped on the left
    o_polygon([(238, 486), (330, 468), (344, 556), (252, 572)], CUSHION, 6)
    ellipse(292, 520, 14, 14, CUSHION_D)

    # stuffing bursting out of the tear and drifting in the air
    for cx, cy, r in [(724, 540, 52), (648, 530, 38), (792, 520, 42),
                      (700, 676, 44), (780, 668, 36),
                      (716, 508, 40), (820, 470, 34), (884, 392, 30),
                      (806, 300, 26), (640, 430, 28), (548, 372, 22),
                      (912, 520, 26), (452, 330, 20), (352, 396, 24),
                      (262, 330, 20), (150, 420, 24)]:
        puff(cx, cy, r, rng)
    # motion swooshes around the burst
    arc(706, 580, 150, 118, -0.5, 0.7, 6, (196, 150, 96))
    arc(706, 580, 196, 156, -0.9, 0.2, 6, (196, 150, 96))

    # ------------------------------------------------------------ dog
    ellipse_alpha(512, 934, 268, 44, (90, 40, 30), 0.35)
    # haunches
    o_ellipse(392, 842, 104, 96, GOLD, 6)
    o_ellipse(632, 842, 104, 96, GOLD, 6)
    # body: proud upright chest
    o_polygon([(420, 560), (604, 560), (660, 820), (636, 928),
               (388, 928), (364, 820)], GOLD, 6)
    ellipse(512, 742, 84, 168, CREAM)            # chest bib
    for i in range(5):                            # chest fur zigzag
        x = 464 + i * 24
        polygon([(x, 640), (x + 12, 674), (x + 24, 640)], CREAM)
    # tail sweeping out to the right across the rug, fluff on the tip
    tail = [(648, 876), (736, 918), (818, 906), (848, 850)]
    polyline(tail, 52, INK)
    polyline(tail, 42, GOLD_D)
    polyline(tail, 27, GOLD)
    # front legs, planted straight and proper
    o_rrect(420, 752, 64, 166, 28, GOLD_D, 6)
    o_rrect(540, 752, 64, 166, 28, GOLD_D, 6)
    o_ellipse(452, 930, 56, 30, GOLD_L, 6)        # paws
    o_ellipse(572, 930, 56, 30, GOLD_L, 6)
    for px in (436, 460, 556, 580):               # toe lines
        line(px, 912, px, 940, 4, GOLD_D)
    # red collar with a gold tag, worn with great dignity
    arc(512, 566, 96, 40, 0.12, math.pi - 0.12, 22, INK)
    arc(512, 566, 96, 40, 0.12, math.pi - 0.12, 15, (196, 52, 52))
    o_ellipse(512, 618, 17, 17, HALO, 4)
    # ears: long, floppy, darker
    o_ellipse(382, 452, 62, 128, GOLD_D, 6)
    o_ellipse(642, 452, 62, 128, GOLD_D, 6)
    ellipse(388, 470, 34, 92, (176, 108, 44))
    ellipse(636, 470, 34, 92, (176, 108, 44))
    # head, chin up
    o_ellipse(512, 448, 152, 138, GOLD, 7)
    ellipse(512, 386, 128, 74, GOLD_L)            # forehead light
    # muzzle
    o_ellipse(512, 516, 88, 62, CREAM, 5)
    o_ellipse(512, 482, 34, 24, NOSE, 4)
    ellipse(500, 474, 11, 7, (120, 100, 100))     # nose shine
    line(512, 504, 512, 530, 5, INK)
    arc(486, 522, 27, 20, 0.15, math.pi * 0.85, 5, INK)   # smug smile
    arc(538, 522, 27, 20, 0.15, math.pi * 0.85, 5, INK)
    ellipse(398, 512, 30, 18, PINK)               # blush
    ellipse(626, 512, 30, 18, PINK)
    # eyes glancing sideways, the picture of innocence
    for ex in (452, 572):
        o_ellipse(ex, 434, 27, 31, (255, 255, 255), 5)
        ellipse(ex - 11, 424, 13, 16, NOSE)
        ellipse(ex - 15, 418, 4.5, 5.5, (255, 255, 255))
    arc(452, 388, 34, 16, math.pi * 1.12, math.pi * 1.88, 7, GOLD_D)
    arc(572, 388, 34, 16, math.pi * 1.12, math.pi * 1.88, 7, GOLD_D)
    # halo, tilted — butter wouldn't melt
    arc(512, 282, 92, 26, 0, math.tau, 13, (214, 150, 40))
    arc(512, 282, 92, 26, 0, math.tau, 8, HALO)
    # evidence the dog is ignoring: fluff on ear, nose and paw
    puff(646, 372, 30, rng)
    puff(612, 548, 20, rng)
    puff(452, 906, 24, rng)
    puff(788, 908, 30, rng)                       # on the tail tip

    # ------------------------------------------------- fluff everywhere
    for cx, cy, r in [(196, 856, 62), (300, 918, 54), (724, 876, 58),
                      (842, 918, 50), (128, 948, 44), (918, 836, 46),
                      (360, 966, 40), (664, 966, 42), (512, 972, 36),
                      (238, 770, 38), (800, 768, 40), (96, 742, 30),
                      (928, 706, 30), (420, 846, 30), (612, 836, 28)]:
        puff(cx, cy, r, rng)
    # stray single feathers of stuffing drifting down
    for _ in range(46):
        cx, cy = rng.uniform(60, 964), rng.uniform(250, 900)
        if 360 < cx < 664 and 300 < cy < 940:
            continue                              # keep the dog clear
        r = rng.uniform(7, 15)
        ellipse(cx, cy, r, r * 0.55, FLUFF)
        ellipse(cx, cy + 3, r * 0.8, r * 0.4, FLUFF_SH)

    # ---------------------------------------------------- speech bubble
    o_polygon([(668, 196), (612, 300), (724, 214)], (255, 255, 255), 6)
    o_rrect(560, 66, 404, 142, 44, (255, 255, 255), 7)
    text(762, 90, "I SAW", 7, INK)
    text(762, 146, "NOTHING!", 7, INK)


# ---------------------------------------------------------------- output
def downscale():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * RW * 3
        r1 = (2 * y + 1) * RW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1]
                          + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2]
                          + buf[i1 + 5]) >> 2
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    pixels = downscale()
    try:
        os.makedirs("/output", exist_ok=True)
        write_png("/output/entry.png", pixels)
    except OSError:
        write_png(os.path.join(os.getcwd(), "entry.png"), pixels)


if __name__ == "__main__":
    main()
