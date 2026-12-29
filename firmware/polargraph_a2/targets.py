"""Rebuild zero-dependency reference centre-line SVGs and GRBL-servo plot jobs.

Focused on white technical/construction lettering and fine blueprint drawings
(matching Lampetie No. 20 / Weneckie Luki TT31 style on dark navy A2 paper),
with blank corner-tick frames reserved for glued QR stickers.
"""
import math
from pathlib import Path

from plot import CENTRE, WIDTH, HEIGHT, BLEED, GRID, Stroke, compile_job, read_svg
from calibrate import MARKS, PAIRS

HERE = Path(__file__).parent

# Clean single-stroke ISO-style drafting alphabet (X=0..4, Y=0..6 in sixths of cap height).
GLYPHS = {
    "A": "06 20 46/14 34",
    "B": "06 00 30 41 42 33 03/33 44 45 36 06",
    "C": "41 30 10 01 05 16 36 45",
    "D": "06 00 20 42 44 26 06",
    "E": "40 00 06 46/03 33",
    "F": "40 00 06/03 33",
    "G": "41 30 10 01 05 16 36 45 43 23",
    "H": "00 06/40 46/03 43",
    "I": "10 30/20 26/16 36",
    "J": "40 45 36 16 05",
    "K": "00 06/40 03 46",
    "L": "00 06 46",
    "M": "06 00 23 40 46",
    "N": "06 00 46 40",
    "O": "10 30 41 45 36 16 05 01 10",
    "P": "06 00 30 41 42 33 03",
    "Q": "10 30 41 45 36 16 05 01 10/24 46",
    "R": "06 00 30 41 42 33 03/23 46",
    "S": "41 30 10 01 02 13 33 44 45 36 16 05",
    "T": "00 40/20 26",
    "U": "00 05 16 36 45 40",
    "V": "00 26 40",
    "W": "00 16 23 36 40",
    "X": "00 46/40 06",
    "Y": "00 23 40/23 26",
    "Z": "00 40 06 46",
    "0": "10 30 41 45 36 16 05 01 10/05 41",
    "1": "11 20 26/16 36",
    "2": "01 10 30 41 42 06 46",
    "3": "01 10 30 41 42 33 23/33 44 45 36 16 05",
    "4": "36 30 04 44",
    "5": "40 00 03 33 44 45 36 16 05",
    "6": "30 10 01 05 16 36 45 44 33 03",
    "7": "00 40 16",
    "8": "13 02 01 10 30 41 42 33 13 04 05 16 36 45 44 33",
    "9": "43 13 02 01 10 30 41 45 36 16",
    "-": "03 43",
    "/": "06 40",
    ".": "25 26",
    "·": "23 24",
    ":": "22 23/25 26",
    "×": "02 45/42 05",
    "Ø": "11 31 42 44 35 15 04 02 11/06 40",
    "(": "30 12 14 36",
    ")": "10 32 34 16",
}


def text_strokes(x, y, height, label, tracking=1.00):
    """Emit crisp single-stroke drafting lettering at cap height (mm)."""
    for i, char in enumerate(label.upper()):
        if char == " ":
            continue
        glyph = GLYPHS[char]
        for path in glyph.split("/"):
            yield [
                (x + height * (i * tracking + int(pt[0]) / 6.0), y + height * (int(pt[1]) / 6.0))
                for pt in path.split()
            ]


def rectangle(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]


def circle(cx, cy, r, steps=48):
    return [(cx + r * math.cos(i * math.tau / steps), cy + r * math.sin(i * math.tau / steps)) for i in range(steps + 1)]


