#!/usr/bin/env python3
"""Cutest Cat Photo Contest -- make.fun entry (program/v1).

Draws ONE original picture of a kitten, procedurally, with pure Python
standard library only (no network, no third-party packages: the grading
sandbox runs `python3 -P -s main.py` with no network access).

The picture: "Mochi", a tiny cream-and-ginger kitten sitting in a wicker
basket, one paw raised in a little wave, a butterfly perched on her ear,
a ball of yarn beside the basket, warm afternoon light and soft bokeh.
Everything is drawn from code -- circles, ellipses, polygons and capsules
-- so the image is fully original.

Output: /output/entry.png (1024 x 1024 PNG, well under the 1 MiB gate).
Deterministic: the same bytes on every run.
"""

import math
import os
import random
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
CREAM = (255, 243, 223)
CREAM_DEEP = (243, 221, 180)
GINGER = (246, 178, 107)
GINGER_DARK = (224, 123, 57)
AMBER = (233, 161, 59)
AMBER_LIGHT = (242, 184, 75)
AMBER_DARK = (201, 127, 31)
PUPIL = (36, 22, 16)
PINK = (242, 139, 139)
PINK_SOFT = (247, 168, 160)
PINK_BEAN = (242, 160, 160)
BASKET = (200, 155, 106)
BASKET_DARK = (166, 124, 78)
BASKET_RIM = (185, 138, 86)
BASKET_HOLE = (138, 106, 66)
BLANKET = (242, 184, 198)
BLANKET_DARK = (232, 154, 174)
YARN = (232, 106, 122)
YARN_DARK = (201, 79, 96)
WHITE = (255, 255, 255)
BROWN_LINE = (201, 106, 90)
WHISKER = (255, 255, 255)


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


