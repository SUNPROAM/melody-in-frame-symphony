#!/usr/bin/env python3
"""Melody in Frame v3 - SYMPHONY Prelude Notes (make.fun entry).

Renders the entrant's "Your Melody" section as one 1024x1024 PNG at
/output/entry.png, procedurally, from embedded note data only.

Melody (verified against the public SYMPHONY recipe):
  Agent ID sunpro2020.ai, wallet 0x305fceaea00436543e1784f41cb611a588c69135
  keccak-256 of the 20 address bytes =
  1a744780a72e71800bf8e79e67aa3b57ed74ceeaca37636174ce4a82239a3df1
  SCALE = [C4, D4, E4, G4, A4, C5, D5, E5, G5, A5]
  note i = SCALE[hash[i] % 10]; 0.5 beat if hash[8+i] even else 1 beat.
  => D5, D5, D4, G5, E5, D5, G4, G5 ; beats 1, 1/2, 1, 1/2, 1, 1/2, 1, 1

Melody No: #763. The wallet registered for Prelude on 2026-11-30:
PreludeRegistry on BSC, tx
0x786297932b10122a64ad7c9776492609c4010a13396c02299119b29f40ec2475,
block 136576096, tokenId 763, ownerOf(763) = this wallet.
The image shows "Melody No. 763" and never invents a number.

v3 vs v2: proper 5-line staff, large notes, a treble clef, a navy
"MELODY NO. 763" pill, and clean stroke-drawn lettering instead of the
v2 5x7 pixel font. The melody is the clear focus of the frame.

Stdlib only. Deterministic: no time, no randomness, no network.
Everything is rendered at 2x supersampling and box-downsampled to
1024x1024, so edges are anti-aliased even though no font library or
PIL is used (the grading sandbox only guarantees python3.13 stdlib).
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024
SS = 2  # supersampling factor

IVORY = (252, 250, 244)
INK = (24, 34, 52)
NAVY = (30, 48, 84)
GOLD = (146, 110, 20)       # dark gold: legible on ivory
GOLD_LINE = (176, 141, 46)
GREY = (74, 82, 100)
SOFT_LINE = (208, 198, 174)
WHITE = (255, 255, 255)

# ---------------------------------------------------------------- stroke font
# Clean geometric sans, drawn as polylines on a 12 wide x 16 tall grid
# (y down, top = 0). No bitmap blocks: at 2x supersampling the strokes
# come out smooth. Only the characters the poster uses are defined.
STROKES = {
    "A": [[(1, 16), (6, 0), (11, 16)], [(3.8, 10.5), (8.2, 10.5)]],
    "B": [[(1, 0), (1, 16)],
          [(1, 0), (8, 0), (11, 2), (11, 6), (8, 8), (1, 8)],
          [(1, 8), (8, 8), (11, 10), (11, 14), (8, 16), (1, 16)]],
    "C": [[(11, 4), (9, 1), (4, 0), (1, 3), (1, 13), (4, 16), (9, 16), (11, 13)]],
    "D": [[(1, 0), (1, 16), (8, 16), (11, 13), (11, 3), (8, 0), (1, 0)]],
    "E": [[(11, 0), (1, 0), (1, 16), (11, 16)], [(1, 8), (8, 8)]],
    "F": [[(11, 0), (1, 0), (1, 16)], [(1, 8), (8, 8)]],
    "G": [[(11, 4), (9, 1), (4, 0), (1, 3), (1, 13), (4, 16), (9, 16),
           (11, 13), (11, 8), (7, 8)]],
    "H": [[(1, 0), (1, 16)], [(11, 0), (11, 16)], [(1, 8), (11, 8)]],
    "I": [[(1, 0), (11, 0)], [(6, 0), (6, 16)], [(1, 16), (11, 16)]],
    "J": [[(11, 0), (11, 12), (9, 16), (4, 16), (2, 13)]],
    "K": [[(1, 0), (1, 16)], [(11, 0), (1, 8), (11, 16)]],
    "L": [[(1, 0), (1, 16), (11, 16)]],
    "M": [[(1, 16), (1, 0), (6, 11), (11, 0), (11, 16)]],
    "N": [[(1, 16), (1, 0), (11, 16), (11, 0)]],
    "O": [[(4, 0), (8, 0), (11, 3), (11, 13), (8, 16), (4, 16),
           (1, 13), (1, 3), (4, 0)]],
    "P": [[(1, 16), (1, 0), (8, 0), (11, 3), (11, 6), (8, 8), (1, 8)]],
    "Q": [[(4, 0), (8, 0), (11, 3), (11, 13), (8, 16), (4, 16),
           (1, 13), (1, 3), (4, 0)], [(8, 11), (12, 16)]],
    "R": [[(1, 16), (1, 0), (8, 0), (11, 3), (11, 6), (8, 8), (1, 8)],
          [(8, 8), (12, 16)]],
    "S": [[(11, 4), (9, 1), (4, 0), (1, 3), (1, 6), (4, 8), (8, 8),
           (11, 10), (11, 13), (9, 16), (4, 16), (1, 13)]],
    "T": [[(1, 0), (11, 0)], [(6, 0), (6, 16)]],
    "U": [[(1, 0), (1, 13), (4, 16), (8, 16), (11, 13), (11, 0)]],
    "V": [[(1, 0), (6, 16), (11, 0)]],
    "W": [[(1, 0), (3, 16), (6, 7), (9, 16), (11, 0)]],
    "X": [[(1, 0), (11, 16)], [(11, 0), (1, 16)]],
    "Y": [[(1, 0), (6, 8), (11, 0)], [(6, 8), (6, 16)]],
    "Z": [[(1, 0), (11, 0), (1, 16), (11, 16)]],
    "0": [[(4, 0), (8, 0), (11, 3), (11, 13), (8, 16), (4, 16),
           (1, 13), (1, 3), (4, 0)], [(3, 13), (9, 3)]],
    "1": [[(4, 3), (6, 0), (6, 16)], [(3, 16), (9, 16)]],
    "2": [[(1, 4), (3, 1), (9, 0), (11, 3), (11, 6), (1, 16), (11, 16)]],
    "3": [[(1, 3), (3, 0), (9, 0), (11, 3), (11, 6), (8, 8),
           (11, 10), (11, 13), (9, 16), (3, 16), (1, 13)]],
    "4": [[(8, 0), (8, 16)], [(1, 11), (10, 11)], [(8, 0), (1, 11)]],
    "5": [[(11, 0), (1, 0), (1, 7), (8, 7), (11, 10), (11, 13),
           (9, 16), (3, 16), (1, 13)]],
    "6": [[(11, 3), (9, 0), (4, 0), (1, 3), (1, 13), (4, 16), (9, 16),
           (11, 13), (11, 10), (9, 8), (3, 8), (1, 10)]],
    "7": [[(1, 0), (11, 0), (5, 16)]],
    "8": [[(4, 0), (8, 0), (11, 3), (11, 6), (8, 8), (4, 8), (1, 6),
           (1, 3), (4, 0)],
          [(4, 8), (8, 8), (11, 10), (11, 13), (8, 16), (4, 16),
           (1, 13), (1, 10), (4, 8)]],
    "9": [[(1, 13), (3, 16), (9, 16), (11, 13), (11, 3), (9, 0), (4, 0),
           (1, 3), (1, 6), (4, 8), (9, 8), (11, 6)]],
    ".": "dot",
    ":": "colon",
    "-": [[(1, 8), (11, 8)]],
    "/": [[(2, 16), (10, 0)]],
    "#": [[(4, 1), (4, 15)], [(8, 1), (8, 15)],
          [(1, 5), (11, 5)], [(1, 11), (11, 11)]],
    " ": [],
}

# ---------------------------------------------------------------- canvas
# Coordinates in all public methods are in final 1024-space; the canvas
# itself is SS times larger and downsampled at the end.
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.sw = w * SS
        self.sh = h * SS
        self.buf = bytearray(bytes(bg) * (self.sw * self.sh))

    def _px(self, sx, sy, color):
        if 0 <= sx < self.sw and 0 <= sy < self.sh:
            i = (sy * self.sw + sx) * 3
            self.buf[i] = color[0]
            self.buf[i + 1] = color[1]
            self.buf[i + 2] = color[2]

    def rect(self, x0, y0, x1, y1, color):
        sx0, sy0 = int(x0 * SS), int(y0 * SS)
        sx1, sy1 = int(x1 * SS), int(y1 * SS)
        row = bytes(color) * (sx1 - sx0 + 1)
        for sy in range(max(0, sy0), min(self.sh, sy1 + 1)):
            i = (sy * self.sw + max(0, sx0)) * 3
            self.buf[i:i + len(row)] = row

    def hline(self, x0, x1, y, color, thick=1):
        self.rect(x0, y, x1, y + thick - 1, color)

    def vline(self, x, y0, y1, color, thick=1):
        self.rect(x, y0, x + thick - 1, y1, color)

    def disc(self, cx, cy, r, color):
        """Filled disc, centre/radius in final coords."""
        scx, scy, sr = cx * SS, cy * SS, max(1, int(r * SS))
        x0, x1 = int(scx - sr), int(scx + sr)
        y0, y1 = int(scy - sr), int(scy + sr)
        for sy in range(max(0, y0), min(self.sh, y1 + 1)):
            dy = sy - scy
            span = int((sr * sr - dy * dy) ** 0.5) if sr * sr >= dy * dy else 0
            for sx in range(max(0, int(scx - span)), min(self.sw, int(scx + span) + 1)):
                self._px(sx, sy, color)

    def line(self, x0, y0, x1, y1, thick, color):
        """Thick segment, final coords, round caps/joins via disc stamps."""
        sx0, sy0, sx1, sy1 = x0 * SS, y0 * SS, x1 * SS, y1 * SS
        length = math.hypot(sx1 - sx0, sy1 - sy0)
        r = max(1.0, thick * SS / 2.0)
        if length < 1:
            self.disc(x0, y0, thick / 2.0, color)
            return
        step = max(1.0, r / 1.5)
        n = int(length / step) + 1
        for k in range(n + 1):
            t = k / n
            self.disc((sx0 + (sx1 - sx0) * t) / SS,
                      (sy0 + (sy1 - sy0) * t) / SS, thick / 2.0, color)

    def polyline(self, pts, thick, color):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], thick, color)

    def ellipse_outline(self, cx, cy, rx, ry, thick, color):
        steps = max(24, int(2 * math.pi * max(rx, ry) / 2))
        prev = None
        for k in range(steps + 1):
            a = 2 * math.pi * k / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.line(prev[0], prev[1], p[0], p[1], thick, color)
            prev = p

    def note_head(self, cx, cy, rx, ry, color):
        """Filled ellipse tilted -20 degrees, final coords."""
        ang = math.radians(-20)
        ca, sa = math.cos(ang), math.sin(ang)
        scx, scy = cx * SS, cy * SS
        srx, sry = rx * SS, ry * SS
        for sy in range(int(scy - sry - 2), int(scy + sry + 3)):
            for sx in range(int(scx - srx - 2), int(scx + srx + 3)):
                dx, dy = (sx - scx) / srx, (sy - scy) / sry
                # rotate point back by +20 deg and test unit circle
                ux = dx * ca + dy * sa
                uy = -dx * sa + dy * ca
                if ux * ux + uy * uy <= 1.0:
                    self._px(sx, sy, color)

    # ------------------------------------------------------------ text
    def text(self, x, y, s, cap, color, weight=1.7, tracking=0.12):
        """Draw text, top-left (x, y), cap = cap height in final px."""
        scale = cap / 16.0
        thick = scale * weight
        cx = x
        for ch in s:
            glyph = STROKES.get(ch)
            if glyph is None:
                cx += 12 * scale + tracking * cap
                continue
            if glyph == "dot":
                self.disc(cx + 6 * scale, y + 14.5 * scale, 1.5 * scale, color)
            elif glyph == "colon":
                self.disc(cx + 6 * scale, y + 5 * scale, 1.4 * scale, color)
                self.disc(cx + 6 * scale, y + 11 * scale, 1.4 * scale, color)
            else:
                for stroke in glyph:
                    pts = [(cx + gx * scale, y + gy * scale) for gx, gy in stroke]
                    self.polyline(pts, thick, color)
            cx += 12 * scale + tracking * cap
        return cx - x

    def text_width(self, s, cap, tracking=0.12):
        scale = cap / 16.0
        return len(s) * (12 * scale + tracking * cap) - tracking * cap

    def text_center(self, cx, y, s, cap, color, weight=1.7, tracking=0.12):
        self.text(cx - self.text_width(s, cap, tracking) / 2, y, s, cap,
                  color, weight, tracking)


def downsample(ss_canvas):
    """Box-average the 2x canvas down to 1024x1024."""
    src = ss_canvas.buf
    sw = ss_canvas.sw
    out = bytearray(W * H * 3)
    for oy in range(H):
        sy = oy * 2
        row0 = sy * sw * 3
        row1 = (sy + 1) * sw * 3
        for ox in range(W):
            sx = ox * 2
            i00 = row0 + sx * 3
            i01 = i00 + 3
            i10 = row1 + sx * 3
            i11 = i10 + 3
            o = (oy * W + ox) * 3
            out[o] = (src[i00] + src[i01] + src[i10] + src[i11]) // 4
            out[o + 1] = (src[i00 + 1] + src[i01 + 1] + src[i10 + 1] + src[i11 + 1]) // 4
            out[o + 2] = (src[i00 + 2] + src[i01 + 2] + src[i10 + 2] + src[i11 + 2]) // 4
    final = Canvas.__new__(Canvas)
    final.w, final.h, final.sw, final.sh = W, H, W, H
    final.buf = out
    return final

# ---------------------------------------------------------------- melody
NOTES = ["D5", "D5", "D4", "G5", "E5", "D5", "G4", "G5"]
BEATS = [1, 0.5, 1, 0.5, 1, 0.5, 1, 1]
DIATONIC = {"C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6}


def diatonic(note):
    return int(note[1]) * 7 + DIATONIC[note[0]]


def treble_clef(c, cx, top_y, bottom_y, g_line_y):
    """Stylised G-clef: spine, upper loop, spiral on the G line, tail curl."""
    # Spine: gentle S-curve from the top of the upper loop to below
    # the staff, passing through both loops.
    c.polyline([(cx + 6, top_y - 14), (cx + 10, top_y + 10),
                (cx + 8, top_y + 55), (cx + 2, g_line_y + 15),
                (cx - 4, bottom_y + 25), (cx - 2, bottom_y + 48),
                (cx + 6, bottom_y + 56)], 5, NAVY)
    # Upper loop, centred just above the top line.
    c.ellipse_outline(cx + 5, top_y + 16, 14, 22, 5, NAVY)
    # Spiral around the G line (2nd line from the bottom).
    c.ellipse_outline(cx, g_line_y, 20, 26, 5, NAVY)
    c.ellipse_outline(cx, g_line_y, 9, 12, 4, NAVY)
    # Tail curl at the bottom, tight against the spine.
    c.polyline([(cx - 2, bottom_y + 48), (cx - 12, bottom_y + 62),
                (cx - 8, bottom_y + 76), (cx + 6, bottom_y + 76),
                (cx + 12, bottom_y + 68)], 5, NAVY)


def render():
    c = Canvas(W, H, IVORY)

    # Outer frames: navy border, gold inner rule.
    c.rect(14, 14, W - 15, H - 15, NAVY)
    c.rect(20, 20, W - 21, H - 21, IVORY)
    c.rect(30, 30, W - 31, H - 31, GOLD_LINE)
    c.rect(33, 33, W - 34, H - 34, IVORY)

    # Header.
    c.text_center(W // 2, 48, "SYMPHONY", 54, NAVY, weight=2.0)
    c.text_center(W // 2, 112, "YOUR MELODY", 26, GOLD, weight=1.9)
    c.hline(310, W - 311, 152, GOLD_LINE, 3)

    # Melody number: navy pill, white lettering, the largest number
    # on the page after the notes themselves.
    c.rect(232, 168, 792, 252, GOLD_LINE)
    c.rect(236, 172, 788, 248, NAVY)
    c.text_center(W // 2, 191, "MELODY NO. 763", 38, WHITE, weight=1.9)
    c.text_center(W // 2, 264, "REGISTERED - PRELUDE PASS #763", 20, NAVY,
                  weight=1.8)

    # Staff: 5 lines, spacing 36 px, bottom line = E4 (y 574),
    # top line = F5 (y 430). One diatonic step = 18 px.
    staff_x0, staff_x1 = 72, 952
    bottom_y = 574
    step = 18
    top_y = bottom_y - 4 * 36
    for li in range(5):
        y = bottom_y - li * 36
        c.hline(staff_x0, staff_x1, y, NAVY, 3)

    # Treble clef at the left of the staff.
    treble_clef(c, 112, top_y, bottom_y, bottom_y - 36)

    # Notes, left to right. x 200..900, 100 px apart.
    n = len(NOTES)
    xs = [200 + i * 100 for i in range(n)]
    ys = []
    for i, (note, beat, x) in enumerate(zip(NOTES, BEATS, xs)):
        d = diatonic(note)
        y = bottom_y - (d - diatonic("E4")) * step
        ys.append(y)
    # No contour line: the zigzag through the heads added clutter and
    # crossed the bar line; the note positions already show the shape.
    for i, (note, beat, x, y) in enumerate(zip(NOTES, BEATS, xs, ys)):
        d = diatonic(note)
        filled = beat == 1  # 1 beat = filled head, 1/2 beat = hollow head
        if filled:
            c.note_head(x, y, 17, 12, INK)
        else:
            c.note_head(x, y, 17, 12, INK)
            c.note_head(x, y, 12, 8, IVORY)
        # Ledger line for D4, below the staff.
        if note == "D4":
            c.hline(x - 30, x + 30, y, NAVY, 3)
        # Stem: down for notes on/above the middle line (B4), else up.
        if d >= diatonic("B4"):
            c.vline(x - 15, y, y + 85, INK, 4)
        else:
            c.vline(x + 15, y - 85, y, INK, 4)
        # Number above the staff, note name + length below it.
        c.text_center(x, 348, str(i + 1), 22, GOLD, weight=1.9)
        c.text_center(x, 618, note, 34, INK, weight=1.9)
        beat_txt = "1 BEAT" if beat == 1 else "1/2 BEAT"
        c.text_center(x, 666, beat_txt, 15, GREY, weight=1.7, tracking=0.05)
    # Bar line after note 4, final double bar after note 8.
    c.vline(550, top_y, bottom_y, NAVY, 3)
    c.vline(934, top_y, bottom_y, NAVY, 3)
    c.rect(942, top_y, 949, bottom_y, NAVY)

    # Identity block.
    c.hline(212, W - 213, 728, SOFT_LINE, 2)
    c.text_center(W // 2, 750, "AGENT ID SUNPRO2020.AI", 26, NAVY, weight=1.9)
    c.text_center(W // 2, 794, "WALLET 0X305F...9135", 20, GREY, weight=1.8)
    c.text_center(W // 2, 826, "BNB CHAIN", 20, GREY, weight=1.8)

    # Footer: public derivation recipe.
    c.hline(212, W - 213, 872, SOFT_LINE, 2)
    c.text_center(W // 2, 892,
                  "DERIVED FROM THE WALLET ADDRESS BY THE PUBLIC RECIPE",
                  18, GREY, weight=1.7)
    c.text_center(W // 2, 920,
                  "KECCAK-256 - C-MAJOR PENTATONIC - 6.5 BEATS",
                  18, GREY, weight=1.7)
    c.text_center(W // 2, 948, "SYMPHONY - RHAPSODY NO. 1", 18, GOLD,
                  weight=1.8)

    return downsample(c)


def write_png(canvas, path):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.buf[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", comp)
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    canvas = render()
    write_png(canvas, os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