def arrow_dim(x1, y1, x2, y2, head=2.4):
    """Horizontal or vertical technical dimension line with crisp 18-deg arrowheads & witness ticks."""
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    # Witness ticks
    yield [(x1 - nx * 2.0, y1 - ny * 2.0), (x1 + nx * 2.0, y1 + ny * 2.0)]
    yield [(x2 - nx * 2.0, y2 - ny * 2.0), (x2 + nx * 2.0, y2 + ny * 2.0)]
    # Main line
    yield [(x1, y1), (x2, y2)]
    # Arrowheads at both ends
    w = head * 0.34
    yield [(x1 + ux * head + nx * w, y1 + uy * head + ny * w), (x1, y1),
           (x1 + ux * head - nx * w, y1 + uy * head - ny * w)]
    yield [(x2 - ux * head + nx * w, y2 - uy * head + ny * w), (x2, y2),
           (x2 - ux * head - nx * w, y2 - uy * head - ny * w)]


def glue_qr_frame(x, y, size=34.0, tick=5.0):
    """Blank square with corner registration L-ticks where a printed QR label will be glued."""
    yield [(x, y + tick), (x, y), (x + tick, y)]
    yield [(x + size - tick, y), (x + size, y), (x + size, y + tick)]
    yield [(x + size, y + size - tick), (x + size, y + size), (x + size - tick, y + size)]
    yield [(x + tick, y + size), (x, y + size), (x, y + size - tick)]
    yield from text_strokes(x + 6.5, y + size / 2 - 1.4, 2.4, "GLUE QR")


def lamp_detail_coupon(x, y):
    """110 × 68 mm white-ink construction lettering & technical blueprint test block.

    Tests all real features from the Lampetie No. 20 guide without drawing QR dots:
      - Cap heights 4.2 / 3.0 / 2.4 / 1.8 mm single-stroke drafting lettering
      - Circled step callouts (1, 2, 3) for circle-to-text alignment
      - Dimension line with witness ticks & sharp arrowheads (backlash test)
      - 45-deg mechanical cutaway hatching at 0.6 / 0.8 / 1.1 mm pitch
      - Concentric lamp-collar arcs & organic shade-net polygon cells
      - Blank corner-tick box reserved for glued QR sticker
    """
    yield rectangle(x, y, 110, 68)
    yield [(x, y + 11), (x + 110, y + 11)]
    yield [(x + 68, y + 11), (x + 68, y + 68)]

    # Header technical title bar
    yield from text_strokes(x + 3.5, y + 3.2, 4.0, "LAMPETIE NO. 20 / LMP-020")

    # Left panel: multi-scale white technical lettering + circled callouts + dimension arrows
    yield from text_strokes(x + 3.5, y + 14.5, 3.0, "SHADE Ø300 MM")
    yield from text_strokes(x + 3.5, y + 20.0, 2.4, "41 NETS · 760 PANES")
    yield from text_strokes(x + 3.5, y + 25.0, 1.8, "2.5 MM HEX KEY / REV A")

    # Three circled callout numbers (1, 2, 3)
    for idx, digit in enumerate(("1", "2", "3")):
        cx = x + 8.5 + idx * 11.0
        cy = y + 34.0
        yield circle(cx, cy, 3.2, 32)
        yield from text_strokes(cx - 0.9, cy - 1.3, 2.6, digit)

    # Dimension line test (backlash & arrowhead sharpness)
    yield from arrow_dim(x + 3.5, y + 43.0, x + 63.5, y + 43.0)
    yield from text_strokes(x + 21.0, y + 45.0, 2.0, "60.0 MM")

    # Lamp cutaway box: concentric hub rings + 45-deg cross-section hatching (0.6 / 0.8 / 1.1 mm)
    yield rectangle(x + 3.5, y + 50.0, 60.0, 14.5)
    for r in (2.8, 4.4, 6.0):
        yield circle(x + 13.0, y + 57.2, r, 40)
    # Tight 45-deg hatch bands (mirrors "TAKING THE CAGE APART" cutaway)
    for band_idx, pitch in enumerate((0.6, 0.8, 1.1)):
        bx0 = x + 23.0 + band_idx * 13.0
        for i in range(6):
            hx = bx0 + i * pitch * 1.414
            yield [(hx, y + 51.5), (hx + 4.5, y + 63.0)]

    # Right panel: blank glued-QR alignment frame + stylized lamp net cells below
    yield from glue_qr_frame(x + 72.0, y + 14.5, size=34.0)
    # Stylized hexagonal lamp-net tessellation cells (tests sharp polygon corners)
    for col in range(3):
        cx = x + 78.5 + col * 10.5
        cy = y + 58.0 + (2.5 if col % 2 else -1.5)
        yield [(cx + 4.8 * math.cos(k * math.tau / 6), cy + 4.8 * math.sin(k * math.tau / 6)) for k in range(7)]