# ---------------------------------------------------------------- PNG out
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path, w, h, buf, use_sub_filter=False):
    """buf: bytearray of w*h*3 RGB bytes, row-major."""
    raw = bytearray()
    stride = w * 3
    prev = bytearray(stride)
    for y in range(h):
        row = buf[y * stride:(y + 1) * stride]
        if use_sub_filter:
            raw.append(1)
            filt = bytearray(stride)
            for i in range(stride):
                left = row[i - 3] if i >= 3 else 0
                filt[i] = (row[i] - left) & 0xFF
            raw += filt
        else:
            raw.append(0)
            raw += row
        prev = row
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    def _blend_px(self, x, y, r, g, b, a):
        """Blend one pixel; a in 0..255."""
        if a <= 0 or x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = (y * self.w + x) * 3
        buf = self.buf
        if a >= 255:
            buf[i] = r
            buf[i + 1] = g
            buf[i + 2] = b
        else:
            ia = 255 - a
            buf[i] = (r * a + buf[i] * ia) >> 8
            buf[i + 1] = (g * a + buf[i + 1] * ia) >> 8
            buf[i + 2] = (b * a + buf[i + 2] * ia) >> 8

    def vgrad(self, top, bottom):
        """Vertical gradient, C-level row fills (fast)."""
        w, h = self.w, self.h
        for y in range(h):
            t = y / (h - 1)
            r = int(top[0] + (bottom[0] - top[0]) * t)
            g = int(top[1] + (bottom[1] - top[1]) * t)
            b = int(top[2] + (bottom[2] - top[2]) * t)
            self.buf[y * w * 3:(y + 1) * w * 3] = bytes((r, g, b)) * w

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        """Axis-aligned filled ellipse with 1.3px analytic anti-aliasing."""
        r, g, b = color
        w, h = self.w, self.h
        buf = self.buf
        e = 1.3
        y0 = max(0, int(cy - ry - 2))
        y1 = min(h - 1, int(cy + ry + 2))
        for y in range(y0, y1 + 1):
            dy = (y + 0.5 - cy) / ry
            if abs(dy) >= 1.0:
                continue
            hx = rx * math.sqrt(1.0 - dy * dy)
            xl = cx - hx
            xr = cx + hx
            ix0 = max(0, int(math.ceil(xl + e - 0.5)))
            ix1 = min(w - 1, int(math.floor(xr - e - 0.5)))
            base = y * w * 3
            # left edge pixels
            for x in range(max(0, int(xl - 1)), min(ix0, w)):
                d = (x + 0.5) - xl
                cov = clamp(0.5 + d / e, 0.0, 1.0)
                self._blend_px(x, y, r, g, b, int(alpha * cov))
            # interior
            if ix1 >= ix0:
                if alpha >= 255:
                    buf[base + ix0 * 3:base + (ix1 + 1) * 3] = bytes((r, g, b)) * (ix1 - ix0 + 1)
                else:
                    ia = 255 - alpha
                    for x in range(ix0, ix1 + 1):
                        i = base + x * 3
                        buf[i] = (r * alpha + buf[i] * ia) >> 8
                        buf[i + 1] = (g * alpha + buf[i + 1] * ia) >> 8
                        buf[i + 2] = (b * alpha + buf[i + 2] * ia) >> 8
            # right edge pixels
            for x in range(max(ix1 + 1, 0), min(int(xr + 1), w)):
                d = xr - (x + 0.5)
                cov = clamp(0.5 + d / e, 0.0, 1.0)
                self._blend_px(x, y, r, g, b, int(alpha * cov))

    def disc(self, cx, cy, rad, color, alpha=255):
        self.ellipse(cx, cy, rad, rad, color, alpha)

    def soft_disc(self, cx, cy, rx, ry, color, alpha):
        """Radial falloff disc (quadratic) -- glow, bokeh, blush, shadow."""
        r, g, b = color
        w, h = self.w, self.h
        x0 = max(0, int(cx - rx - 1))
        x1 = min(w - 1, int(cx + rx + 1))
        y0 = max(0, int(cy - ry - 1))
        y1 = min(h - 1, int(cy + ry + 1))
        for y in range(y0, y1 + 1):
            dy = (y + 0.5 - cy) / ry
            dy2 = dy * dy
            for x in range(x0, x1 + 1):
                dx = (x + 0.5 - cx) / rx
                d2 = dx * dx + dy2
                if d2 >= 1.0:
                    continue
                t = 1.0 - math.sqrt(d2)
                self._blend_px(x, y, r, g, b, int(alpha * t * t))

    def poly(self, pts, color, alpha=255):
        """Filled polygon, 2x2 supersampled for smooth edges."""
        r, g, b = color
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x0 = max(0, int(min(xs)))
        x1 = min(self.w - 1, int(max(xs)) + 1)
        y0 = max(0, int(min(ys)))
        y1 = min(self.h - 1, int(max(ys)) + 1)
        n = len(pts)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                hits = 0
                for oy in (0.25, 0.75):
                    py = y + oy
                    for ox in (0.25, 0.75):
                        px = x + ox
                        inside = False
                        j = n - 1
                        for i in range(n):
                            xi, yi = pts[i]
                            xj, yj = pts[j]
                            if ((yi > py) != (yj > py)) and (
                                px < (xj - xi) * (py - yi) / (yj - yi) + xi
                            ):
                                inside = not inside
                            j = i
                        if inside:
                            hits += 1
                if hits:
                    self._blend_px(x, y, r, g, b, int(alpha * hits / 4))

    def capsule(self, x1, y1, x2, y2, width, color, alpha=255):
        """Thick line segment with round caps (whiskers, strokes, yarn)."""
        r, g, b = color
        rad = width / 2.0
        pad = rad + 2
        x0 = max(0, int(min(x1, x2) - pad))
        x1i = min(self.w - 1, int(max(x1, x2) + pad))
        y0 = max(0, int(min(y1, y2) - pad))
        y1i = min(self.h - 1, int(max(y1, y2) + pad))
        dx = x2 - x1
        dy = y2 - y1
        seg2 = dx * dx + dy * dy or 1.0
        for y in range(y0, y1i + 1):
            for x in range(x0, x1i + 1):
                px = x + 0.5 - x1
                py = y + 0.5 - y1
                t = clamp((px * dx + py * dy) / seg2, 0.0, 1.0)
                qx = px - dx * t
                qy = py - dy * t
                dist = math.sqrt(qx * qx + qy * qy)
                cov = clamp(0.5 + (rad - dist) / 1.2, 0.0, 1.0)
                if cov > 0:
                    self._blend_px(x, y, r, g, b, int(alpha * cov))

    def arc(self, cx, cy, rad, a0_deg, a1_deg, width, color, alpha=255):
        """Arc stroke, angles in degrees, 0 = +x, positive clockwise (y down)."""
        span = abs(a1_deg - a0_deg)
        n = max(8, int(span * rad / 9.0))
        prev = None
        for k in range(n + 1):
            a = math.radians(a0_deg + (a1_deg - a0_deg) * k / n)
            pt = (cx + rad * math.cos(a), cy + rad * math.sin(a))
            if prev is not None:
                self.capsule(prev[0], prev[1], pt[0], pt[1], width, color, alpha)
            prev = pt

    def rot_ellipse(self, cx, cy, rx, ry, deg, color, alpha=255):
        """Rotated filled ellipse (paws, butterfly wings)."""
        r, g, b = color
        th = math.radians(deg)
        c, s = math.cos(th), math.sin(th)
        ext = max(rx, ry)
        x0 = max(0, int(cx - ext - 2))
        x1 = min(self.w - 1, int(cx + ext + 2))
        y0 = max(0, int(cy - ext - 2))
        y1 = min(self.h - 1, int(cy + ext + 2))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                dx = x + 0.5 - cx
                dy = y + 0.5 - cy
                u = (dx * c + dy * s) / rx
                v = (-dx * s + dy * c) / ry
                d2 = u * u + v * v
                if d2 >= 1.0:
                    continue
                d = math.sqrt(d2)
                cov = clamp(0.5 + (1.0 - d) * min(rx, ry) / 1.3, 0.0, 1.0)
                self._blend_px(x, y, r, g, b, int(alpha * cov))


