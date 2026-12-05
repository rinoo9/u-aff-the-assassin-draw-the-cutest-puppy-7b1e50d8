#!/usr/bin/env python3
"""Draw the Cutest Puppy - make.fun entry.

Draws ONE cute puppy image with code and writes it to /output/entry.png.

Pure Python standard library only (no Pillow, no third-party packages,
no network): a tiny software rasterizer draws the puppy into an RGB
buffer at 2x scale, the buffer is box-downsampled to 1024x1024, and the
result is encoded as PNG by hand (zlib + CRC). That matters because the
grader runs ``python3 -P -s`` in a pinned image with no extra packages.

A golden puppy with huge round eyes, floppy brown ears, a pink tongue
and a red collar, on a warm cream background with soft paws and hearts.
Two runs produce byte-identical output.
"""

import binascii
import math
import os
import struct
import zlib

S = 2  # supersample factor
W = 1024 * S
H = 1024 * S

WARM_TOP = (255, 244, 224)
WARM_BOT = (255, 224, 190)
FUR = (246, 190, 107)
FUR_DARK = (214, 154, 74)
FUR_LIGHT = (250, 205, 130)
EAR = (156, 107, 48)
EAR_INNER = (192, 138, 75)
MUZZLE = (252, 239, 210)
DARK = (43, 27, 18)
NOSE = (58, 36, 26)
TONGUE = (247, 141, 158)
TONGUE_LINE = (214, 90, 105)
BLUSH = (246, 170, 165)
RED = (217, 79, 61)
GOLD = (240, 192, 80)
GOLD_LIGHT = (255, 240, 200)
WHITE = (255, 255, 255)
HIGHLIGHT = (255, 255, 255)
PAW_DECO = (232, 196, 150)
HEART_DECO = (245, 178, 178)
SHADOW = (238, 210, 175)


