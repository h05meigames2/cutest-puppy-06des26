#!/usr/bin/env python3
"""Draw the Cutest Puppy — a front-facing golden-cream cartoon puppy,
drawn entirely with code (Python 3 standard library only).

Writes one 1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png (fallback /output).

The program implements its own PNG encoder (zlib + struct) and a small
shape rasterizer: filled circles, ellipses (including rotated ones) and
polygons via scanlines, with soft alpha blending for blush and shading.
No image asset is bundled; every pixel comes from the shapes below.
"""

import math
import os
import struct
import zlib

W = H = 1024


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, rgb):
        self.w, self.h = w, h
        self.px = bytearray(rgb * (w * h))

    def set(self, x, y, rgb, alpha=1.0):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            if alpha >= 1.0:
                self.px[i:i + 3] = bytes(rgb)
            else:
                for c in range(3):
                    self.px[i + c] = int(
                        self.px[i + c] * (1.0 - alpha) + rgb[c] * alpha + 0.5)

    def blend_row(self, y, x0, x1, rgb, alpha=1.0):
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if y < 0 or y >= self.h or x0 > x1:
            return
        for x in range(x0, x1 + 1):
            self.set(x, y, rgb, alpha)


def ellipse(c, cx, cy, rx, ry, rgb, alpha=1.0, rot=0.0):
    """Filled ellipse, optionally rotated by rot radians (analytic spans)."""
    cosr, sinr = math.cos(rot), math.sin(rot)
    # quadratic in dx for fixed dy: A*dx^2 + B*dx + C <= 0
    a = (cosr * cosr) / (rx * rx) + (sinr * sinr) / (ry * ry)
    bcoef = 2.0 * cosr * sinr * (1.0 / (rx * rx) - 1.0 / (ry * ry))
    cc = (sinr * sinr) / (rx * rx) + (cosr * cosr) / (ry * ry)
    extent = math.hypot(rx * cosr, ry * sinr) + math.hypot(rx * sinr, ry * cosr)
    y0, y1 = int(cy - extent), int(cy + extent)
    for y in range(max(0, y0), min(c.h, y1 + 1)):
        dy = y - cy
        b = bcoef * dy
        ccv = cc * dy * dy - 1.0
        disc = b * b - 4.0 * a * ccv
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        x_lo = cx + (-b - sq) / (2.0 * a)
        x_hi = cx + (-b + sq) / (2.0 * a)
        c.blend_row(y, int(math.ceil(x_lo)), int(math.floor(x_hi)), rgb, alpha)


def circle(c, cx, cy, r, rgb, alpha=1.0):
    ellipse(c, cx, cy, r, r, rgb, alpha)


