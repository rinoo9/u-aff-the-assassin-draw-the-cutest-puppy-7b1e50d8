#!/usr/bin/env python3
"""Draw the cutest puppy: a tiny white puppy with huge brown eyes,
a red scarf, sitting in a wicker basket in a sunny garden.
Pure stdlib rasteriser + hand-rolled PNG encoder (no Pillow).
Writes entry.png to MAKEFUN_OUTPUT_DIR (default /output)."""

import math
import os
import struct
import zlib

W = 1024
H = 1024
BUF = bytearray(W * H * 3)


def put(x, y, rgb):
    """Set one pixel, silently clipping outside the canvas."""
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        BUF[i] = rgb[0]
        BUF[i + 1] = rgb[1]
        BUF[i + 2] = rgb[2]


def rect(x0, y0, x1, y1, rgb):
    for y in range(max(0, y0), min(H, y1 + 1)):
        for x in range(max(0, x0), min(W, x1 + 1)):
            put(x, y, rgb)


def ellipse(cx, cy, rx, ry, rgb):
    """Filled axis-aligned ellipse."""
    for y in range(int(cy - ry), int(cy + ry) + 1):
        dy = (y - cy) / ry
        if abs(dy) > 1.0:
            continue
        dx = rx * math.sqrt(1.0 - dy * dy)
        for x in range(int(cx - dx), int(cx + dx) + 1):
            put(x, y, rgb)


def circle(cx, cy, r, rgb):
    ellipse(cx, cy, r, r, rgb)


