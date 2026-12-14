"""Draw 'Loaf Achieved' as a PNG with only the standard library.

Scene plan (v1): a chibi kitchen robot in a warm, uncluttered kitchen,
hoisting a tilted board overhead. A lopsided sourdough sags toward the
board's low edge. Flour dusts the robot's face and apron, a tipped flour
sack spills at its feet, and one amber eye squints with pride.

Rendering: shapes are rasterised at 2x (ellipses, polygons, thick strokes
made of stamped discs, alpha blends for dust and shadow), box-downsampled
to 1024x1024 for anti-aliasing, then encoded as PNG via zlib.
"""

import math
import os
import struct
import zlib

SS = 2
W = H = 1024
CW = W * SS
CH = H * SS


def C(hexstr):
    return tuple(int(hexstr[i:i + 2], 16) for i in (0, 2, 4))


class Canvas:
    def __init__(self):
        self.pix = bytearray(CW * CH * 3)

    def _span(self, y, x0, x1, color, alpha=255):
        if y < 0 or y >= CH:
            return
        x0 = max(0, x0)
        x1 = min(CW - 1, x1)
        if x1 < x0:
            return
        base = (y * CW + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.pix[base:base + n * 3] = bytes(color) * n
        else:
            a = alpha / 255.0
            for i in range(n):
                j = base + i * 3
                self.pix[j] = int(self.pix[j] * (1 - a) + color[0] * a)
                self.pix[j + 1] = int(self.pix[j + 1] * (1 - a) + color[1] * a)
                self.pix[j + 2] = int(self.pix[j + 2] * (1 - a) + color[2] * a)

    def vgradient(self, top, bottom):
        for y in range(CH):
            t = y / (CH - 1)
            col = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            self._span(y, 0, CW - 1, col)

    def rect(self, x, y, w, h, color, alpha=255):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._span(yy, int(x * SS), int((x + w) * SS) - 1, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255, rot=0.0):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        reach = max(rx, ry)
        cosr, sinr = math.cos(rot), math.sin(rot)
        for yy in range(int(cy - reach), int(cy + reach) + 1):
            dy = yy - cy
            # scan x extent roughly, test per pixel inside bbox row
            for xx in range(int(cx - reach), int(cx + reach) + 1):
                dx = xx - cx
                u = (dx * cosr + dy * sinr) / rx
                v = (-dx * sinr + dy * cosr) / ry
                if u * u + v * v <= 1.0:
                    self._span(yy, xx, xx, color, alpha)

    def disc(self, cx, cy, r, color, alpha=255):
        cx, cy, r = cx * SS, cy * SS, r * SS
        for yy in range(int(cy - r), int(cy + r) + 1):
            dy = yy - cy
            half = math.sqrt(max(0.0, r * r - dy * dy))
            self._span(yy, int(cx - half), int(cx + half), color, alpha)

    def polygon(self, pts, color, alpha=255):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(yy, int(xs[i]), int(xs[i + 1]), color, alpha)

    def stroke(self, pts, width, color, alpha=255):
        r = width / 2.0
        for i in range(len(pts) - 1):
            x1, y1 = pts[i]
            x2, y2 = pts[i + 1]
            steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / max(1.0, r * 0.5)))
            for s in range(steps + 1):
                t = s / steps
                self.disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, alpha=255):
        pts = []
        steps = 48
        for s in range(steps + 1):
            a = a0 + (a1 - a0) * s / steps
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.stroke(pts, width, color, alpha)

    def rounded_rect(self, x, y, w, h, r, color, alpha=255):
        self.rect(x + r, y, w - 2 * r, h, color, alpha)
        self.rect(x, y + r, w, h - 2 * r, color, alpha)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.disc(cx, cy, r, color, alpha)