def polygon(c, points, rgb, alpha=1.0):
    """Filled polygon via scanlines."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(c.h, int(max(ys)) + 1)):
        xs = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                t = (y - y1) / (y2 - y1)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            c.blend_row(y, int(math.ceil(xs[k])), int(math.floor(xs[k + 1])),
                        rgb, alpha)


def ring(c, cx, cy, r_out, r_in, rgb, alpha=1.0):
    """Filled ring (annulus) of a circle."""
    for y in range(int(cy - r_out), int(cy + r_out) + 1):
        dy = y - cy
        if abs(dy) > r_out:
            continue
        xo = math.sqrt(max(0.0, r_out * r_out - dy * dy))
        xi = math.sqrt(max(0.0, r_in * r_in - dy * dy)) if abs(dy) < r_in else 0.0
        c.blend_row(y, int(cx - xo), int(cx - xi), rgb, alpha)
        c.blend_row(y, int(cx + xi), int(cx + xo), rgb, alpha)


def thick_line(c, x1, y1, x2, y2, width, rgb, alpha=1.0):
    """Short thick line as a rotated rectangle (polygon)."""
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * width / 2, dx / ln * width / 2
    polygon(c, [(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], rgb, alpha)


def arc(c, cx, cy, r, a0, a1, width, rgb, alpha=1.0):
    """Arc drawn as short thick segments."""
    steps = max(8, int(abs(a1 - a0) * r / 6))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev is not None:
            thick_line(c, prev[0], prev[1], p[0], p[1], width, rgb, alpha)
        prev = p


# ------------------------------------------------------------------ PNG
def write_png(path, canvas):
    raw = bytearray()
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.px[y * canvas.w * 3:(y + 1) * canvas.w * 3]

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


# ---------------------------------------------------------------- puppy
# Palette (warm, soft, flat illustration)
CREAM_TOP = (255, 243, 220)
CREAM_BOT = (255, 228, 178)
GLOW = (255, 214, 140)
FUR = (244, 196, 116)          # golden-cream fur
FUR_DARK = (214, 158, 74)      # shading
EAR = (150, 96, 48)            # floppy brown ears
EAR_IN = (178, 122, 66)
MUZZLE = (255, 240, 205)
DARK = (43, 30, 22)            # eyes / nose
COLLAR = (214, 69, 65)         # red collar
GOLD = (240, 183, 60)          # gold tag
BLUSH = (255, 150, 150)
TONGUE = (255, 143, 163)
WHITE = (255, 255, 255)


def draw_puppy(c):
    # --- background: soft vertical gradient + warm glow behind the head
    for y in range(H):
        t = y / (H - 1)
        rgb = tuple(int(CREAM_TOP[i] + (CREAM_BOT[i] - CREAM_TOP[i]) * t)
                    for i in range(3))
        c.blend_row(y, 0, W - 1, rgb)
    # gentle radial glow centred on the head
    for r in range(430, 0, -40):
        a = 0.06 * (1.0 - r / 430.0)
        circle(c, 512, 480, r, GLOW, alpha=a)

    # --- tiny decorative paw prints in the corners (soft, low contrast)
    for (px, py, s, a) in [(120, 140, 1.0, 0.35), (905, 150, 0.9, 0.30),
                           (120, 890, 0.85, 0.28), (910, 880, 1.0, 0.32)]:
        for (dx, dy, rr) in [(0, 0, 16), (-26, -22, 10), (-4, -30, 10),
                             (20, -26, 10), (30, -6, 10)]:
            circle(c, px + int(dx * s), py + int(dy * s), int(rr * s),
                   (232, 178, 110), alpha=a)

    # --- body / chest
    ellipse(c, 512, 900, 235, 190, FUR)                 # chest
    ellipse(c, 512, 905, 150, 135, MUZZLE, alpha=0.85)  # lighter chest patch
    # front paws
    ellipse(c, 415, 955, 78, 52, MUZZLE)
    ellipse(c, 609, 955, 78, 52, MUZZLE)
    for px in (415, 609):                               # toe lines
        for dx in (-26, 0, 26):
            thick_line(c, px + dx, 940, px + dx, 964, 4, FUR_DARK, alpha=0.45)

    # --- floppy ears (behind the head, long and droopy, hugging the head)
    ellipse(c, 288, 500, 98, 225, EAR, rot=0.22)
    ellipse(c, 736, 500, 98, 225, EAR, rot=-0.22)
    ellipse(c, 296, 515, 58, 168, EAR_IN, rot=0.22, alpha=0.9)
    ellipse(c, 728, 515, 58, 168, EAR_IN, rot=-0.22, alpha=0.9)

    # --- head
    ellipse(c, 512, 500, 268, 240, FUR)
    # soft shading under the ears / at the sides of the head
    ellipse(c, 512, 640, 200, 70, FUR_DARK, alpha=0.18)
    # forehead tuft: a small soft cowlick tucked at the top of the head
    ellipse(c, 492, 272, 17, 24, FUR_DARK, alpha=0.8, rot=0.30)
    ellipse(c, 514, 266, 17, 28, FUR_DARK, alpha=0.8)
    ellipse(c, 536, 272, 17, 24, FUR_DARK, alpha=0.8, rot=-0.30)

    # --- muzzle patch
    ellipse(c, 512, 600, 150, 105, MUZZLE)
    ellipse(c, 452, 600, 62, 78, MUZZLE)
    ellipse(c, 572, 600, 62, 78, MUZZLE)

    # --- eyes: huge, round, dark, with big white highlights
    for ex in (392, 632):
        circle(c, ex, 448, 66, DARK)                    # eyeball
        circle(c, ex - 22, 426, 24, WHITE)              # main highlight
        circle(c, ex + 24, 472, 11, WHITE, alpha=0.95)  # small highlight
        # tiny sparkle
        circle(c, ex - 34, 466, 6, WHITE, alpha=0.9)
    # tiny lashes at the outer top corner of each eye
    thick_line(c, 340, 396, 326, 384, 6, DARK, alpha=0.9)
    thick_line(c, 352, 388, 344, 372, 6, DARK, alpha=0.9)
    thick_line(c, 684, 396, 698, 384, 6, DARK, alpha=0.9)
    thick_line(c, 672, 388, 680, 372, 6, DARK, alpha=0.9)
    # gentle eyebrows (curious, happy)
    arc(c, 392, 380, 62, math.pi * 1.15, math.pi * 1.85, 10, FUR_DARK, alpha=0.8)
    arc(c, 632, 380, 62, math.pi * 1.15, math.pi * 1.85, 10, FUR_DARK, alpha=0.8)

    # --- nose: small dark rounded heart
    ellipse(c, 512, 572, 36, 27, DARK)
    polygon(c, [(486, 582), (538, 582), (512, 616)], DARK)
    circle(c, 497, 566, 8, WHITE, alpha=0.85)

    # --- mouth: tiny "w" curve + little tongue peeking out, attached
    arc(c, 478, 612, 34, math.pi * 0.05, math.pi * 0.95, 7, DARK)
    arc(c, 546, 612, 34, math.pi * 0.05, math.pi * 0.95, 7, DARK)
    ellipse(c, 512, 652, 25, 18, TONGUE)                # tongue tip
    arc(c, 512, 646, 25, 0.0, math.pi, 6, (214, 94, 112), alpha=0.7)

    # --- blush cheeks (soft, blended)
    ellipse(c, 318, 560, 52, 32, BLUSH, alpha=0.55)
    ellipse(c, 706, 560, 52, 32, BLUSH, alpha=0.55)

    # --- red collar hugging the neck, with gold tag hanging below it
    arc(c, 512, 560, 190, math.pi * 0.25, math.pi * 0.75, 44, COLLAR)
    # gold tag hanging from the collar
    ring(c, 512, 768, 12, 7, GOLD)
    circle(c, 512, 806, 42, GOLD)
    ring(c, 512, 806, 42, 34, (196, 138, 30))
    # little heart on the tag
    polygon(c, [(512, 824), (492, 802), (492, 788), (502, 784),
                (512, 792), (522, 784), (532, 788), (532, 802)], COLLAR)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    c = Canvas(W, H, CREAM_TOP)
    draw_puppy(c)
    path = os.path.join(out_dir, "entry.png")
    write_png(path, c)
    print("wrote", path)


if __name__ == "__main__":
    main()
