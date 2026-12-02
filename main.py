#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown — entry program (program/v1).

Draws one AI-generated kitten picture procedurally, with the Python
standard library only (no network, no third-party packages), and writes
it to /output/entry.png as a 1024x1024 PNG under 1 MiB.

Scene: a tiny ginger kitten sitting in warm afternoon light, gazing up
at a butterfly with one paw raised — a small fresh moment beyond a plain
portrait. Deterministic: the same seed always paints the same picture,
so the two grading runs reproduce the same entry.
"""

import math
import os
import random
import struct
import zlib

W = 1024
H = 1024
SEED = 20261202


def clamp01(v):
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)


def lerp(a, b, t):
    return a + (b - a) * t


class Canvas:
    """RGB byte buffer with soft-edged shape fills and a kitten mask."""

    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.mask = bytearray(w * h)  # 1 where the kitten is painted

    # -- low level -----------------------------------------------------
    def blend(self, x, y, r, g, b, a):
        if a <= 0.0:
            return
        if x < 0 or x >= self.w or y < 0 or y >= self.h:
            return
        i = (y * self.w + x) * 3
        px = self.px
        if a >= 1.0:
            px[i] = r
            px[i + 1] = g
            px[i + 2] = b
        else:
            ia = 1.0 - a
            px[i] = int(px[i] * ia + r * a + 0.5)
            px[i + 1] = int(px[i + 1] * ia + g * a + 0.5)
            px[i + 2] = int(px[i + 2] * ia + b * a + 0.5)

    def fill_row(self, y, color):
        """Fill a whole row with one flat colour (fast path)."""
        if 0 <= y < self.h:
            row = bytes(color) * self.w
            i = y * self.w * 3
            self.px[i:i + self.w * 3] = row

    def vgrad(self, top, bottom):
        """Vertical gradient background."""
        for y in range(self.h):
            t = y / (self.h - 1)
            c = (int(lerp(top[0], bottom[0], t) + 0.5),
                 int(lerp(top[1], bottom[1], t) + 0.5),
                 int(lerp(top[2], bottom[2], t) + 0.5))
            self.fill_row(y, c)

    # -- shapes --------------------------------------------------------
    def ellipse(self, cx, cy, rx, ry, color, mask=False, alpha=1.0,
                soft=0.02):
        """Axis-aligned ellipse, soft anti-aliased edge.

        color may be a tuple or a callable (x, y) -> (r, g, b).
        """
        w, h = self.w, self.h
        px = self.px
        y0 = max(0, int(cy - ry - 2))
        y1 = min(h - 1, int(cy + ry + 2))
        fn = callable(color)
        for y in range(y0, y1 + 1):
            dy = (y + 0.5 - cy) / ry
            rem = 1.0 - dy * dy
            if rem <= 0.0:
                continue
            hw = rx * math.sqrt(rem)
            x0 = max(0, int(cx - hw - 2))
            x1 = min(w - 1, int(cx + hw + 2))
            base = y * w
            for x in range(x0, x1 + 1):
                dx = (x + 0.5 - cx) / rx
                d = dx * dx + dy * dy
                if d >= 1.0 + soft:
                    continue
                a = alpha if d <= 1.0 else alpha * (1.0 + soft - d) / soft
                if a <= 0.0:
                    continue
                if fn:
                    r, g, b = color(x, y)
                else:
                    r, g, b = color
                i = (base + x) * 3
                if a >= 1.0:
                    px[i] = r
                    px[i + 1] = g
                    px[i + 2] = b
                else:
                    ia = 1.0 - a
                    px[i] = int(px[i] * ia + r * a + 0.5)
                    px[i + 1] = int(px[i + 1] * ia + g * a + 0.5)
                    px[i + 2] = int(px[i + 2] * ia + b * a + 0.5)
                if mask:
                    self.mask[base + x] = 1

    def rot_ellipse(self, cx, cy, rx, ry, angle_deg, color, mask=False,
                    alpha=1.0, soft=0.02):
        """Ellipse rotated by angle_deg (clockwise, degrees)."""
        w, h = self.w, self.h
        px = self.px
        th = math.radians(angle_deg)
        co, si = math.cos(th), math.sin(th)
        ext = math.sqrt((rx * co) ** 2 + (ry * si) ** 2)
        exty = math.sqrt((rx * si) ** 2 + (ry * co) ** 2)
        y0 = max(0, int(cy - exty - 2))
        y1 = min(h - 1, int(cy + exty + 2))
        fn = callable(color)
        for y in range(y0, y1 + 1):
            x0 = max(0, int(cx - ext - 2))
            x1 = min(w - 1, int(cx + ext + 2))
            base = y * w
            for x in range(x0, x1 + 1):
                px_ = x + 0.5 - cx
                py = y + 0.5 - cy
                u = (px_ * co + py * si) / rx
                v = (-px_ * si + py * co) / ry
                d = u * u + v * v
                if d >= 1.0 + soft:
                    continue
                a = alpha if d <= 1.0 else alpha * (1.0 + soft - d) / soft
                if a <= 0.0:
                    continue
                if fn:
                    r, g, b = color(x, y)
                else:
                    r, g, b = color
                i = (base + x) * 3
                if a >= 1.0:
                    px[i] = r
                    px[i + 1] = g
                    px[i + 2] = b
                else:
                    ia = 1.0 - a
                    px[i] = int(px[i] * ia + r * a + 0.5)
                    px[i + 1] = int(px[i + 1] * ia + g * a + 0.5)
                    px[i + 2] = int(px[i + 2] * ia + b * a + 0.5)
                if mask:
                    self.mask[base + x] = 1

    def disc(self, cx, cy, r, color, mask=False, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, mask=mask, alpha=alpha)

    def polyline_discs(self, points, r, color, mask=False, alpha=1.0,
                       step=2.0):
        """Thick curve: discs along the polyline through points."""
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            dist = math.hypot(x1 - x0, y1 - y0)
            n = max(1, int(dist / step))
            for k in range(n + 1):
                t = k / n
                self.disc(lerp(x0, x1, t), lerp(y0, y1, t), r, color,
                          mask=mask, alpha=alpha)

    def radial_glow(self, cx, cy, radius, color, max_alpha):
        """Soft warm glow, strongest at the centre, fading to nothing."""
        w, h = self.w, self.h
        px = self.px
        y0 = max(0, int(cy - radius))
        y1 = min(h - 1, int(cy + radius))
        for y in range(y0, y1 + 1):
            dy = (y + 0.5 - cy) / radius
            x0 = max(0, int(cx - radius))
            x1 = min(w - 1, int(cx + radius))
            base = y * w
            for x in range(x0, x1 + 1):
                dx = (x + 0.5 - cx) / radius
                d = dx * dx + dy * dy
                if d >= 1.0:
                    continue
                a = max_alpha * (1.0 - d) * (1.0 - d)
                i = (base + x) * 3
                ia = 1.0 - a
                px[i] = int(px[i] * ia + color[0] * a + 0.5)
                px[i + 1] = int(px[i + 1] * ia + color[1] * a + 0.5)
                px[i + 2] = int(px[i + 2] * ia + color[2] * a + 0.5)

    def vignette(self, strength=0.16):
        """Gentle darkening toward the corners to focus the eye."""
        w, h = self.w, self.h
        px = self.px
        cx, cy = w / 2.0, h / 2.0
        r2max = (w / 2.0) ** 2 + (h / 2.0) ** 2
        for y in range(h):
            dy = y + 0.5 - cy
            base = y * w
            for x in range(w):
                dx = x + 0.5 - cx
                f = 1.0 - strength * (dx * dx + dy * dy) / r2max
                if f >= 0.999:
                    continue
                i = (base + x) * 3
                px[i] = int(px[i] * f)
                px[i + 1] = int(px[i + 1] * f)
                px[i + 2] = int(px[i + 2] * f)


def write_png(path, canvas):
    """Encode the canvas as a plain (filter 0) PNG, stdlib only."""
    w, h = canvas.w, canvas.h
    raw = bytearray()
    stride = w * 3
    px = canvas.px
    for y in range(h):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", comp) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

# ----------------------------------------------------------------------
# Palette
# ----------------------------------------------------------------------
GINGER = (233, 163, 94)
GINGER_DARK = (199, 122, 56)
GINGER_DEEP = (176, 102, 44)
CREAM = (251, 227, 194)
CREAM_LIGHT = (253, 238, 214)
PINK = (244, 164, 164)
PINK_SOFT = (248, 190, 180)
EYE_AMBER = (216, 140, 46)
PUPIL = (42, 28, 18)
BUTTERFLY = (245, 150, 60)
BUTTERFLY_DARK = (122, 62, 32)


def draw_scene(c):
    """Paint the whole picture onto canvas c."""
    rng = random.Random(SEED)

    # --- background: warm afternoon gradient + sun glow + bokeh -------
    c.vgrad((255, 233, 201), (247, 214, 168))
    c.radial_glow(800, 180, 520, (255, 214, 140), 0.55)
    c.radial_glow(200, 850, 420, (255, 196, 130), 0.25)
    for (bx, by, br, ba) in [(150, 210, 46, 0.10), (880, 420, 60, 0.08),
                             (120, 520, 34, 0.09), (930, 760, 40, 0.07),
                             (320, 120, 28, 0.08)]:
        c.disc(bx, by, br, (255, 240, 200), alpha=ba)

    # --- rug ----------------------------------------------------------
    c.ellipse(512, 948, 430, 96, (232, 180, 138))
    c.ellipse(512, 948, 380, 78, (240, 196, 152))
    c.ellipse(512, 948, 330, 60, (247, 212, 170))

    # --- soft shadow under the kitten ---------------------------------
    c.ellipse(512, 920, 250, 42, (120, 70, 40), alpha=0.16)

    # --- tail: lying curled on the rug to the right of the body --------
    tail_pts = [(640, 884), (724, 902), (796, 884), (828, 836)]
    c.polyline_discs(tail_pts, 30, GINGER, mask=True)
    # tail stripes
    for (tx, ty) in [(700, 900), (768, 892), (812, 862)]:
        c.disc(tx, ty, 31, GINGER_DARK, mask=True, alpha=0.5)
    c.polyline_discs(tail_pts, 21, GINGER, mask=True)

    # --- body: sitting kitten -----------------------------------------
    c.ellipse(512, 700, 178, 205, GINGER, mask=True)
    # lighter chest / belly
    c.ellipse(512, 760, 118, 140, CREAM, mask=True, alpha=0.95)
    # back stripes
    for (sx, sy, ang) in [(400, 560, -18), (512, 530, 0), (624, 560, 18)]:
        c.rot_ellipse(sx, sy, 16, 52, ang, GINGER_DARK, mask=True,
                      alpha=0.5)

    # --- ears (behind the head) ---------------------------------------
    c.rot_ellipse(388, 300, 62, 96, -24, GINGER, mask=True)
    c.rot_ellipse(636, 300, 62, 96, 24, GINGER, mask=True)
    c.rot_ellipse(396, 320, 26, 46, -24, PINK, mask=True, alpha=0.95)
    c.rot_ellipse(628, 320, 26, 46, 24, PINK, mask=True, alpha=0.95)

    # --- head ----------------------------------------------------------
    c.ellipse(512, 440, 196, 184, GINGER, mask=True)
    # warm light from the upper right: soft highlight on the head
    c.ellipse(580, 380, 130, 110, CREAM_LIGHT, mask=True, alpha=0.18)
    # forehead stripes: short, soft, high on the forehead
    for (sx, ang) in [(452, -14), (512, 0), (572, 14)]:
        c.rot_ellipse(sx, 302, 10, 30, ang, GINGER_DARK, mask=True,
                      alpha=0.35)
    # cheek stripes
    c.rot_ellipse(348, 470, 10, 34, 28, GINGER_DARK, mask=True, alpha=0.4)
    c.rot_ellipse(676, 470, 10, 34, -28, GINGER_DARK, mask=True, alpha=0.4)

    # --- muzzle + nose + mouth ----------------------------------------
    c.ellipse(512, 528, 88, 56, CREAM, mask=True, alpha=0.95)
    # nose: small rounded triangle
    c.disc(512, 498, 16, PINK, mask=True)
    c.ellipse(512, 508, 18, 9, PINK, mask=True)
    # mouth: tiny soft "w" under the nose
    c.polyline_discs([(512, 520), (501, 531), (491, 529)], 2.5, GINGER_DEEP,
                     alpha=0.8)
    c.polyline_discs([(512, 520), (523, 531), (533, 529)], 2.5, GINGER_DEEP,
                     alpha=0.8)
    # blush
    c.ellipse(404, 512, 28, 16, PINK_SOFT, mask=True, alpha=0.35)
    c.ellipse(620, 512, 28, 16, PINK_SOFT, mask=True, alpha=0.35)

    # --- eyes: big, round, wide open, looking up at the butterfly -----
    for ex in (436, 588):
        # white
        c.disc(ex, 424, 46, (255, 252, 246), mask=True)
        # dark rim around the iris
        c.disc(ex + 6, 414, 33, GINGER_DEEP, mask=True, alpha=0.55)
        # iris, shifted up toward the butterfly
        c.disc(ex + 6, 414, 30, EYE_AMBER, mask=True)
        # pupil
        c.disc(ex + 8, 412, 15, PUPIL, mask=True)
        # sparkle highlights
        c.disc(ex - 2, 402, 9, (255, 255, 255), mask=True)
        c.disc(ex + 16, 424, 5, (255, 255, 255), mask=True, alpha=0.9)

    # --- whiskers: short, soft -----------------------------------------
    for (x0, y0, x1, y1) in [
            (420, 512, 330, 492), (420, 528, 334, 528), (424, 544, 340, 562),
            (604, 512, 694, 492), (604, 528, 690, 528), (600, 544, 684, 562)]:
        c.polyline_discs([(x0, y0), (x1, y1)], 2, (255, 244, 224),
                         alpha=0.55)

    # --- front paws ----------------------------------------------------
    c.ellipse(442, 872, 52, 42, GINGER, mask=True)
    c.ellipse(582, 872, 52, 42, GINGER, mask=True)
    # toe beans: three tiny pink dots on each paw
    for px_ in (426, 442, 458):
        c.disc(px_, 892, 7, PINK, mask=True, alpha=0.9)
    for px_ in (566, 582, 598):
        c.disc(px_, 892, 7, PINK, mask=True, alpha=0.9)

    # --- raised paw reaching for the butterfly: attached to the body ---
    c.rot_ellipse(664, 630, 44, 54, -30, GINGER_DARK, mask=True, alpha=0.3)
    c.rot_ellipse(664, 630, 40, 50, -30, GINGER, mask=True)
    c.rot_ellipse(664, 630, 24, 30, -30, CREAM, mask=True, alpha=0.9)
    for (tx, ty) in [(686, 592), (696, 606), (690, 622)]:
        c.disc(tx, ty, 6, PINK, mask=True, alpha=0.9)

    # --- butterfly: up and right, clear of the ear ---------------------
    # wings: dark outline, then bright fill, then white dots
    c.rot_ellipse(786, 178, 40, 56, -28, BUTTERFLY_DARK)
    c.rot_ellipse(786, 178, 33, 48, -28, BUTTERFLY)
    c.rot_ellipse(838, 178, 40, 56, 28, BUTTERFLY_DARK)
    c.rot_ellipse(838, 178, 33, 48, 28, BUTTERFLY)
    c.rot_ellipse(792, 226, 26, 34, -160, BUTTERFLY_DARK)
    c.rot_ellipse(792, 226, 21, 28, -160, BUTTERFLY)
    c.rot_ellipse(832, 226, 26, 34, 160, BUTTERFLY_DARK)
    c.rot_ellipse(832, 226, 21, 28, 160, BUTTERFLY)
    c.disc(778, 162, 6, (255, 250, 235), alpha=0.95)
    c.disc(846, 162, 6, (255, 250, 235), alpha=0.95)
    c.disc(786, 210, 5, (255, 250, 235), alpha=0.9)
    c.disc(838, 210, 5, (255, 250, 235), alpha=0.9)
    # body + antennae
    c.rot_ellipse(812, 202, 7, 26, 0, (60, 36, 22))
    c.polyline_discs([(808, 178), (796, 150)], 2, (60, 36, 22))
    c.polyline_discs([(816, 178), (828, 150)], 2, (60, 36, 22))
    c.disc(796, 148, 4, (60, 36, 22))
    c.disc(828, 148, 4, (60, 36, 22))

    # --- fur texture: speckles + short strokes, body only -------------
    w, h = c.w, c.h
    for _ in range(6000):
        x = rng.randrange(w)
        y = rng.randrange(h)
        if not c.mask[y * w + x]:
            continue
        if rng.random() < 0.5:
            col = (246, 196, 130)
        else:
            col = (214, 138, 66)
        c.blend(x, y, col[0], col[1], col[2], 0.10)
    for _ in range(160):
        x = rng.randrange(340, 690)
        y = rng.randrange(560, 920)
        if not c.mask[y * w + x]:
            continue
        ang = rng.uniform(-25, 25)
        ln = rng.uniform(5, 9)
        dx = math.cos(math.radians(ang)) * ln
        dy = math.sin(math.radians(ang + 90)) * ln * 0.3
        col = (214, 138, 66) if rng.random() < 0.6 else (246, 196, 130)
        c.polyline_discs([(x - dx, y - dy), (x + dx, y + dy)], 1.5, col,
                         alpha=0.12)

    # --- finishing light ----------------------------------------------
    c.radial_glow(800, 180, 420, (255, 220, 150), 0.18)
    c.vignette(0.14)


def main():
    out = os.environ.get("OUTPUT_PATH")
    if not out:
        out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    c = Canvas(W, H)
    draw_scene(c)
    size = write_png(out, c)
    print(f"wrote {out} {W}x{H} {size} bytes")
    assert size <= 1_048_576, "entry over 1 MiB gate"


if __name__ == "__main__":
    main()