def scene(cv):
    # --- warm kitchen backdrop -------------------------------------------
    cv.vgradient(C("f7e3c2"), C("eecfa4"))
    # arched window, left, with morning glow
    cv.rounded_rect(78, 92, 238, 392, 110, C("b7d8d2"))
    cv.rounded_rect(96, 110, 202, 356, 92, C("fdeed0"))
    cv.disc(196, 208, 52, C("ffd98a"))
    cv.disc(196, 208, 38, C("ffe9b0"))
    cv.rect(188, 110, 14, 356, C("a8c8c0"))
    cv.rect(96, 282, 202, 14, C("a8c8c0"))
    # (shelf removed in round 3: it lined up with the board and cluttered the joke)
    # counter / floor band
    cv.rect(0, 836, 1024, 188, C("c98d5f"))
    cv.rect(0, 836, 1024, 20, C("e0aa76"))
    for fx in range(0, 1024, 128):
        cv.rect(fx, 856, 6, 168, C("b57a4e"))
    # soft shadow under robot
    cv.ellipse(500, 918, 270, 42, C("9a653c"), alpha=120)

    # --- tipped flour sack + spill (behind feet, left) -------------------
    # irregular spill puddle, not a plate: overlapping flattened blobs
    for sx, sy, srx in ((210, 892, 118), (300, 884, 92), (356, 896, 62),
                        (150, 900, 58)):
        cv.ellipse(sx, sy, srx, 26, C("fffaf0"), alpha=235)
    # sack body leaning over, folded cuff, wheat label
    cv.polygon([(140, 880), (150, 786), (196, 748), (272, 772), (300, 852),
                (252, 896), (176, 898)], C("e8d9bd"))
    cv.polygon([(150, 786), (196, 748), (272, 772), (258, 806), (190, 788),
                (158, 816)], C("f0e2c6"))
    cv.polygon([(252, 752), (330, 800), (306, 844), (236, 806)], C("d9c49c"))
    cv.ellipse(306, 812, 34, 24, C("ffffff"), rot=0.7)   # flour bursting out
    cv.ellipse(322, 838, 26, 18, C("ffffff"), rot=0.7)
    cv.disc(202, 830, 30, C("d96f4e"))
    cv.stroke([(202, 812), (202, 848)], 6, C("f7ddae"))
    for wy in (820, 832, 844):
        cv.stroke([(202, wy), (188, wy - 8)], 5, C("f7ddae"))
        cv.stroke([(202, wy), (216, wy - 8)], 5, C("f7ddae"))

    # --- robot legs / feet ----------------------------------------------
    cv.rounded_rect(420, 796, 52, 84, 22, C("5d8a84"))
    cv.rounded_rect(548, 796, 52, 84, 22, C("5d8a84"))
    cv.ellipse(438, 896, 62, 26, C("466e68"))
    cv.ellipse(584, 896, 62, 26, C("466e68"))

    # --- arms raised wide, elbows out, straining under the board --------
    cv.stroke([(402, 652), (292, 520), (272, 366)], 58, C("6fa39a"))
    cv.stroke([(622, 652), (736, 512), (752, 344)], 58, C("6fa39a"))

    # --- body + apron -----------------------------------------------------
    cv.rounded_rect(372, 586, 280, 252, 84, C("7fb3a8"))
    cv.polygon([(434, 608), (590, 608), (624, 828), (400, 828)], C("f2e7d3"))
    cv.polygon([(434, 608), (590, 608), (598, 668), (426, 668)], C("e6d7ba"))
    cv.rounded_rect(476, 730, 74, 56, 12, C("e0cda8"))
    cv.stroke([(434, 610), (512, 562), (590, 610)], 14, C("d96f4e"))
    # flour on apron: irregular clusters + one clear handprint, not polka dots
    for hx, hy, hr in ((466, 694, 26), (486, 706, 18), (448, 710, 15),
                       (566, 762, 30), (590, 746, 18), (544, 780, 16),
                       (500, 816, 24), (452, 782, 16), (588, 678, 15)):
        cv.ellipse(hx, hy, hr, hr * 0.66, C("ffffff"), alpha=200, rot=0.4)
    cv.disc(512, 640, 13, C("d96f4e"))

    # --- head -------------------------------------------------------------
    cv.disc(372, 486, 34, C("466e68"))   # ear caps
    cv.disc(652, 486, 34, C("466e68"))
    cv.disc(372, 486, 17, C("d96f4e"))
    cv.disc(652, 486, 17, C("d96f4e"))
    cv.rounded_rect(356, 368, 312, 254, 104, C("8fc2b6"))
    # flour settled on top of the head shell
    for hx, hy, hr in ((440, 380, 44), (512, 372, 52), (584, 382, 40)):
        cv.ellipse(hx, hy, hr, 20, C("ffffff"), alpha=215)
    # face plate
    cv.rounded_rect(398, 426, 228, 158, 68, C("fdf3df"))
    # flour dust on face: speckled smears on nose bridge, cheek, chin
    for hx, hy, hr in ((512, 500, 20), (496, 488, 13), (530, 512, 12),
                       (596, 544, 34), (618, 528, 18), (430, 552, 26),
                       (452, 442, 30), (476, 434, 18)):
        cv.ellipse(hx, hy, hr, hr * 0.6, C("ffffff"), alpha=205, rot=0.4)
    # left eye: wide earnest dot; right eye: glowing amber squint of pride
    cv.disc(460, 490, 18, C("33413e"))
    cv.disc(467, 483, 6, C("ffffff"))
    cv.disc(568, 490, 34, C("ffb84d"), alpha=105)          # glow halo
    cv.ellipse(568, 496, 27, 17, C("ffb84d"))              # lit half-disc
    cv.arc(568, 496, 27, 17, math.pi, math.pi * 2, 11, C("e8890c"))
    cv.stroke([(543, 494), (593, 494)], 8, C("8a4d08"))    # squint line
    cv.disc(558, 502, 5, C("fff3d0"))
    # proud grin + cheeks
    cv.arc(514, 516, 34, 26, math.pi * 0.12, math.pi * 0.88, 10, C("33413e"))
    cv.ellipse(438, 534, 24, 14, C("f4a58a"), alpha=170)
    cv.ellipse(592, 534, 24, 14, C("f4a58a"), alpha=170)

    # --- board, tilted down to the right, ends clear of the loaf ---------
    cv.polygon([(196, 358), (852, 266), (860, 310), (204, 402)], C("a9714b"))
    cv.polygon([(196, 358), (852, 266), (856, 290), (200, 382)], C("d29a66"))
    cv.stroke([(236, 376), (820, 288)], 5, C("b57a4e"))    # wood grain
    cv.disc(240, 368, 11, C("8a5a36"))                     # handle hole

    # --- lopsided sourdough: tall peak left, sagging right ---------------
    # One unified crust colour first (round 2's dark rims made separate
    # ovals read as a roast chicken); shading is added only as highlights
    # and a bottom shadow stroke, never as outlines between the lobes.
    cv.ellipse(462, 252, 196, 128, C("dd9a4e"), rot=-0.08)   # tall dome
    cv.ellipse(640, 282, 118, 86, C("dd9a4e"), rot=0.35)    # slumping shoulder
    cv.ellipse(764, 330, 58, 84, C("dd9a4e"), rot=0.18)     # droop over edge
    cv.ellipse(424, 206, 122, 76, C("eab06a"), rot=-0.10)    # highlights
    cv.ellipse(646, 262, 92, 60, C("e6a85c"), rot=0.35)
    cv.ellipse(776, 348, 30, 46, C("eab06a"), rot=0.18)
    # (a bottom shadow arc here read as a smile in round 3; the board's own
    # shadow line under the loaf is enough)
    cv.arc(764, 330, 54, 80, math.pi * 0.15, math.pi * 0.65, 10, C("c97e3d"))
    # score slashes along the peak
    for sx, sy in ((382, 188), (462, 166), (540, 182)):
        cv.arc(sx, sy, 42, 20, math.pi * 1.05, math.pi * 1.75, 10, C("f7ddae"))
    # flour dusting on crust
    for dx, dy, dr in ((420, 168, 42), (528, 162, 34), (640, 232, 30)):
        cv.ellipse(dx, dy, dr, dr * 0.45, C("fff6e6"), alpha=165, rot=-0.15)
    # steam curls, thin and clear of the loaf silhouette
    for sx in (400, 520):
        pts = [(sx + 18 * math.sin(t * 2.6), 96 - t * 62) for t in
               [i / 20 for i in range(21)]]
        cv.stroke(pts, 8, C("ffffff"), alpha=140)

    # --- hands gripping the board underside, drawn last so they read -----
    for hx, hy in ((272, 372), (736, 350)):
        cv.disc(hx, hy, 33, C("466e68"))
        for fx in (-18, 0, 18):
            cv.disc(hx + fx, hy - 28, 11, C("466e68"))     # fingertips over edge
        cv.ellipse(hx, hy - 6, 20, 12, C("ffffff"), alpha=200)  # floury palms

    # --- flour puffs in the air ------------------------------------------
    for px, py, pr, pa in ((300, 420, 26, 120), (724, 420, 30, 110),
                           (664, 150, 20, 100), (330, 170, 18, 100),
                           (770, 560, 22, 90), (252, 600, 20, 90)):
        cv.disc(px, py, pr, C("ffffff"), alpha=pa)
        cv.disc(px + pr, py + 8, pr * 0.6, C("ffffff"), alpha=pa)


def downsample(cv):
    out = bytearray(W * H * 3)
    src = cv.pix
    row = CW * 3
    for y in range(H):
        s0 = (2 * y) * row
        s1 = s0 + row
        d = y * W * 3
        for x in range(W):
            i0 = s0 + x * 6
            i1 = s1 + x * 6
            j = d + x * 3
            out[j] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
            out[j + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] + src[i1 + 4]) >> 2
            out[j + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] + src[i1 + 5]) >> 2
    return out


def png_bytes(pix):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pix[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    cv = Canvas()
    scene(cv)
    data = png_bytes(downsample(cv))
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
