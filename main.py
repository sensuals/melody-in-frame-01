#!/usr/bin/env python3
"""Melody in Frame - Show Your SYMPHONY Prelude Notes.

Renders Apip's personal 8-note SYMPHONY Prelude melody as a clean
notation-staff card: staff, notes placed by pitch, horizontal spacing
proportional to rhythm, Melody No. 358 large in the header, note names
under each note, one line of text to the judge.

Pure Python stdlib (zlib + struct). No network, no files read, no
external fonts: text is drawn from an embedded 5x7 bitmap font and
every shape is drawn procedurally. Deterministic output.

Writes $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png),
1024x1024, well under the 1 MiB gate.
"""

import os
import struct
import zlib

W, H = 1024, 1024

# --- palette ---------------------------------------------------------------
PAPER = (253, 251, 243)   # warm off-white, high contrast, no glare
INK = (23, 21, 15)        # near-black for staff, notes, main text
NAVY = (31, 42, 68)       # deep navy for the header label
GOLD = (166, 124, 0)      # muted gold for rules / accents
MUTED = (90, 86, 74)      # warm grey for secondary text

# --- melody (verified live: passOf wallet 0x8F06...daD6 = 358) --------------
# Notes: C4 G4 D4 C5 G4 E4 E4 C5 ; beats: 1 1 0.5 1 0.5 1 0.5 0.5
NOTES = [
    ("C4", 1.0), ("G4", 1.0), ("D4", 0.5), ("C5", 1.0),
    ("G4", 0.5), ("E4", 1.0), ("E4", 0.5), ("C5", 0.5),
]
MELODY_NO = 358

# Diatonic steps above E4 (bottom staff line = step 0). One step = half a
# staff-line gap. C4 sits one ledger line below the staff.
STEP = {"C4": -2, "D4": -1, "E4": 0, "G4": 2, "C5": 5}


# --- 5x7 bitmap font (A-Z, 0-9, . , - / space) -----------------------------
def _g(*rows):
    return rows


