#!/usr/bin/env python3
"""Draw the Cutest Puppy (round 3) — a golden puppy in autumn leaves.

A golden retriever puppy sits in a pile of red, orange and yellow autumn
leaves under a warm autumn sky, with a red ball beside it and leaves
drifting down. Pure Python standard library only: own rasterizer plus a
hand-rolled PNG encoder (zlib + CRC). Deterministic output — same bytes
on every run.

Writes /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png), 1024x1024.
"""
import hashlib
import math
import os
import random
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
SKY_TOP = (255, 222, 168)
SKY_BOT = (255, 196, 128)
SUN_GLOW = (255, 244, 190)
SUN_CORE = (255, 250, 222)
CLOUD = (255, 247, 232)
TREE_DARK = (96, 112, 62)
TREE_MID = (118, 128, 74)
GROUND_TOP = (172, 166, 96)
GROUND_BOT = (128, 128, 64)
SHADOW = (110, 96, 58)
LEAF_RED = (198, 64, 40)
LEAF_ORANGE = (224, 120, 40)
LEAF_YELLOW = (236, 180, 60)
LEAF_BROWN = (150, 90, 40)
LEAF_RUSSET = (178, 80, 44)
PILE_BASE = (150, 88, 38)
PILE_TOP = (178, 104, 44)
GOLD = (233, 170, 80)
GOLD_DARK = (200, 138, 52)
GOLD_LIGHT = (246, 208, 150)
EAR = (176, 122, 46)
EAR_IN = (140, 92, 34)
CREAM = (250, 220, 170)
NOSE = (40, 24, 16)
EYE = (52, 32, 14)
TONGUE = (238, 128, 138)
WHITE = (250, 250, 250)
BALL_RED = (212, 46, 46)
BLUSH = (240, 170, 140)
GRASS = (120, 120, 60)

# ---------------------------------------------------------------- raster
buf = bytearray(W * H * 3)


