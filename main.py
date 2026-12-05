#!/usr/bin/env python3
"""The World Today - Saturday 5 December 2026 in one image.

A newspaper front page drawn from scratch with the Python standard
library only: own PNG reader/writer, own 5x8 bitmap font, hand-drawn
pictograms. Writes one 1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png
(or ./entry.png). No network, fully deterministic.
"""

import os
import struct
import zlib

# ---------------------------------------------------------------- PNG codec

def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def read_png(path):
    """Decode an 8-bit PNG (grey / RGB / palette / RGBA) to (w, h, rgb)."""
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    pos, w, h, depth, ctype, idat = 8, 0, 0, 0, 0, bytearray()
    palette = None
    while pos < len(data):
        ln, kind = struct.unpack(">I4s", data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + ln]
        if kind == b"IHDR":
            w, h, depth, ctype, _, _, _ = struct.unpack(">IIBBBBB", chunk)
        elif kind == b"PLTE":
            palette = [tuple(chunk[i:i + 3]) for i in range(0, len(chunk), 3)]
        elif kind == b"IDAT":
            idat += chunk
        elif kind == b"IEND":
            break
        pos += 12 + ln
    assert depth == 8, "only 8-bit PNG supported"
    nch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    raw = zlib.decompress(bytes(idat))
    stride = w * nch
    px = bytearray(w * h * 3)
    prev = bytearray(stride)
    p = 0
    for y in range(h):
        f = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        for i in range(stride):
            a = line[i - nch] if i >= nch else 0
            b = prev[i]
            c = prev[i - nch] if i >= nch else 0
            if f == 1:
                line[i] = (line[i] + a) & 255
            elif f == 2:
                line[i] = (line[i] + b) & 255
            elif f == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                line[i] = (line[i] + _paeth(a, b, c)) & 255
        prev = line
        for x in range(w):
            if ctype == 0:
                v = line[x]
                px[(y * w + x) * 3:(y * w + x) * 3 + 3] = bytes((v, v, v))
            elif ctype == 2:
                px[(y * w + x) * 3:(y * w + x) * 3 + 3] = line[x * 3:x * 3 + 3]
            elif ctype == 3:
                px[(y * w + x) * 3:(y * w + x) * 3 + 3] = bytes(palette[line[x]])
            elif ctype == 4:
                v = line[x * 2]
                px[(y * w + x) * 3:(y * w + x) * 3 + 3] = bytes((v, v, v))
            else:
                px[(y * w + x) * 3:(y * w + x) * 3 + 3] = line[x * 4:x * 4 + 3]
    return w, h, bytes(px)


def _filter_row(kind, row, prev, bpp):
    out = bytearray(len(row))
    for i, v in enumerate(row):
        a = row[i - bpp] if i >= bpp else 0
        b = prev[i] if prev else 0
        c = prev[i - bpp] if prev and i >= bpp else 0
        if kind == 0:
            out[i] = v
        elif kind == 1:
            out[i] = (v - a) & 255
        elif kind == 2:
            out[i] = (v - b) & 255
        elif kind == 3:
            out[i] = (v - (a + b) // 2) & 255
        else:
            out[i] = (v - _paeth(a, b, c)) & 255
    return bytes(out)


def write_png(path, w, h, rgb):
    """Write RGB bytes as a PNG, picking the smallest filter per row."""
    body = bytearray()
    prev = None
    for y in range(h):
        row = rgb[y * w * 3:(y + 1) * w * 3]
        best = None
        for kind in (0, 1, 2, 3, 4):
            cand = _filter_row(kind, row, prev, 3)
            if best is None or len(zlib.compress(bytes([kind]) + cand, 9)) < best[0]:
                best = (len(zlib.compress(bytes([kind]) + cand, 9)), kind, cand)
        body += bytes([best[1]]) + best[2]
        prev = row
    comp = zlib.compress(bytes(body), 9)

    def chunk(kind, payload):
        c = struct.pack(">I", len(payload)) + kind + payload
        return c + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    open(path, "wb").write(png)


# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, col):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(col)

    def rect(self, x, y, w, h, col):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:(yy * self.w + x1) * 3] = bytes(col) * (x1 - x0)

    def line_h(self, x, y, w, col, t=1):
        for k in range(t):
            self.rect(x, y + k, w, 1, col)

    def line_v(self, x, y, h, col, t=1):
        for k in range(t):
            self.rect(x + k, y, 1, h, col)

    def blit(self, img, iw, ih, dx, dy, dw, dh, y_off=0):
        """Cover-crop img (RGB bytes) into the dx,dy,dw,dh box."""
        s = max(dw / iw, dh / ih)
        sw, sh = int(iw * s + 0.5), int(ih * s + 0.5)
        ox = (dw - sw) // 2
        oy = (dh - sh) // 2 + y_off
        for yy in range(dh):
            sy = int((yy - oy) / s)
            if sy < 0 or sy >= ih:
                continue
            for xx in range(dw):
                sx = int((xx - ox) / s)
                if 0 <= sx < iw:
                    i = (sy * iw + sx) * 3
                    self.set(dx + xx, dy + yy, img[i:i + 3])

    def bytes(self):
        return bytes(self.px)


