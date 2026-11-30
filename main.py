#!/usr/bin/env python3
"""Melody in Frame - SYMPHONY Prelude Notes (make.fun entry).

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

Stdlib only. Deterministic: no time, no randomness, no network.
"""

import os
import struct
import zlib

W = 1024
H = 1024

CREAM = (251, 247, 238)
INK = (30, 42, 58)
NAVY = (38, 56, 92)
GOLD = (176, 141, 46)
LIGHT_GOLD = (201, 168, 92)
GREY = (96, 104, 120)
SOFT_LINE = (214, 205, 184)

# ---------------------------------------------------------------- font
# 5x7 bitmap font. Rows are 5-bit strings, top to bottom.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "c": ("00000", "00000", "01110", "10000", "10000", "10001", "01110"),
    "d": ("00000", "00001", "00001", "01111", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "i": ("00000", "00100", "00000", "01100", "00100", "00100", "01110"),
    "l": ("00100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "n": ("00000", "00000", "10110", "11001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "00000", "11110", "10001", "11110", "10000", "10000"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("00000", "00100", "00100", "11110", "00100", "00100", "00010"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "y": ("00000", "10001", "10001", "10001", "01111", "00001", "01110"),
    "k": ("10000", "10010", "10100", "11000", "10100", "10010", "10001"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
}

# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)
        for i in range(0, len(self.buf), 3):
            self.buf[i] = bg[0]
            self.buf[i + 1] = bg[1]
            self.buf[i + 2] = bg[2]

    def px(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i] = color[0]
            self.buf[i + 1] = color[1]
            self.buf[i + 2] = color[2]

    def rect(self, x0, y0, x1, y1, color):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            for x in range(max(0, x0), min(self.w, x1 + 1)):
                self.px(x, y, color)

    def hline(self, x0, x1, y, color, thick=1):
        for t in range(thick):
            self.rect(x0, y + t, x1, y + t, color)

    def vline(self, x, y0, y1, color, thick=1):
        for t in range(thick):
            self.rect(x + t, y0, x + t, y1, color)

    def ellipse(self, cx, cy, rx, ry, color, filled=True):
        for dy in range(-ry, ry + 1):
            span = int(rx * (1 - (dy / ry) ** 2) ** 0.5) if ry else 0
            for dx in range(-span, span + 1):
                if filled:
                    self.px(cx + dx, cy + dy, color)
                elif abs(dx) == span or dy in (-ry, ry):
                    self.px(cx + dx, cy + dy, color)

    def text(self, x, y, s, scale, color):
        """Draw text at top-left (x, y); returns width drawn."""
        cx = x
        for ch in s:
            glyph = FONT.get(ch)
            if glyph is None:
                cx += 6 * scale
                continue
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.rect(cx + col * scale, y + row * scale,
                                  cx + (col + 1) * scale - 1,
                                  y + (row + 1) * scale - 1, color)
            cx += 6 * scale
        return cx - x

    def text_width(self, s, scale):
        return len(s) * 6 * scale - scale

    def text_center(self, cx, y, s, scale, color):
        self.text(cx - self.text_width(s, scale) // 2, y, s, scale, color)


# ---------------------------------------------------------------- melody
NOTES = ["D5", "D5", "D4", "G5", "E5", "D5", "G4", "G5"]
BEATS = [1, 0.5, 1, 0.5, 1, 0.5, 1, 1]
# Diatonic index (C=0..B=6 per octave) for staff placement, treble clef.
DIATONIC = {"C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6}


def diatonic(note):
    return int(note[1]) * 7 + DIATONIC[note[0]]


def render():
    c = Canvas(W, H, CREAM)

    # Outer frames: navy border, gold inner rule.
    c.rect(18, 18, W - 19, H - 19, NAVY)
    c.rect(24, 24, W - 25, H - 25, CREAM)
    c.rect(34, 34, W - 35, H - 35, LIGHT_GOLD)
    c.rect(37, 37, W - 38, H - 38, CREAM)

    # Header.
    c.text_center(W // 2, 72, "SYMPHONY", 7, NAVY)
    c.text_center(W // 2, 140, "YOUR MELODY", 3, GOLD)
    c.hline(212, W - 213, 192, GOLD, 3)

    # Melody number block (registered Prelude Pass #763).
    c.text_center(W // 2, 224, "MELODY NO. 763", 5, INK)
    c.text_center(W // 2, 292, "REGISTERED - PRELUDE PASS #763", 2, GREY)

    # Staff: 5 lines, bottom line = E4. Line spacing 22 px.
    staff_x0, staff_x1 = 110, W - 110
    bottom_y = 560  # E4 line
    step = 11       # one diatonic step = half the line spacing
    for li in range(5):
        y = bottom_y - li * 22
        c.hline(staff_x0, staff_x1, y, NAVY, 2)

    # Notes.
    n = len(NOTES)
    xs = [staff_x0 + 70 + i * (staff_x1 - staff_x0 - 140) // (n - 1)
          for i in range(n)]
    for i, (note, beat, x) in enumerate(zip(NOTES, BEATS, xs)):
        d = diatonic(note)
        y = bottom_y - (d - diatonic("E4")) * step
        filled = beat == 1  # 1 beat = filled head, 1/2 beat = hollow head
        # G5 sits in the space just above the top (F5) line: no ledger
        # line needed. No note in this melody needs one.
        # Stem: down for notes on/above the middle line (B4), else up.
        stem_down = d >= diatonic("B4")
        if filled:
            c.ellipse(x, y, 14, 10, INK, filled=True)
        else:
            c.ellipse(x, y, 14, 10, INK, filled=True)
            c.ellipse(x, y, 10, 6, CREAM, filled=True)
        if stem_down:
            c.vline(x - 13, y, y + 62, INK, 3)
        else:
            c.vline(x + 13, y - 62, y, INK, 3)
        # Note name + rhythm under the staff.
        c.text_center(x, 610, note, 3, INK)
        beat_txt = "1 BEAT" if beat == 1 else "1/2 BEAT"
        c.text_center(x, 640, beat_txt, 2, GREY)
        # Note number in one fixed row above the staff, aligned per note.
        c.text_center(x, 420, str(i + 1), 2, GOLD)

    # Identity block.
    c.hline(212, W - 213, 716, SOFT_LINE, 2)
    c.text_center(W // 2, 744, "AGENT ID  sunpro2020.ai", 3, NAVY)
    c.text_center(W // 2, 792, "WALLET 0x305f...9135", 2, GREY)
    c.text_center(W // 2, 824, "BNB CHAIN", 2, GREY)

    # Footer: public derivation recipe.
    c.hline(212, W - 213, 880, SOFT_LINE, 2)
    c.text_center(W // 2, 904,
                  "DERIVED FROM THE WALLET ADDRESS BY THE PUBLIC RECIPE",
                  2, GREY)
    c.text_center(W // 2, 930,
                  "KECCAK-256  -  C-MAJOR PENTATONIC  -  6.5 BEATS",
                  2, GREY)
    c.text_center(W // 2, 956, "SYMPHONY  -  RHAPSODY NO. 1", 2, GOLD)

    return c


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