def setpx(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = c[0]
        buf[i + 1] = c[1]
        buf[i + 2] = c[2]


def fill_circle(cx, cy, r, c):
    for y in range(max(0, cy - r), min(H, cy + r + 1)):
        dy = y - cy
        dx = int(math.sqrt(max(0, r * r - dy * dy)))
        for x in range(max(0, cx - dx), min(W, cx + dx + 1)):
            setpx(x, y, c)


def fill_ellipse(cx, cy, rx, ry, c):
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        dy = (y - cy) / float(ry)
        dx = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
        for x in range(max(0, cx - dx), min(W, cx + dx + 1)):
            setpx(x, y, c)


def fill_poly(pts, c):
    """Scanline fill for a simple polygon (convex or concave)."""
    ys = [p[1] for p in pts]
    y0 = max(0, min(ys))
    y1 = min(H - 1, max(ys))
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x0, yy0 = pts[i]
            x1, yy1 = pts[(i + 1) % n]
            if (yy0 <= y < yy1) or (yy1 <= y < yy0):
                t = (y - yy0) / float(yy1 - yy0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            xa = max(0, int(math.ceil(xs[i])))
            xb = min(W - 1, int(math.floor(xs[i + 1])))
            for x in range(xa, xb + 1):
                setpx(x, y, c)


def ellipse_rot(cx, cy, rx, ry, ang_deg, c):
    """Filled ellipse rotated by ang_deg, via a 28-gon."""
    a = math.radians(ang_deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for k in range(28):
        t = 2.0 * math.pi * k / 28.0
        ex = rx * math.cos(t)
        ey = ry * math.sin(t)
        pts.append((int(cx + ex * ca - ey * sa), int(cy + ex * sa + ey * ca)))
    fill_poly(pts, c)


def line(x0, y0, x1, y1, c, w=1):
    """Thick line via Bresenham steps with filled circles."""
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    r = max(1, w // 2)
    for s in range(steps + 1):
        t = s / float(steps)
        fill_circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), r, c)


def bezier(p0, p1, p2, c, r0, r1):
    """Quadratic bezier stroke with tapering radius."""
    for s in range(101):
        t = s / 100.0
        x = (1 - t) * (1 - t) * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) * (1 - t) * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        r = int(r0 + (r1 - r0) * t)
        fill_circle(int(x), int(y), max(2, r), c)


def leaf(cx, cy, size, ang, c):
    """A small autumn leaf: rotated ellipse + stem."""
    ellipse_rot(cx, cy, size, max(3, size // 2), ang, c)
    a = math.radians(ang + 90)
    line(cx, cy, int(cx + size * math.cos(a)), int(cy + size * math.sin(a)),
         LEAF_BROWN, 2)


def vgrad(y0, y1, c0, c1):
    for y in range(y0, y1 + 1):
        t = (y - y0) / float(max(1, y1 - y0))
        c = tuple(int(c0[i] + (c1[i] - c0[i]) * t) for i in range(3))
        for x in range(W):
            setpx(x, y, c)


# ---------------------------------------------------------------- scene
def draw():
    rng = random.Random(20261206)

    # sky + sun + clouds
    vgrad(0, 660, SKY_TOP, SKY_BOT)
    fill_circle(170, 140, 95, SUN_GLOW)
    fill_circle(170, 140, 60, SUN_CORE)
    fill_ellipse(700, 120, 120, 34, CLOUD)
    fill_ellipse(760, 132, 90, 26, CLOUD)
    fill_ellipse(860, 205, 100, 28, CLOUD)
    fill_ellipse(350, 92, 90, 24, CLOUD)

    # distant tree line
    for cx in range(20, 1024, 70):
        fill_circle(cx, 648, 52, TREE_DARK)
    for cx in range(55, 1024, 90):
        fill_circle(cx, 656, 44, TREE_MID)
    fill_ellipse(512, 680, 560, 34, TREE_DARK)

    # ground
    vgrad(660, 1023, GROUND_TOP, GROUND_BOT)

    # drifting leaves in the sky
    palette = [LEAF_RED, LEAF_ORANGE, LEAF_YELLOW, LEAF_RUSSET, LEAF_BROWN]
    for _ in range(36):
        lx = rng.randint(50, 970)
        ly = rng.randint(40, 600)
        leaf(lx, ly, rng.randint(11, 17), rng.randint(0, 179),
             palette[rng.randint(0, 4)])

    # leaf pile (mound the puppy sits in)
    fill_ellipse(512, 900, 330, 105, SHADOW)
    fill_ellipse(512, 885, 320, 100, PILE_BASE)
    fill_ellipse(512, 862, 295, 88, PILE_TOP)
    for _ in range(70):
        lx = rng.randint(210, 815)
        ly = rng.randint(800, 950)
        leaf(lx, ly, rng.randint(10, 18), rng.randint(0, 179),
             palette[rng.randint(0, 4)])

    # tail, wagging up to the right
    bezier((640, 780), (730, 720), (800, 690), GOLD_DARK, 26, 13)
    fill_circle(800, 690, 15, GOLD_LIGHT)

    # body + chest + haunches
    fill_ellipse(512, 790, 172, 142, GOLD)
    fill_ellipse(512, 810, 112, 102, GOLD_LIGHT)
    fill_ellipse(388, 878, 58, 32, GOLD_DARK)
    fill_ellipse(636, 878, 58, 32, GOLD_DARK)

    # front legs + paws
    fill_ellipse(462, 872, 34, 62, GOLD)
    fill_ellipse(562, 872, 34, 62, GOLD)
    fill_ellipse(462, 922, 38, 24, GOLD_LIGHT)
    fill_ellipse(562, 922, 38, 24, GOLD_LIGHT)
    line(452, 916, 452, 936, GOLD_DARK, 2)
    line(472, 916, 472, 936, GOLD_DARK, 2)
    line(552, 916, 552, 936, GOLD_DARK, 2)
    line(572, 916, 572, 936, GOLD_DARK, 2)

    # head
    fill_circle(512, 480, 165, GOLD)
    # cheek fluff
    fill_circle(392, 540, 46, GOLD_LIGHT)
    fill_circle(632, 540, 46, GOLD_LIGHT)
    # head tuft
    fill_poly([(486, 330), (500, 296), (512, 328)], GOLD_DARK)
    fill_poly([(508, 330), (524, 292), (538, 328)], GOLD_DARK)

    # floppy ears
    ellipse_rot(362, 480, 56, 112, 18, EAR)
    ellipse_rot(662, 480, 56, 112, -18, EAR)
    ellipse_rot(372, 490, 30, 78, 18, EAR_IN)
    ellipse_rot(652, 490, 30, 78, -18, EAR_IN)

    # eyebrows
    line(408, 408, 462, 398, GOLD_LIGHT, 7)
    line(562, 398, 616, 408, GOLD_LIGHT, 7)

    # big eyes with highlights
    for ex in (445, 579):
        fill_circle(ex, 455, 37, EYE)
        fill_circle(ex - 11, 443, 12, WHITE)
        fill_circle(ex + 12, 468, 5, WHITE)

    # blush
    fill_ellipse(398, 545, 26, 15, BLUSH)
    fill_ellipse(626, 545, 26, 15, BLUSH)

    # muzzle + nose + mouth + tongue
    fill_ellipse(512, 560, 96, 62, GOLD_LIGHT)
    fill_poly([(478, 520), (546, 520), (530, 552), (512, 560), (494, 552)],
              NOSE)
    fill_circle(500, 528, 6, (90, 70, 60))
    line(512, 560, 512, 580, NOSE, 3)
    bezier((512, 580), (486, 596), (470, 584), NOSE, 3, 3)
    bezier((512, 580), (538, 596), (554, 584), NOSE, 3, 3)
    fill_ellipse(512, 606, 28, 38, TONGUE)
    line(512, 586, 512, 632, (200, 90, 100), 2)

    # whiskers
    line(430, 545, 372, 530, CREAM, 2)
    line(430, 562, 374, 556, CREAM, 2)
    line(594, 545, 652, 530, CREAM, 2)
    line(594, 562, 650, 556, CREAM, 2)

    # red ball beside the puppy
    fill_ellipse(812, 898, 78, 20, SHADOW)
    fill_circle(812, 830, 70, BALL_RED)
    bezier((752, 800), (812, 830), (872, 800), WHITE, 12, 12)
    fill_circle(786, 800, 12, WHITE)
    fill_circle(778, 786, 6, WHITE)

    # leaves overlapping the puppy's base (sitting IN the pile)
    for _ in range(16):
        lx = rng.randint(330, 695)
        ly = rng.randint(880, 950)
        leaf(lx, ly, rng.randint(10, 16), rng.randint(0, 179),
             palette[rng.randint(0, 4)])

    # grass blades along the bottom
    for _ in range(22):
        gx = rng.randint(20, 1000)
        line(gx, 1023, gx + rng.randint(-8, 8), rng.randint(985, 1005),
             GRASS, 2)

    # big foreground leaves in the corners
    leaf(70, 985, 24, 30, LEAF_RED)
    leaf(120, 1000, 20, 120, LEAF_ORANGE)
    leaf(955, 990, 24, 140, LEAF_YELLOW)
    leaf(905, 1005, 20, 60, LEAF_RUSSET)


# ---------------------------------------------------------------- PNG
def png_bytes():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    draw()
    data = png_bytes()
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)
    print("wrote %s %d bytes sha256=%s"
          % (path, len(data), hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    main()