# ---------------------------------------------------------------- bitmap font
# 5 wide x 8 tall. Capitals and digits use rows 0-6; lowercase x-height
# rows 2-6 (baseline row 6); descenders (g, j, p, q, y) reach row 7.
# Each glyph is 8 rows of 5 characters; '#' is ink, '.' is blank.
# p: stem + low bowl; g: a-shaped bowl + left-hooking tail (never a 9);
# y: fork + left-hooking tail (never a Y).

FONT = {}
for _ch, _rows in {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#", "....."),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####.", "....."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####", "....."),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####.", "....."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####", "....."),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#....", "....."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###.", "....."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#", "....."),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###.", "....."),
    "J": ("..###", "....#", "....#", "....#", "....#", "#...#", ".###.", "....."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#", "....."),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####", "....."),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#", "....."),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#", "....."),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###.", "....."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#....", "....."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#", "....."),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#", "....."),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####.", "....."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "....."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###.", "....."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#..", "....."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#", "....."),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#", "....."),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#..", "....."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####", "....."),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###.", "....."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###.", "....."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####", "....."),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####.", "....."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#.", "....."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###.", "....."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###.", "....."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#..", "....."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###.", "....."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###.", "....."),
}.items():
    FONT[_ch] = _rows

for _ch, _rows in {
    "a": (".....", ".....", ".###.", "....#", ".####", "#...#", ".###.", "....."),
    "b": ("#....", "#....", "#.###", "#...#", "#...#", "#...#", "#.###", "....."),
    "c": (".....", ".....", ".###.", "#....", "#....", "#....", ".###.", "....."),
    "d": ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".###.", "....."),
    "e": (".....", ".....", ".###.", "#...#", "#####", "#....", ".###.", "....."),
    "f": ("..##.", ".#...", "####.", ".#...", ".#...", ".#...", ".#...", "....."),
    "g": (".....", ".....", ".###.", "#...#", "#...#", ".####", "....#", ".###."),
    "h": ("#....", "#....", "#.###", "#...#", "#...#", "#...#", "#...#", "....."),
    "i": ("..#..", ".....", "..#..", "..#..", "..#..", "..#..", "..#..", "....."),
    "j": ("..#..", ".....", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "k": ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "....."),
    "l": (".#...", ".#...", ".#...", ".#...", ".#...", ".#...", ".#...", "....."),
    "m": (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#", "....."),
    "n": (".....", ".....", "#.###", "#...#", "#...#", "#...#", "#...#", "....."),
    "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###.", "....."),
    "p": (".....", ".....", "#....", "#.###", "#...#", "#.###", "#....", "#...."),
    "q": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###.", "....#"),
    "r": (".....", ".....", "#.##.", "#.#.#", "#....", "#....", "#....", "....."),
    "s": (".....", ".....", ".####", "#....", ".###.", "....#", "####.", "....."),
    "t": ("..#..", "..#..", ".###.", "..#..", "..#..", "..#..", "..##.", "....."),
    "u": (".....", ".....", "#...#", "#...#", "#...#", "#...#", ".###.", "....."),
    "v": (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#..", "....."),
    "w": (".....", ".....", "#...#", "#...#", "#...#", "#.#.#", ".#.#.", "....."),
    "x": (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "....."),
    "y": (".....", ".....", "#...#", "#...#", ".#.#.", "..#..", "..#..", ".#..."),
    "z": (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####", "....."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".....", "..#..", "....."),
    ",": (".....", ".....", ".....", ".....", ".....", ".....", "..#..", ".#..."),
    ":": (".....", ".....", "..#..", ".....", ".....", "..#..", ".....", "....."),
    ";": (".....", ".....", "..#..", ".....", ".....", "..#..", "..#..", ".#..."),
    "'": ("..#..", "..#..", ".....", ".....", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    "\u2014": (".....", ".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "/": ("....#", "...#.", "...#.", "..#..", "..#..", ".#...", "#....", "....."),
    "(": ("...#.", "..#..", "..#..", "..#..", "..#..", "..#..", "...#.", "....."),
    ")": (".#...", "..#..", "..#..", "..#..", "..#..", "..#..", ".#...", "....."),
    "%": ("#...#", "#..#.", "..#..", ".#...", "..#..", ".#..#", "#...#", "....."),
    "$": ("..#..", ".####", "#.#.#", ".###.", "..#.#", "####.", "..#..", "....."),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#", "....."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#..", "....."),
    "?": (".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#..", "....."),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", ".....", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", ".....", "....."),
    "\u00b7": (".....", ".....", ".....", ".....", "..#..", ".....", ".....", "....."),
}.items():
    FONT[_ch] = _rows

ADV = 6  # glyph advance in font units (5 px glyph + 1 px gap)


def text_w(s, scale):
    return len(s) * ADV * scale - scale


def draw_text(cv, x, y, s, scale, col):
    cx = x
    for ch in s:
        rows = FONT.get(ch)
        if rows:
            for ry in range(8):
                bits = rows[ry]
                for rx in range(5):
                    if bits[rx] == "#":
                        cv.rect(cx + rx * scale, y + ry * scale, scale, scale, col)
        cx += ADV * scale
    return cx


def wrap(s, max_w, scale):
    """Greedy word wrap; returns list of lines fitting max_w pixels."""
    lines, cur = [], ""
    for word in s.split(" "):
        trial = word if not cur else cur + " " + word
        if text_w(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_lines(cv, x, y, lines, scale, col, leading=None):
    if leading is None:
        leading = 9 * scale
    for ln in lines:
        draw_text(cv, x, y, ln, scale, col)
        y += leading
    return y


# ---------------------------------------------------------------- pictograms

PAPER = (247, 243, 232)
INK = (17, 17, 17)
RED = (178, 34, 34)
GREY = (96, 93, 88)
GOLD = (198, 158, 40)
SLATE = (47, 72, 102)
WHITE = (255, 255, 255)


def disc(cv, cx, cy, r, col):
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                cv.set(xx, yy, col)


def ring(cv, cx, cy, r, col, t=3):
    for yy in range(cy - r - t, cy + r + t + 1):
        for xx in range(cx - r - t, cx + r + t + 1):
            d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
            if r - t / 2 <= d <= r + t / 2:
                cv.set(xx, yy, col)


def tri(cv, x, y, w, h, col):
    # filled triangle pointing down, apex at bottom centre
    for k in range(h):
        span = int(w * (k + 1) / h)
        cv.rect(x + (w - span) // 2, y + k, span, 1, col)


def outline_rect(cv, x, y, w, h, col, t=2):
    cv.rect(x, y, w, t, col)
    cv.rect(x, y + h - t, w, t, col)
    cv.rect(x, y, t, h, col)
    cv.rect(x + w - t, y, t, h, col)


def pic_bars(cv, x, y):
    # prison bars
    for i in range(5):
        cv.line_v(x + 6 + i * 12, y + 4, 56, INK, 4)
    cv.line_h(x + 2, y + 4, 60, INK, 4)
    cv.line_h(x + 2, y + 56, 60, INK, 4)


def pic_coin(cv, x, y):
    disc(cv, x + 32, y + 32, 28, GOLD)
    ring(cv, x + 32, y + 32, 24, INK, 2)
    draw_text(cv, x + 21, y + 17, "B", 5, INK)


def pic_plane(cv, x, y):
    # small plane in flight + falling leaflets
    cv.line_h(x + 8, y + 26, 40, SLATE, 4)          # fuselage
    cv.line_h(x + 30, y + 16, 4, SLATE, 22)         # wing
    cv.line_h(x + 44, y + 20, 4, SLATE, 12)         # tail fin
    disc(cv, x + 48, y + 28, 3, SLATE)              # nose
    for i, (lx, ly) in enumerate(((14, 44), (28, 50), (42, 44))):
        cv.rect(x + lx, y + ly, 8, 10, PAPER)
        outline_rect(cv, x + lx, y + ly, 8, 10, INK, 1)
        cv.line_h(x + lx + 2, y + ly + 3, 4, INK, 1)
        cv.line_h(x + lx + 2, y + ly + 6, 4, INK, 1)


def pic_scales(cv, x, y):
    # scales of justice
    cv.line_v(x + 31, y + 8, 44, INK, 3)
    cv.line_h(x + 10, y + 12, 44, INK, 3)
    cv.line_h(x + 26, y + 52, 10, INK, 3)
    tri(cv, x + 4, y + 16, 18, 12, INK)
    tri(cv, x + 42, y + 16, 18, 12, INK)
    cv.line_h(x + 4, y + 28, 18, INK, 3)
    cv.line_h(x + 42, y + 28, 18, INK, 3)


def pic_note(cv, x, y):
    # quaver: note head + stem + flag
    disc(cv, x + 24, y + 44, 8, INK)
    cv.line_v(x + 30, y + 10, 36, INK, 3)
    cv.line_h(x + 30, y + 10, 16, INK, 3)
    cv.line_h(x + 30, y + 14, 16, INK, 3)
    disc(cv, x + 46, y + 50, 5, RED)


def pic_chip(cv, x, y):
    outline_rect(cv, x + 12, y + 12, 40, 40, SLATE, 3)
    outline_rect(cv, x + 22, y + 22, 20, 20, SLATE, 2)
    for i in range(4):
        cv.line_v(x + 18 + i * 8, y + 4, 8, SLATE, 2)
        cv.line_v(x + 18 + i * 8, y + 52, 8, SLATE, 2)
        cv.line_h(x + 4, y + 18 + i * 8, 8, SLATE, 2)
        cv.line_h(x + 52, y + 18 + i * 8, 8, SLATE, 2)
    draw_text(cv, x + 26, y + 26, "AI", 2, RED)


# ---------------------------------------------------------------- content

MASTHEAD = "THE WORLD TODAY"
DATE_BAND = "SATURDAY, 5 DECEMBER 2026"
KICKER = "STRAIT OF HORMUZ"
HEADLINE = ["JET DOWN IN", "THE GULF"]
DECK = ("An F-16 goes down in the Strait; a drone boat "
        "fishes its pilot from the sea.")
STATS = [
    ("2ND", ["rescue", "in war"]),
    ("9 MO", ["of war", "since Feb"]),
    ("1", ["pilot", "rescued"]),
]
STANDFIRST = ("The Pentagon suspects an Iranian missile. Trump says "
              "the pilot is 'in great shape'.")

TILES = [
    ("BOLTON JAILED",
     "Trump's ex-adviser gets 6 months in prison and a $2.25m fine "
     "for keeping classified notes.", pic_bars),
    ("BITCOIN UNDER $50,000",
     "The coin falls below $50,000 for the first time since 2024 as "
     "AI encryption fears rout crypto.", pic_coin),
    ("LEAFLETS OVER HAVANA",
     "A mystery plane drops freedom leaflets on Havana, dog aboard; "
     "Cuba scrambles a jet in reply.", pic_plane),
    ("FIRING SQUAD CLEARED",
     "The Supreme Court will not stop the first US Army execution "
     "in 65 years, due on Saturday.", pic_scales),
    ("HOLIDAY PARDONED",
     "Trump posthumously pardons jazz legend Billie Holiday, 80 "
     "years after her drug conviction.", pic_note),
    ("HUANG: 'I DON'T RECALL'",
     "The transcript of Nvidia chief Jensen Huang's closed-door "
     "testimony is released to Congress.", pic_chip),
]

TICKER = ("Nvidia shares tumble on AI fears \u00b7 Second judge blocks "
          "Trump's giant arch \u00b7 Beirut: 3 soldiers hurt in grenade "
          "attack \u00b7 Gukesh-Sindarov Game 9 drawn")
FOOTER = "Sources: BBC \u00b7 Reuters \u00b7 WSJ \u00b7 CNN \u00b7 Al Jazeera \u00b7 Guardian"
FOOTER2 = ("Hero image is an AI illustration. "
           "All stories first reported on 5 December 2026.")


# ---------------------------------------------------------------- layout

def build():
    W, H = 1024, 1024
    cv = Canvas(W, H, PAPER)
    M = 28
    CW = W - 2 * M  # 968

    # masthead
    mw = text_w(MASTHEAD, 8)
    draw_text(cv, (W - mw) // 2, 28, MASTHEAD, 8, INK)
    cv.line_h(M, 100, CW, INK, 3)

    # red date band
    cv.rect(M, 108, CW, 36, RED)
    dw = text_w(DATE_BAND, 2)
    draw_text(cv, (W - dw) // 2, 118, DATE_BAND, 2, WHITE)

    # hero picture + caption
    hw, hh, hero = read_png(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hero.png"))
    cv.blit(hero, hw, hh, M, 156, 600, 296, y_off=30)
    outline_rect(cv, M, 156, 600, 296, INK, 2)
    draw_text(cv, M, 458, "An F-16 over the Gulf. Illustration: AI-generated.", 1, GREY)

    # hero right column
    hx = M + 600 + 20  # 648
    hw2 = W - M - hx   # 348
    draw_text(cv, hx, 156, KICKER, 2, RED)
    y = 178
    for ln in HEADLINE:
        draw_text(cv, hx, y, ln, 5, INK)
        y += 45
    cv.line_h(hx, y + 2, hw2, INK, 2)
    y = draw_lines(cv, hx, y + 12, wrap(DECK, hw2, 2), 2, INK)
    # stats row: value scale 3, two short label lines (fit 116 px cols)
    sy = y + 10
    for i, (val, labs) in enumerate(STATS):
        sx = hx + i * (hw2 // 3)
        draw_text(cv, sx, sy, val, 3, RED)
        draw_lines(cv, sx, sy + 28, labs, 2, INK, leading=18)
    y = sy + 28 + 2 * 18
    y = draw_lines(cv, hx, y + 8, wrap(STANDFIRST, hw2, 2), 2, INK)

    # divider
    cv.line_h(M, 486, CW, INK, 3)

    # tiles: 3 cols x 2 rows
    tw, th = 306, 186
    gapx, gapy = 25, 16
    ty0 = 502
    for idx, (head, body, pic) in enumerate(TILES):
        col, row = idx % 3, idx // 3
        tx = M + col * (tw + gapx)
        ty = ty0 + row * (th + gapy)
        draw_text(cv, tx, ty, head, 2, INK)
        pic(cv, tx, ty + 30)
        blines = wrap(body, tw - 76, 2)
        draw_lines(cv, tx + 76, ty + 30, blines, 2, INK)
        cv.line_h(tx, ty + th - 12, tw, GREY, 1)

    # ticker band
    cv.rect(M, 904, CW, 52, INK)
    tlines = wrap(TICKER, CW - 24, 2)
    draw_lines(cv, M + 12, 912, tlines, 2, WHITE, leading=18)

    # footer
    fw = text_w(FOOTER, 2)
    draw_text(cv, (W - fw) // 2, 968, FOOTER, 2, INK)
    fw2 = text_w(FOOTER2, 1)
    draw_text(cv, (W - fw2) // 2, 992, FOOTER2, 1, GREY)
    return cv


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", ".")
    os.makedirs(outdir, exist_ok=True)
    cv = build()
    write_png(os.path.join(outdir, "entry.png"), 1024, 1024, cv.bytes())


if __name__ == "__main__":
    main()