class Canvas:
    """An RGB buffer with solid-color shape fills (slice assignment)."""

    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w, int(x1))
        if x1 <= x0:
            return
        n = x1 - x0
        start = (y * self.w + x0) * 3
        self.buf[start:start + n * 3] = bytes(color) * n

    def rect(self, x0, y0, x1, y1, color):
        for y in range(max(0, int(y0)), min(self.h, int(y1))):
            self._span(y, x0, x1, color)

    def vgrad(self, top, bottom):
        for y in range(self.h):
            t = y / max(self.h - 1, 1)
            c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            self._span(y, 0, self.w, c)

    def ellipse(self, cx, cy, rx, ry, color):
        for y in range(max(0, int(cy - ry)), min(self.h, int(cy + ry) + 1)):
            dy = (y - cy) / ry
            if abs(dy) >= 1:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            self._span(y, cx - dx, cx + dx + 1, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, pts, color):
        """Scanline polygon fill."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0 = max(0, int(min(ys)))
        y1 = min(self.h - 1, int(max(ys)))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x0, yy0 = pts[i]
                x1, yy1 = pts[(i + 1) % n]
                if (yy0 <= y < yy1) or (yy1 <= y < yy0):
                    if yy1 != yy0:
                        xs.append(x0 + (y - yy0) * (x1 - x0) / (yy1 - yy0))
            if len(xs) < 2:
                continue
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, xs[i], xs[i + 1] + 1, color)

    def rot_ellipse(self, cx, cy, rx, ry, angle_deg, color):
        """A rotated ellipse, as a many-sided polygon."""
        a = math.radians(angle_deg)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        steps = 64
        for i in range(steps):
            t = 2.0 * math.pi * i / steps
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        self.polygon(pts, color)

    def disc_line(self, x0, y0, x1, y1, w, color):
        """A thick line drawn as discs along its length."""
        length = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(length / max(w * 0.4, 1.0)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2.0, color)

    def arc(self, cx, cy, r, a0_deg, a1_deg, w, color):
        steps = max(2, int(abs(a1_deg - a0_deg) / 3.0))
        for i in range(steps + 1):
            t = math.radians(a0_deg + (a1_deg - a0_deg) * i / steps)
            self.circle(cx + r * math.cos(t), cy + r * math.sin(t), w / 2.0, color)

    def rounded_rect(self, x0, y0, x1, y1, rad, color):
        self.rect(x0 + rad, y0, x1 - rad, y1, color)
        self.rect(x0, y0 + rad, x1, y1 - rad, color)
        self.circle(x0 + rad, y0 + rad, rad, color)
        self.circle(x1 - rad, y0 + rad, rad, color)
        self.circle(x0 + rad, y1 - rad, rad, color)
        self.circle(x1 - rad, y1 - rad, rad, color)

    def downsample(self):
        """Box-average 2x2 blocks into a 1024x1024 RGB bytes object."""
        ow, oh = self.w // 2, self.h // 2
        out = bytearray(ow * oh * 3)
        buf = self.buf
        sw = self.w * 3
        for oy in range(oh):
            r0 = (2 * oy) * sw
            r1 = (2 * oy + 1) * sw
            o = oy * ow * 3
            for ox in range(ow):
                i0 = r0 + ox * 6
                i1 = r1 + ox * 6
                out[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) // 4
                out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) // 4
                out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) // 4
                o += 3
        return bytes(out)


def paw(c, cx, cy, s, color):
    c.ellipse(cx, cy + 0.16 * s, 0.42 * s, 0.30 * s, color)
    for dx, dy in ((-0.34, -0.34), (0.0, -0.44), (0.34, -0.34)):
        c.circle(cx + dx * s, cy + dy * s, 0.13 * s, color)


def heart(c, cx, cy, s, color):
    c.circle(cx - 0.26 * s, cy - 0.16 * s, 0.26 * s, color)
    c.circle(cx + 0.26 * s, cy - 0.16 * s, 0.26 * s, color)
    c.polygon([(cx - 0.50 * s, cy - 0.05 * s), (cx + 0.50 * s, cy - 0.05 * s),
               (cx, cy + 0.55 * s)], color)


def eye(c, cx, cy, r):
    c.circle(cx, cy, r, DARK)
    c.circle(cx - 0.30 * r, cy - 0.32 * r, 0.34 * r, HIGHLIGHT)
    c.circle(cx + 0.44 * r, cy + 0.50 * r, 0.16 * r, HIGHLIGHT)


def png_bytes(rgb, w, h):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))


def draw():
    c = Canvas(W, H)
    c.vgrad(WARM_TOP, WARM_BOT)

    # faint background paws and hearts
    paw(c, 150, 300, 90, PAW_DECO)
    paw(c, 1900, 420, 80, PAW_DECO)
    paw(c, 240, 1750, 85, PAW_DECO)
    paw(c, 1830, 1700, 90, PAW_DECO)
    heart(c, 330, 150, 70, HEART_DECO)
    heart(c, 1730, 220, 60, HEART_DECO)
    heart(c, 1900, 1450, 55, HEART_DECO)

    # ground shadow
    c.ellipse(1025, 1870, 405, 60, SHADOW)

    # body
    c.ellipse(1025, 1605, 385, 315, FUR)
    c.ellipse(1025, 1515, 325, 185, FUR_LIGHT)

    # collar + tag
    c.polygon([(700, 1330), (1350, 1330), (1300, 1420), (750, 1420)], RED)
    c.circle(1025, 1440, 40, GOLD)
    c.circle(1025, 1440, 17, GOLD_LIGHT)

    # floppy ears (behind the head)
    c.rot_ellipse(610, 800, 210, 330, -24, EAR)
    c.rot_ellipse(610, 810, 130, 250, -24, EAR_INNER)
    c.rot_ellipse(1440, 800, 210, 330, 24, EAR)
    c.rot_ellipse(1440, 810, 130, 250, 24, EAR_INNER)

    # head
    c.circle(1025, 821, 481, FUR)
    # forehead tuft: three soft bumps
    c.circle(985, 362, 30, FUR_DARK)
    c.circle(1032, 352, 32, FUR_DARK)
    c.circle(1067, 365, 28, FUR_DARK)
    c.circle(1007, 370, 22, FUR)
    c.circle(1040, 365, 20, FUR)

    # muzzle
    c.ellipse(1025, 1145, 225, 145, MUZZLE)
    c.ellipse(1025, 1045, 135, 105, MUZZLE)

    # eyes
    eye(c, 800, 780, 105)
    eye(c, 1250, 780, 105)
    # happy eyebrow arcs
    c.arc(800, 690, 100, 200, 340, 14, FUR_DARK)
    c.arc(1250, 690, 100, 200, 340, 14, FUR_DARK)

    # blush
    c.ellipse(710, 1000, 90, 50, BLUSH)
    c.ellipse(1340, 1000, 90, 50, BLUSH)

    # nose
    c.polygon([(950, 990), (1100, 990), (1025, 1075)], NOSE)
    c.ellipse(1025, 1005, 60, 30, NOSE)
    c.ellipse(1005, 997, 20, 12, HIGHLIGHT)

    # smile + tongue
    c.arc(977, 1090, 48, 10, 170, 12, DARK)
    c.arc(1072, 1090, 48, 10, 170, 12, DARK)
    c.rounded_rect(975, 1100, 1075, 1230, 45, TONGUE)
    c.disc_line(1025, 1120, 1025, 1215, 8, TONGUE_LINE)

    # front paws
    c.ellipse(820, 1740, 130, 100, MUZZLE)
    c.ellipse(1230, 1740, 130, 100, MUZZLE)
    for cx in (755, 820, 885):
        c.disc_line(cx, 1700, cx, 1790, 8, FUR_DARK)
    for cx in (1165, 1230, 1295):
        c.disc_line(cx, 1700, cx, 1790, 8, FUR_DARK)

    return png_bytes(c.downsample(), 1024, 1024)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = draw()
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    # The grader reads /output as another user: the file must be 0644.
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
