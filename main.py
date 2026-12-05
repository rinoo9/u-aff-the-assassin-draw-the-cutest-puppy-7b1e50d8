#!/usr/bin/env python3
"""Draw the Cutest Puppy - make.fun entry.

Draws ONE cute puppy image with code (Pillow shapes only - no photo,
no copied artwork, no network) and writes it to /output/entry.png.

A golden puppy with huge round eyes, floppy brown ears, a pink tongue
and a red collar, on a warm cream background with soft paws and hearts.
The picture is drawn at 2x scale and downscaled for smooth edges, so
two runs produce byte-identical output. Standard library + Pillow only.
"""

import os

from PIL import Image, ImageDraw, ImageFilter

S = 2  # supersample factor
W = 1024 * S
H = 1024 * S

CREAM = (255, 246, 232, 255)
WARM_TOP = (255, 244, 224, 255)
WARM_BOT = (255, 224, 190, 255)
FUR = (246, 190, 107, 255)
FUR_DARK = (214, 154, 74, 255)
EAR = (156, 107, 48, 255)
EAR_INNER = (192, 138, 75, 255)
MUZZLE = (252, 239, 210, 255)
DARK = (43, 27, 18, 255)
NOSE = (58, 36, 26, 255)
PINK = (242, 125, 141, 255)
TONGUE = (247, 141, 158, 255)
BLUSH = (244, 150, 150, 110)
RED = (217, 79, 61, 255)
GOLD = (240, 192, 80, 255)
WHITE = (255, 255, 255, 255)
SHADOW = (120, 70, 30, 46)


def vgrad(size, top, bottom):
    """Vertical gradient, deterministic."""
    w, h = size
    img = Image.new("RGB", (1, h))
    px = img.load()
    for y in range(h):
        t = y / max(h - 1, 1)
        px[0, y] = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
    return img.resize((w, h))


def layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def paste(base, ov):
    base.alpha_composite(ov)


def soft_ellipse(base, box, fill, blur):
    ov = layer()
    d = ImageDraw.Draw(ov)
    d.ellipse(box, fill=fill)
    paste(base, ov.filter(ImageFilter.GaussianBlur(blur)))


def paw(d, cx, cy, s, fill):
    """One little paw print: pad + three toes."""
    d.ellipse([cx - 0.42 * s, cy - 0.10 * s, cx + 0.42 * s, cy + 0.42 * s], fill=fill)
    for dx, dy in ((-0.34, -0.34), (0.0, -0.44), (0.34, -0.34)):
        d.ellipse([cx + dx * s - 0.13 * s, cy + dy * s - 0.13 * s,
                   cx + dx * s + 0.13 * s, cy + dy * s + 0.13 * s], fill=fill)


def heart(d, cx, cy, s, fill):
    d.ellipse([cx - 0.52 * s, cy - 0.42 * s, cx - 0.02 * s, cy + 0.08 * s], fill=fill)
    d.ellipse([cx + 0.02 * s, cy - 0.42 * s, cx + 0.52 * s, cy + 0.08 * s], fill=fill)
    d.polygon([(cx - 0.50 * s, cy - 0.05 * s), (cx + 0.50 * s, cy - 0.05 * s),
               (cx, cy + 0.55 * s)], fill=fill)


def floppy_ear(base, cx, cy, rw, rh, angle, fill, inner):
    """A floppy ear drawn on its own layer, rotated, then pasted."""
    ew, eh = int(rw * 2.6), int(rh * 2.6)
    lay = Image.new("RGBA", (ew, eh), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse([ew * 0.18, eh * 0.10, ew * 0.82, eh * 0.90], fill=fill)
    d.ellipse([ew * 0.30, eh * 0.24, ew * 0.70, eh * 0.82], fill=inner)
    lay = lay.rotate(angle, resample=Image.BICUBIC, center=(ew / 2, eh / 2))
    base.alpha_composite(lay, (int(cx - ew / 2), int(cy - eh / 2)))


def eye(d, cx, cy, r):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=DARK)
    d.ellipse([cx - 0.62 * r, cy - 0.66 * r, cx + 0.06 * r, cy + 0.02 * r], fill=WHITE)
    d.ellipse([cx + 0.28 * r, cy + 0.34 * r, cx + 0.60 * r, cy + 0.66 * r], fill=WHITE)