# ---------------------------------------------------------------- scene
def draw_background(c):
    c.vgrad((255, 239, 217), (255, 221, 185))
    # warm afternoon sun glow, top left
    c.soft_disc(180, 140, 300, 300, (255, 244, 200), 70)
    c.soft_disc(180, 140, 170, 170, (255, 250, 225), 55)
    # soft bokeh, kept to the edges so the cat stays the clear subject
    for (x, y, r, col, a) in [
        (90, 300, 70, (255, 210, 122), 42),
        (940, 220, 55, (255, 182, 163), 46),
        (880, 820, 80, (255, 255, 255), 34),
        (120, 760, 60, (255, 201, 163), 40),
        (960, 560, 45, (255, 224, 138), 40),
        (60, 520, 40, (255, 255, 255), 30),
        (760, 120, 50, (255, 217, 160), 36),
        (300, 90, 45, (255, 255, 255), 30),
        (920, 950, 58, (255, 205, 150), 34),
        (200, 950, 48, (255, 190, 170), 30),
    ]:
        c.soft_disc(x, y, r, r, col, a)


def draw_basket(c):
    # soft ground shadow
    c.soft_disc(512, 938, 330, 44, (138, 90, 48), 55)
    # woven body: trapezoid with a curved bottom
    body = [(232, 790), (792, 790), (762, 898), (722, 952),
            (600, 970), (424, 970), (302, 952), (262, 898)]
    c.poly(body, BASKET)
    # weave: horizontal rows, alternating shades
    for y, col in [(824, BASKET_DARK), (856, (176, 134, 86)),
                   (888, BASKET_DARK), (920, (176, 134, 86)),
                   (948, BASKET_DARK)]:
        t = (y - 790) / 180.0
        lx = 232 + (284 - 232) * t + 8
        rx = 792 - (792 - 740) * t - 8
        mx = (lx + rx) / 2
        c.capsule(lx, y, mx, y + 5, 5, col, 210)
        c.capsule(mx, y + 5, rx, y, 5, col, 210)
    # weave: short vertical strokes inside the body edges
    for x in range(280, 745, 46):
        for (y0, y1) in [(802, 838), (862, 898), (922, 956)]:
            t = (y0 - 790) / 180.0
            lx = 232 + (284 - 232) * t + 10
            rx = 792 - (792 - 740) * t - 10
            if lx < x < rx:
                c.capsule(x, y0, x, y1, 4, BASKET_DARK, 170)


def draw_yarn(c):
    # ball of yarn beside the basket, with one loose strand curling away
    c.disc(150, 905, 52, YARN)
    c.arc(150, 905, 40, 20, 160, 5, YARN_DARK, 220)
    c.arc(150, 905, 28, 200, 340, 5, YARN_DARK, 220)
    c.arc(150, 905, 16, 40, 200, 4, YARN_DARK, 200)
    c.disc(132, 888, 7, (255, 255, 255), 90)
    c.capsule(196, 882, 250, 852, 4, YARN, 230)
    c.capsule(250, 852, 305, 838, 4, YARN, 230)
    c.capsule(305, 838, 352, 828, 4, YARN, 230)