def detail_sheet():
    """Full A2 white-ink technical blueprint acceptance sheet (5 zones + edge frame + title block)."""
    # Full A2 outer frame (2 mm inside edges) + inner rule
    yield rectangle(2, 2, WIDTH - 4, HEIGHT - 4)
    # Place 5 identical blueprint coupons: centre + all 4 A2 corners so corner drift cannot hide.
    positions = [
        (8, 8),                       # Top-left A2 corner
        (WIDTH - 118, 8),             # Top-right A2 corner
        (CENTRE[0] - 55, CENTRE[1] - 34),  # Sheet centre
        (8, HEIGHT - 76),             # Bottom-left A2 corner
        (WIDTH - 118, HEIGHT - 76),   # Bottom-right A2 corner
    ]
    for px, py in positions:
        yield from lamp_detail_coupon(px, py)
    # Central architectural title block along bottom edge
    tx, ty = 152, HEIGHT - 34
    yield rectangle(tx, ty, 290, 26)
    yield [(tx, ty + 13), (tx + 290, ty + 13)]
    yield [(tx + 195, ty), (tx + 195, ty + 26)]
    yield from text_strokes(tx + 6, ty + 4.0, 4.2, "POLARGRAPH A2 / WHITE INK CHECK")
    yield from text_strokes(tx + 6, ty + 17.5, 3.0, "594 × 420 MM  17HM15-0904S  TMC2209")
    yield from text_strokes(tx + 202, ty + 4.2, 3.6, "LMP-020")
    yield from text_strokes(tx + 202, ty + 17.5, 3.0, "SH 1/1")


def crosses():
    yield rectangle(0, 0, WIDTH, HEIGHT)
    for x, y in GRID:
        yield [(max(x - 4, 0), y), (min(WIDTH, x + 4), y)]
        yield [(x, max(y - 4, 0)), (x, min(HEIGHT, y + 4))]
    yield rectangle(247, 160, 100, 100)
    # Nine numbered marks for calibrate.py: measure cross centre to cross centre with a steel rule.
    for n, (x, y) in MARKS.items():
        yield [(x - 5, y), (x + 5, y)]
        yield [(x, y - 5), (x, y + 5)]
        yield circle(x, y, 2.5, 32)
        side = -11 if x > 400 else 7
        yield from text_strokes(x + side, y + (4 if y < 300 else -9), 4.0, str(n))


def returns():
    """Visit five targets from opposite directions to expose any belt backlash or play."""
    points = [CENTRE, (12, 12), (582, 408), (582, 12), (12, 408)]
    for sequence in (points, list(reversed(points))):
        for x, y in sequence:
            yield [(x - 5, y), (x + 5, y)] if sequence is points else [(x + 5, y), (x - 5, y)]
            yield [(x, y + 5), (x, y - 5)] if sequence is points else [(x, y - 5), (x, y + 5)]