FONT = {
    "A": _g(".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": _g("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": _g(".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": _g("###..", "#..#.", "#...#", "#...#", "#...#", "#..#.", "###.."),
    "E": _g("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": _g("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": _g(".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": _g("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": _g("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": _g("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": _g("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": _g("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": _g("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": _g("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": _g(".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": _g("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": _g(".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": _g("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": _g(".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": _g("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": _g("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": _g("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": _g("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": _g("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": _g("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": _g("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": _g(".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": _g("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": _g(".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": _g("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": _g("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": _g("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": _g(".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": _g("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    "8": _g(".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": _g(".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ".": _g(".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": _g(".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    "-": _g(".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "/": _g("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    " ": _g(".....", ".....", ".....", ".....", ".....", ".....", "....."),
}


# --- canvas -----------------------------------------------------------------
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(max(0, y0), min(self.h, y1)):
            i = (y * self.w + max(0, x0)) * 3
            for x in range(max(0, x0), min(self.w, x1)):
                self.px[i:i + 3] = bytes(c)
                i += 3

    def hline(self, x0, x1, y, c, t=1):
        self.rect(x0, y - t // 2, x1, y - t // 2 + t, c)

    def disc(self, cx, cy, r, c):
        for y in range(cy - r, cy + r + 1):
            dx = int((r * r - (y - cy) ** 2) ** 0.5) if abs(y - cy) <= r else -1
            if dx < 0:
                continue
            for x in range(cx - dx, cx + dx + 1):
                self.set(x, y, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for y in range(cy - ry, cy + ry + 1):
            t = 1.0 - ((y - cy) / ry) ** 2
            if t < 0:
                continue
            dx = int(rx * (t ** 0.5))
            for x in range(cx - dx, cx + dx + 1):
                self.set(x, y, c)

    def ellipse_ring(self, cx, cy, rx, ry, c, t):
        """Outline ellipse: filled outer, paper inner."""
        self.ellipse(cx, cy, rx, ry, c)
        self.ellipse(cx, cy, max(1, rx - t), max(1, ry - t), PAPER)
    def thick_line(self, x0, y0, x1, y1, c, t):
        """Line as a chain of discs (round caps and joints)."""
        steps = max(abs(x1 - x0), abs(y1 - y0), 1) * 2
        r = t // 2
        for i in range(steps + 1):
            x = round(x0 + (x1 - x0) * i / steps)
            y = round(y0 + (y1 - y0) * i / steps)
            self.disc(x, y, r, c)

    def polyline(self, pts, c, t):
        for a, b in zip(pts, pts[1:]):
            self.thick_line(a[0], a[1], b[0], b[1], c, t)

    def text(self, s, x, y, scale, c, tracking=1):
        """Draw string with top-left at (x, y). Returns width drawn."""
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT[" "])
            for row_i, row in enumerate(glyph):
                for col_i, bit in enumerate(row):
                    if bit == "#":
                        self.rect(cx + col_i * scale, y + row_i * scale,
                                  cx + (col_i + 1) * scale,
                                  y + (row_i + 1) * scale, c)
            cx += (5 + tracking) * scale
        return cx - x - tracking * scale

    def text_width(self, s, scale, tracking=1):
        return len(s) * (5 + tracking) * scale - tracking * scale

    def text_centered(self, s, y, scale, c, tracking=1, cx=W // 2):
        w = self.text_width(s, scale, tracking)
        self.text(s, cx - w // 2, y, scale, c, tracking)


# --- treble clef (stylised, drawn from a stroked path) -----------------------
def draw_clef(cv, cx, g_line_y):
    """A treble clef: ring around the G line, a near-straight sweep
    through it, a small hook on top and a loop with a tail below."""
    # main sweep: gentle S-curve from above the staff to below it
    pts = [
        (cx + 2, g_line_y - 148), (cx - 2, g_line_y - 110),
        (cx + 2, g_line_y - 70), (cx + 2, g_line_y - 30),
        (cx, g_line_y + 10), (cx - 2, g_line_y + 50),
        (cx - 6, g_line_y + 82), (cx - 10, g_line_y + 100),
    ]
    cv.polyline(pts, INK, 7)
    # top hook: small curl to the left at the top of the sweep
    cv.polyline([(cx + 2, g_line_y - 148), (cx - 14, g_line_y - 144),
                 (cx - 18, g_line_y - 130), (cx - 8, g_line_y - 120)],
                INK, 6)
    # spiral ring around the G line
    cv.ellipse_ring(cx, g_line_y, 21, 36, INK, 7)
    # bottom loop + tail flicking up-right
    cv.ellipse_ring(cx - 4, g_line_y + 98, 13, 17, INK, 6)
    cv.polyline([(cx + 8, g_line_y + 108), (cx + 18, g_line_y + 96),
                 (cx + 16, g_line_y + 82)], INK, 6)


# --- notes --------------------------------------------------------------------
def draw_note(cv, cx, cy, beats, stem_down):
    """Filled notehead + stem; eighth notes (0.5 beat) get a flag."""
    cv.ellipse(cx, cy, 19, 13, INK)
    stem_len = 102
    if stem_down:
        sx = cx - 17
        cv.rect(sx, cy, sx + 5, cy + stem_len, INK)
        if beats == 0.5:
            # flag curving right from the bottom of the stem
            pts = [(sx + 5, cy + stem_len), (sx + 30, cy + stem_len - 8),
                   (sx + 38, cy + stem_len - 30), (sx + 30, cy + stem_len - 52)]
            cv.polyline(pts, INK, 5)
    else:
        sx = cx + 14
        cv.rect(sx, cy - stem_len, sx + 5, cy, INK)
        if beats == 0.5:
            # flag curving right from the top of the stem
            pts = [(sx, cy - stem_len), (sx + 26, cy - stem_len + 8),
                   (sx + 34, cy - stem_len + 30), (sx + 26, cy - stem_len + 52)]
            cv.polyline(pts, INK, 5)


# --- PNG encoding (stdlib only) ----------------------------------------------
def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def write_png(cv, path):
    w, h = cv.w, cv.h
    raw = bytearray()
    prev = bytearray(w * 3)
    for y in range(h):
        row = cv.px[y * w * 3:(y + 1) * w * 3]
        filt = bytearray(w * 3)
        for x in range(w * 3):
            a = row[x - 3] if x >= 3 else 0
            b = prev[x]
            c = prev[x - 3] if x >= 3 else 0
            filt[x] = (row[x] - _paeth(a, b, c)) & 0xFF
        raw.append(4)  # Paeth filter
        raw.extend(filt)
        prev = row
    data = zlib.compress(bytes(raw), 9)

    def chunk(tag, payload):
        out = struct.pack(">I", len(payload)) + tag + payload
        return out + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", data)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# --- composition ---------------------------------------------------------------
def main():
    cv = Canvas(W, H, PAPER)

    # double frame
    cv.rect(24, 24, W - 24, 28, INK)
    cv.rect(24, H - 28, W - 24, H - 24, INK)
    cv.rect(24, 24, 28, H - 24, INK)
    cv.rect(W - 28, 24, W - 24, H - 24, INK)
    cv.rect(38, 38, W - 38, 40, GOLD)
    cv.rect(38, H - 40, W - 38, H - 38, GOLD)
    cv.rect(38, 38, 40, H - 38, GOLD)
    cv.rect(W - 40, 38, W - 38, H - 38, GOLD)

    # header
    cv.text_centered("YOUR MELODY", 118, 4, NAVY, tracking=2)
    cv.rect(W // 2 - 80, 168, W // 2 + 80, 172, GOLD)
    cv.text_centered("MELODY NO. %d" % MELODY_NO, 190, 9, INK, tracking=1)
    cv.text_centered("APIP.AI - SYMPHONY PRELUDE", 272, 4, MUTED, tracking=1)
    cv.hline(140, W - 140, 330, GOLD, 2)

    # staff: 5 lines, 36 px apart; bottom line E4 = step 0
    staff_top = 420
    gap = 36
    step_px = gap // 2
    bottom_line = staff_top + 4 * gap  # 564, E4
    for i in range(5):
        y = staff_top + i * gap
        cv.hline(96, W - 96, y, INK, 3)

    draw_clef(cv, 138, bottom_line - 2 * gap)  # G line = 2nd from bottom

    # notes: horizontal spacing proportional to rhythm (total 6 beats)
    x0, x1 = 210, 950
    unit = (x1 - x0) / 6.0
    cum = 0.0
    note_x = []
    for name, beats in NOTES:
        cx = int(round(x0 + (cum + beats / 2.0) * unit))
        note_x.append(cx)
        cy = bottom_line - STEP[name] * step_px
        if name == "C4":  # ledger line through middle C
            cv.hline(cx - 30, cx + 30, cy, INK, 3)
        draw_note(cv, cx, cy, beats, stem_down=(STEP[name] >= 4))
        cum += beats

    # note names + beat values under each note
    for (name, beats), cx in zip(NOTES, note_x):
        w = cv.text_width(name, 3)
        cv.text(name, cx - w // 2, 640, 3, INK)
        beat = "1" if beats == 1.0 else "1/2"
        w2 = cv.text_width(beat, 2)
        cv.text(beat, cx - w2 // 2, 676, 2, MUTED)

    # footer: one line to the judge + rhythm legend
    cv.hline(140, W - 140, 770, GOLD, 2)
    cv.text_centered("YOUR MELODY - 8 NOTES, PRELUDE PASS NO. 358",
                     802, 3, NAVY, tracking=1)
    cv.text_centered("SPACING SHOWS RHYTHM - WIDE GAP IS 1 BEAT, "
                     "NARROW GAP IS 1/2 BEAT", 856, 2, MUTED, tracking=1)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(cv, path)
    print("wrote %s (%d bytes)" % (path, size))


if __name__ == "__main__":
    main()