def draw_ears(c):
    # outer ears (ginger), then pink inner ears; head disc drawn later
    # covers the ear bases so they grow out of the head naturally.
    c.poly([(312, 322), (388, 168), (462, 322)], GINGER)
    c.poly([(688, 322), (612, 168), (538, 322)], GINGER)
    c.poly([(342, 308), (390, 196), (438, 308)], PINK_SOFT)
    c.poly([(658, 308), (610, 196), (562, 308)], PINK_SOFT)
    # little ear-tip tufts
    for (x, y) in [(384, 172), (394, 166), (404, 172),
                   (606, 172), (616, 166), (596, 172)]:
        c.disc(x, y, 6, CREAM, 230)


def draw_eye(c, cx, cy):
    # big amber kitten eye: dark rim, golden iris, round pupil, catchlights
    c.disc(cx, cy, 58, AMBER_DARK)
    c.disc(cx, cy, 50, AMBER)
    c.disc(cx, cy - 6, 34, AMBER_LIGHT, 200)
    c.disc(cx, cy, 25, PUPIL)
    c.disc(cx - 16, cy - 20, 15, WHITE)
    c.disc(cx + 18, cy + 20, 7, WHITE, 220)
    # gentle upper lid line so the gaze reads soft, not staring
    c.arc(cx, cy, 58, 195, 345, 7, CREAM, 255)


def draw_face(c):
    # head
    c.disc(512, 460, 222, CREAM)
    # warm shading low on the face
    c.soft_disc(512, 630, 180, 120, (247, 217, 168), 45)
    # ginger cap on top of the head + forehead stripes
    c.ellipse(512, 298, 96, 58, GINGER)
    c.capsule(478, 272, 484, 308, 9, GINGER_DARK, 235)
    c.capsule(512, 264, 512, 300, 9, GINGER_DARK, 235)
    c.capsule(546, 272, 540, 308, 9, GINGER_DARK, 235)
    # fluffy cheek tufts along the lower head edge
    for (x, y, r) in [(318, 600, 16), (300, 545, 14),
                      (706, 600, 16), (724, 545, 14)]:
        c.disc(x, y, r, CREAM)
    # eyes
    draw_eye(c, 418, 470)
    draw_eye(c, 606, 470)
    # blush
    c.soft_disc(345, 565, 36, 30, PINK, 70)
    c.soft_disc(679, 565, 36, 30, PINK, 70)
    # pink nose, philtrum, little "w" mouth
    c.poly([(492, 560), (532, 560), (512, 586)], PINK)
    c.disc(505, 566, 5, WHITE, 170)
    c.capsule(512, 586, 512, 600, 4, (217, 106, 106), 230)
    c.arc(497, 600, 14, 15, 165, 4, BROWN_LINE, 230)
    c.arc(527, 600, 14, 15, 165, 4, BROWN_LINE, 230)
    # whiskers, two segments each for a slight natural curve
    for (sx, sy, mx, my, ex, ey) in [
        (352, 542, 296, 528, 240, 518),
        (354, 566, 300, 568, 244, 572),
        (356, 590, 306, 606, 254, 618),
    ]:
        c.capsule(sx, sy, mx, my, 3.5, WHISKER, 215)
        c.capsule(mx, my, ex, ey, 3.5, WHISKER, 215)
    for (sx, sy, mx, my, ex, ey) in [
        (672, 542, 728, 528, 784, 518),
        (670, 566, 724, 568, 780, 572),
        (668, 590, 718, 606, 770, 618),
    ]:
        c.capsule(sx, sy, mx, my, 3.5, WHISKER, 215)
        c.capsule(mx, my, ex, ey, 3.5, WHISKER, 215)
    # faint fur strokes near the head edge for fluff
    rng = random.Random(7)
    for _ in range(30):
        ang = rng.uniform(-0.5, math.pi + 0.5)
        rad = rng.uniform(192, 212)
        bx = 512 + rad * math.cos(ang)
        by = 460 + rad * math.sin(ang)
        if by < 250:  # keep clear of the ears and cap
            continue
        ta = ang + rng.uniform(-0.5, 0.5)
        c.capsule(bx, by, bx + math.cos(ta) * 13, by + math.sin(ta) * 13,
                  3, CREAM_DEEP, 80)