def draw():
    img = vgrad((W, H), WARM_TOP, WARM_BOT).convert("RGBA")

    # soft glow behind the puppy
    soft_ellipse(img, [W * 0.16, H * 0.10, W * 0.84, H * 0.86], (255, 250, 235, 120), 90)

    # faint background paws and hearts
    deco = layer()
    dd = ImageDraw.Draw(deco)
    paw(dd, 150, 300, 90, (214, 154, 74, 60))
    paw(dd, 1900, 420, 80, (214, 154, 74, 60))
    paw(dd, 240, 1750, 85, (214, 154, 74, 60))
    paw(dd, 1830, 1700, 90, (214, 154, 74, 60))
    heart(dd, 330, 150, 70, (244, 150, 150, 90))
    heart(dd, 1730, 220, 60, (244, 150, 150, 90))
    heart(dd, 1900, 1450, 55, (244, 150, 150, 90))
    paste(img, deco)

    # ground shadow
    soft_ellipse(img, [620, 1810, 1430, 1930], SHADOW, 40)

    # body
    d = ImageDraw.Draw(img)
    d.ellipse([640, 1290, 1410, 1920], fill=FUR)
    d.ellipse([700, 1330, 1350, 1700], fill=(250, 205, 130, 255))

    # collar + tag (behind the head's chin, above the body)
    d.polygon([(700, 1330), (1350, 1330), (1300, 1420), (750, 1420)], fill=RED)
    d.ellipse([985, 1400, 1065, 1480], fill=GOLD)
    d.ellipse([1008, 1423, 1042, 1457], fill=(255, 240, 200, 255))

    # floppy ears (behind the head)
    floppy_ear(img, 610, 800, 210, 330, -24, EAR, EAR_INNER)
    floppy_ear(img, 1440, 800, 210, 330, 24, EAR, EAR_INNER)

    # head
    d = ImageDraw.Draw(img)
    d.ellipse([544, 340, 1506, 1302], fill=FUR)
    # forehead tuft: three soft bumps, not a sharp point
    d.ellipse([955, 330, 1015, 395], fill=FUR_DARK)
    d.ellipse([1000, 315, 1065, 390], fill=FUR_DARK)
    d.ellipse([1040, 335, 1095, 395], fill=FUR_DARK)
    d.ellipse([985, 345, 1030, 395], fill=FUR)
    d.ellipse([1020, 340, 1060, 390], fill=FUR)

    # muzzle
    d.ellipse([800, 1000, 1250, 1290], fill=MUZZLE)
    d.ellipse([890, 940, 1160, 1150], fill=MUZZLE)

    # eyes
    eye(d, 800, 780, 105)
    eye(d, 1250, 780, 105)
    # happy eyebrow arcs
    d.arc([700, 600, 900, 740], start=200, end=340, fill=FUR_DARK, width=14)
    d.arc([1150, 600, 1350, 740], start=200, end=340, fill=FUR_DARK, width=14)

    # blush
    bl = layer()
    bd = ImageDraw.Draw(bl)
    bd.ellipse([620, 950, 800, 1050], fill=BLUSH)
    bd.ellipse([1250, 950, 1430, 1050], fill=BLUSH)
    paste(img, bl.filter(ImageFilter.GaussianBlur(12)))

    # nose
    d = ImageDraw.Draw(img)
    d.polygon([(950, 990), (1100, 990), (1025, 1075)], fill=NOSE)
    d.ellipse([965, 975, 1085, 1035], fill=NOSE)
    d.ellipse([985, 985, 1025, 1010], fill=(255, 255, 255, 200))

    # smile + tongue
    d.arc([930, 1040, 1025, 1140], start=10, end=170, fill=DARK, width=12)
    d.arc([1025, 1040, 1120, 1140], start=10, end=170, fill=DARK, width=12)
    d.rounded_rectangle([975, 1100, 1075, 1230], radius=45, fill=TONGUE)
    d.line([1025, 1120, 1025, 1215], fill=(214, 90, 105, 255), width=8)

    # front paws
    d.ellipse([690, 1640, 950, 1840], fill=MUZZLE)
    d.ellipse([1100, 1640, 1360, 1840], fill=MUZZLE)
    for cx in (755, 820, 885):
        d.line([cx, 1700, cx, 1790], fill=FUR_DARK, width=8)
    for cx in (1165, 1230, 1295):
        d.line([cx, 1700, cx, 1790], fill=FUR_DARK, width=8)

    return img.resize((1024, 1024), Image.LANCZOS).convert("RGB")


def main():
    out = draw()
    os.makedirs("/output", exist_ok=True)
    out.save("/output/entry.png", optimize=True)


if __name__ == "__main__":
    main()