def pens():
    """Two verniers for the offset between the pens: pen 1 lines every 5.0 mm, pen 2 lines every 4.9 mm.

    If pen 2 writes 0.3 mm too far right, the lines at +3 of the top scale meet. Same downward on the left.
    """
    x0, y0, reach = CENTRE[0], 130.0, 15
    for k in range(-reach, reach + 1):
        tall = 8.0 if k % 5 == 0 else 5.5
        yield Stroke([(x0 + 5.0 * k, y0 - tall), (x0 + 5.0 * k, y0)])
        yield Stroke([(x0 + 4.9 * k, y0), (x0 + 4.9 * k, y0 + 5.5)], 2)
    left, mid = 130.0, 250.0
    for k in range(-reach, reach + 1):
        tall = 8.0 if k % 5 == 0 else 5.5
        yield Stroke([(left - tall, mid + 5.0 * k), (left, mid + 5.0 * k)])
        yield Stroke([(left, mid + 4.9 * k), (left + 5.5, mid + 4.9 * k)], 2)
    for k in range(-reach, reach + 1, 5):
        label = str(k)
        yield from text_strokes(x0 + 5.0 * k - 1.5 * len(label), y0 - 13.0, 3.0, label)
        yield from text_strokes(left - 10.0 - 3.0 * len(label), mid + 5.0 * k - 1.5, 3.0, label)
    # After the correction both pens must close these crosses and circles.
    for x, y in ((230, 200), (364, 200), (230, 320), (364, 320), CENTRE):
        yield Stroke([(x - 10, y), (x, y)])
        yield Stroke([(x, y), (x + 10, y)], 2)
        yield Stroke([(x, y - 10), (x, y)])
        yield Stroke([(x, y), (x, y + 10)], 2)
        ring = circle(x, y, 6.0)
        yield Stroke(ring[:25])
        yield Stroke(ring[24:], 2)
    yield from (Stroke(s) for s in text_strokes(x0 - 44, 345, 5.0, "PEN 1 WHITE"))
    yield from (Stroke(s, 2) for s in text_strokes(x0 + 16, 345, 5.0, "PEN 2"))


def write(name, strokes, *, blueprint_preview=False, **settings):
    path = HERE / (name + ".svg")
    stroke_col = "#f8fafc" if blueprint_preview else "#132432"
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="594mm" height="420mm" '
        f'viewBox="0 0 594 420" fill="none" stroke="{stroke_col}" stroke-width="0.35" '
        'stroke-linecap="round" stroke-linejoin="round">'
    ]
    if blueprint_preview:
        lines.append('  <rect data-preview="paper" x="0" y="0" width="594" height="420" fill="#154257" stroke="none"/>')
    for stroke in strokes:
        coords = " ".join(f"{x:.4f},{y:.4f}" for x, y in stroke)
        pen = ' data-pen="2" stroke="#f59e0b"' if getattr(stroke, "pen", 1) == 2 else ""
        lines.append(f'  <polyline{pen} points="{coords}"/>')
    path.write_text("\n".join([*lines, "</svg>", ""]), encoding="utf-8")
    gcode = compile_job(read_svg(path), **settings)
    (HERE / "gcode_tests" / (name + ".gcode")).write_text(gcode, encoding="ascii")
    stroke_count = sum(1 for ln in lines if "<polyline" in ln)
    print(f"{name:10s} {stroke_count:4d} strokes, {gcode.count(chr(10)):6d} lines")


if __name__ == "__main__":
    write(
        "01_dry",
        [rectangle(0, 0, WIDTH, HEIGHT), rectangle(-BLEED, -BLEED, WIDTH + 2 * BLEED, HEIGHT + 2 * BLEED)],
        dry=True,
        bleed=BLEED,
        travel=18,
    )
    write("02_grid", crosses(), draw=16, travel=55, anti_smudge=False)
    write("03_return", returns(), draw=16, travel=55, anti_smudge=False)
    write("04_detail", detail_sheet(), blueprint_preview=True, draw=12, travel=55, anti_smudge=True, dry_time=25.0)
    write("05_pens", pens(), blueprint_preview=True, draw=12, travel=55, anti_smudge=True, dry_time=25.0)
    (HERE / "distances.csv").write_text(
        "kind,a,b,mm\n" + "".join(f"dist,{a},{b},\n" for a, b in PAIRS)
        + "left,1,,\ntop,1,,\ntop,3,,\nleft,7,,\n", encoding="ascii")
    (HERE / "measurements.csv").write_text(
        "x_mm,y_mm,dx_mm,dy_mm\n" + "".join(f"{x},{y},,\n" for x, y in GRID),
        encoding="ascii",
    )