def draw_butterfly(c):
    # a tiny butterfly perched on the kitten's left ear tip
    cx, cy = 388, 172
    c.rot_ellipse(cx - 18, cy - 16, 30, 17, -30, (217, 106, 42), 255)
    c.rot_ellipse(cx + 18, cy - 16, 30, 17, 30, (217, 106, 42), 255)
    c.rot_ellipse(cx - 18, cy - 16, 25, 13, -30, (255, 158, 74), 255)
    c.rot_ellipse(cx + 18, cy - 16, 25, 13, 30, (255, 158, 74), 255)
    c.rot_ellipse(cx - 13, cy + 9, 17, 10, -20, (255, 178, 107), 255)
    c.rot_ellipse(cx + 13, cy + 9, 17, 10, 20, (255, 178, 107), 255)
    c.capsule(cx, cy - 20, cx, cy + 13, 6, (90, 58, 40), 255)
    c.capsule(cx - 2, cy - 20, cx - 11, cy - 36, 2.5, (90, 58, 40), 255)
    c.capsule(cx + 2, cy - 20, cx + 11, cy - 36, 2.5, (90, 58, 40), 255)
    c.disc(cx - 11, cy - 36, 3, (90, 58, 40))
    c.disc(cx + 11, cy - 36, 3, (90, 58, 40))


def draw_rim_back(c):
    # basket rim ring + dark opening, drawn BEFORE the cat so the cat
    # sits inside the basket (the opening stays behind her chest).
    c.ellipse(512, 792, 295, 42, BASKET_RIM)
    c.ellipse(512, 786, 262, 30, BASKET_HOLE)


def draw_rim_and_front(c):
    # front lip of the rim: a crescent band along the bottom of the rim
    # ellipse, drawn AFTER the cat so she reads as tucked into the basket.
    outer = []
    inner = []
    for k in range(25):
        a = math.radians(15 + (165 - 15) * k / 24)
        outer.append((512 + 295 * math.cos(a), 792 + 42 * math.sin(a)))
        inner.append((512 + 262 * math.cos(a), 786 + 30 * math.sin(a)))
    c.poly(outer + inner[::-1], BASKET_RIM)
    # rim highlight
    c.arc(512, 792, 285, 15, 165, 5, (214, 168, 116), 200)
    # folded dusty-rose blanket draped over the right side of the rim
    c.poly([(640, 766), (762, 772), (780, 818), (742, 840), (700, 826),
            (662, 840), (640, 812)], BLANKET)
    c.capsule(662, 786, 748, 792, 5, BLANKET_DARK, 220)
    c.capsule(668, 806, 752, 812, 5, BLANKET_DARK, 220)


def draw_paws(c):
    # left paw resting on the rim, with toe lines; a soft shadow under it
    # keeps it distinct from the cream shoulder behind it.
    c.ellipse(415, 796, 64, 36, CREAM_DEEP)
    c.ellipse(415, 790, 62, 34, CREAM)
    for dx in (-24, 0, 24):
        c.capsule(415 + dx, 764, 415 + dx, 778, 3, (232, 180, 140), 220)
    # right paw raised in a little wave, pink toe beans facing the viewer
    c.capsule(648, 762, 692, 714, 42, CREAM, 255)  # raised foreleg
    c.rot_ellipse(704, 694, 62, 44, -25, CREAM_DEEP)
    c.rot_ellipse(700, 688, 62, 44, -25, CREAM)
    c.disc(700, 700, 16, PINK_BEAN)
    c.disc(672, 668, 8, PINK_BEAN)
    c.disc(700, 658, 8, PINK_BEAN)
    c.disc(728, 668, 8, PINK_BEAN)


def draw_cat(c):
    # shoulders tucked into the basket, one ginger shoulder patch
    c.ellipse(512, 775, 205, 100, CREAM)
    c.ellipse(430, 732, 56, 30, GINGER, 235)
    draw_ears(c)
    draw_face(c)
    draw_butterfly(c)


def draw_scene():
    c = Canvas(W, H)
    draw_background(c)
    draw_basket(c)
    draw_yarn(c)
    draw_rim_back(c)
    draw_cat(c)
    draw_rim_and_front(c)
    draw_paws(c)
    return c


def main():
    out_dir = "/output" if os.path.isdir("/output") else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    canvas = draw_scene()
    size = write_png(out_path, W, H, canvas.buf)
    if size > 1048576:  # gate: at most 1 MiB; re-encode with Sub filter
        size = write_png(out_path, W, H, canvas.buf, use_sub_filter=True)
    os.chmod(out_path, 0o644)
    print(f"wrote {out_path}: {W}x{H} PNG, {size} bytes")
    assert size <= 1048576, "entry.png exceeds the 1 MiB gate"


if __name__ == "__main__":
    main()