def poly(points, rgb):
    """Filled polygon via even-odd scanline fill."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                t = (y - y0) / (y1 - y0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            for x in range(int(xs[k]), int(xs[k + 1]) + 1):
                put(x, y, rgb)


def rot_ellipse(cx, cy, rx, ry, deg, rgb):
    """Filled ellipse rotated by deg degrees (sampled as a polygon)."""
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(48):
        t = 2.0 * math.pi * i / 48.0
        ex = rx * math.cos(t)
        ey = ry * math.sin(t)
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    poly(pts, rgb)


def line(x0, y0, x1, y1, w, rgb):
    """Thick line drawn as a chain of small circles."""
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(dist / 2) + 1)
    r = max(1, w // 2)
    for i in range(steps + 1):
        t = i / steps
        circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), r, rgb)


def outlined_ellipse(cx, cy, rx, ry, rgb, outline, ow=5):
    """Ellipse with a soft darker outline (outline drawn slightly larger)."""
    ellipse(cx, cy, rx + ow, ry + ow, outline)
    ellipse(cx, cy, rx, ry, rgb)


def outlined_rot_ellipse(cx, cy, rx, ry, deg, rgb, outline, ow=5):
    rot_ellipse(cx, cy, rx + ow, ry + ow, deg, outline)
    rot_ellipse(cx, cy, rx, ry, deg, rgb)


def arc(cx, cy, r, a0, a1, w, rgb):
    """Arc of a circle from angle a0 to a1 (degrees)."""
    steps = 24
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        x = int(cx + r * math.cos(a))
        y = int(cy + r * math.sin(a))
        circle(x, y, max(1, w // 2), rgb)


# ---------------------------------------------------------------- colours
SKY_TOP = (172, 212, 240)
SKY_BOT = (255, 238, 210)
SUN = (255, 226, 130)
SUN_HALO = (255, 240, 180)
CLOUD = (255, 255, 255)
GRASS_TOP = (146, 198, 132)
GRASS_BOT = (108, 172, 104)
WICKER = (182, 130, 74)
WICKER_DARK = (140, 96, 48)
WICKER_LIGHT = (206, 158, 100)
BASKET_IN = (96, 64, 34)
WHITE = (255, 252, 247)
CREAM = (246, 233, 210)
EAR_INNER = (248, 205, 190)
OUTLINE = (96, 74, 60)
EYE_BROWN = (110, 68, 38)
EYE_DARK = (30, 18, 12)
NOSE = (228, 110, 122)
TONGUE = (244, 138, 150)
BLUSH = (255, 178, 178)
SCARF = (222, 58, 58)
SCARF_DARK = (178, 40, 40)
BLANKET = (248, 172, 188)
BLANKET_DARK = (232, 140, 162)
PETAL_PINK = (250, 170, 200)
PETAL_YELLOW = (252, 220, 120)
PETAL_WHITE = (255, 255, 255)
STEM = (90, 150, 90)


def sky_and_grass():
    for y in range(H):
        t = y / (H - 1)
        r = int(SKY_TOP[0] + (SKY_BOT[0] - SKY_TOP[0]) * t)
        g = int(SKY_TOP[1] + (SKY_BOT[1] - SKY_TOP[1]) * t)
        b = int(SKY_TOP[2] + (SKY_BOT[2] - SKY_TOP[2]) * t)
        rect(0, y, W - 1, y, (r, g, b))
    # sun with halo
    circle(150, 140, 96, SUN_HALO)
    circle(150, 140, 68, SUN)
    # clouds
    for cx, cy, s in ((330, 120, 1.0), (760, 90, 0.8), (880, 210, 0.7)):
        ellipse(cx, cy, int(90 * s), int(30 * s), CLOUD)
        ellipse(cx - 55 * s, cy + 12, int(55 * s), int(22 * s), CLOUD)
        ellipse(cx + 55 * s, cy + 12, int(55 * s), int(22 * s), CLOUD)
    # grass
    for y in range(860, H):
        t = (y - 860) / (H - 1 - 860)
        r = int(GRASS_TOP[0] + (GRASS_BOT[0] - GRASS_TOP[0]) * t)
        g = int(GRASS_TOP[1] + (GRASS_BOT[1] - GRASS_TOP[1]) * t)
        b = int(GRASS_TOP[2] + (GRASS_BOT[2] - GRASS_TOP[2]) * t)
        rect(0, y, W - 1, y, (r, g, b))
    # grass blades
    for bx in range(30, W, 46):
        line(bx, 872, bx + 8, 852, 3, (120, 180, 110))
        line(bx + 20, 880, bx + 14, 858, 3, (96, 160, 92))


def flower(cx, cy, petal, center):
    for a in range(5):
        ang = math.radians(a * 72 - 90)
        px = cx + int(16 * math.cos(ang))
        py = cy + int(16 * math.sin(ang))
        circle(px, py, 11, petal)
    circle(cx, cy, 8, center)


def garden_flowers():
    for cx, cy, petal in ((90, 920, PETAL_PINK), (200, 960, PETAL_YELLOW),
                          (900, 930, PETAL_PINK), (960, 980, PETAL_WHITE),
                          (120, 990, PETAL_WHITE), (830, 985, PETAL_YELLOW),
                          (330, 905, PETAL_WHITE), (700, 910, PETAL_YELLOW)):
        line(cx, cy + 8, cx, cy + 46, 4, STEM)
        flower(cx, cy, petal, (250, 190, 60))


def butterfly(cx, cy, wing, body, flap):
    """Tiny butterfly: two wing pairs as rotated ellipses."""
    rot_ellipse(cx - 16, cy - 8, 20, 12, -30 * flap, wing)
    rot_ellipse(cx + 16, cy - 8, 20, 12, 30 * flap, wing)
    rot_ellipse(cx - 13, cy + 10, 13, 9, -55 * flap, wing)
    rot_ellipse(cx + 13, cy + 10, 13, 9, 55 * flap, wing)
    ellipse(cx, cy, 5, 12, body)
    line(cx - 3, cy - 10, cx - 8, cy - 22, 2, body)
    line(cx + 3, cy - 10, cx + 8, cy - 22, 2, body)


def basket():
    # body: trapezoid, wider at the top
    poly([(296, 640), (728, 640), (668, 908), (356, 908)], WICKER)
    # horizontal weave bands
    for y in (700, 760, 820, 872):
        rect(308 + (y - 640) // 6, y, 716 - (y - 640) // 6, y + 14, WICKER_DARK)
    # vertical weave strips
    for x in range(330, 700, 52):
        line(x, 648, x - 18, 900, 10, WICKER_LIGHT)
    # rim
    ellipse(512, 642, 236, 36, WICKER_DARK)
    ellipse(512, 638, 222, 28, WICKER_LIGHT)
    ellipse(512, 640, 196, 20, BASKET_IN)


def blanket():
    # soft pink blanket draped over the basket rim, scalloped edge
    pts = [(300, 628), (724, 628), (700, 668), (660, 648), (620, 676),
           (570, 652), (520, 680), (470, 654), (420, 678), (370, 652),
           (330, 672)]
    poly(pts, BLANKET)
    for x in (380, 470, 560, 650):
        line(x, 640, x + 6, 672, 4, BLANKET_DARK)


def puppy():
    # ---- ears (floppy, cream, behind the head) ----
    outlined_rot_ellipse(318, 392, 66, 128, 28, CREAM, OUTLINE)
    rot_ellipse(322, 400, 38, 92, 28, EAR_INNER)
    outlined_rot_ellipse(706, 392, 66, 128, -28, CREAM, OUTLINE)
    rot_ellipse(702, 400, 38, 92, -28, EAR_INNER)
    # ---- head ----
    outlined_ellipse(512, 408, 188, 182, WHITE, OUTLINE)
    ellipse(512, 470, 128, 96, CREAM)  # warm muzzle shading
    # ---- huge brown eyes ----
    for ex in (436, 588):
        outlined_ellipse(ex, 396, 56, 58, WHITE, OUTLINE, 4)
        circle(ex, 398, 42, EYE_BROWN)
        circle(ex, 400, 24, EYE_DARK)
        circle(ex - 14, 382, 13, WHITE)
        circle(ex + 12, 414, 6, WHITE)
    # eyebrows
    arc(436, 330, 34, 200, 340, 6, OUTLINE)
    arc(588, 330, 34, 200, 340, 6, OUTLINE)
    # ---- cheeks ----
    ellipse(372, 500, 36, 22, BLUSH)
    ellipse(652, 500, 36, 22, BLUSH)
    # ---- nose, mouth, tongue ----
    poly([(512, 486), (478, 506), (512, 522), (546, 506)], NOSE)
    circle(512, 500, 10, NOSE)
    line(512, 522, 512, 542, 5, OUTLINE)
    arc(488, 536, 24, 15, 165, 5, OUTLINE)
    arc(536, 536, 24, 15, 165, 5, OUTLINE)
    ellipse(512, 566, 26, 34, TONGUE)
    line(512, 546, 512, 592, 3, (200, 100, 112))
    # ---- whiskers ----
    for sx in (-1, 1):
        line(512 + sx * 60, 500, 512 + sx * 130, 484, 3, (150, 130, 115))
        line(512 + sx * 60, 516, 512 + sx * 132, 516, 3, (150, 130, 115))
    # ---- red scarf around the neck ----
    poly([(352, 566), (672, 566), (690, 616), (334, 616)], SCARF)
    ellipse(512, 592, 172, 26, SCARF_DARK)
    poly([(352, 566), (672, 566), (690, 616), (334, 616)], SCARF)
    # scarf knot + tails hanging over the basket rim
    circle(640, 606, 26, SCARF_DARK)
    poly([(628, 620), (664, 622), (676, 716), (640, 722), (622, 700)], SCARF)
    poly([(606, 622), (636, 624), (646, 700), (612, 706), (600, 668)], SCARF_DARK)
    # ---- little paws draped over the basket rim ----
    for px in (392, 632):
        outlined_ellipse(px, 688, 56, 30, WHITE, OUTLINE, 4)
        for tx in (-24, 0, 24):
            line(px + tx, 700, px + tx, 712, 3, (200, 185, 170))


def draw():
    sky_and_grass()
    garden_flowers()
    butterfly(180, 250, (255, 170, 60), (60, 40, 30), 1)
    butterfly(862, 300, (180, 130, 230), (50, 35, 60), -1)
    basket()
    blanket()
    puppy()


def png_bytes():
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += BUF[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    draw()
    data = png_bytes()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)
    # read-back verification: the written file must be a valid 1024x1024 PNG
    with open(path, "rb") as f:
        head = f.read(33)
    assert head[:8] == b"\x89PNG\r\n\x1a\n", "bad PNG signature"
    w, h = struct.unpack(">II", head[16:24])
    assert (w, h) == (1024, 1024), "wrong dimensions %sx%s" % (w, h)
    assert os.path.getsize(path) == len(data), "size mismatch on read-back"
    print("verified %s (%d bytes, 1024x1024)" % (path, len(data)))


if __name__ == "__main__":
    main()
