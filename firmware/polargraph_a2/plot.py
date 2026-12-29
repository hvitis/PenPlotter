#!/usr/bin/env python3
"""Convert *stroke centre lines* in A2 sheet mm to exact Polargraph belt G-code.

Paper (0,0) is top-left of the 594 × 420 mm ISO A2 sheet, +Y downward.
Machine (0,0) is the carriage resting in the printed dock below the sheet (297, 462 mm):
seat it by hand, switch 12 V off and on, then reset the Uno (or send G92 X0 Y0).

Belt lengths include the sag and stretch of the loaded GT2 belts (up to 0.26 mm on A2).
Your own span, dock and belt scale come from calibrate.py through machine.json.

Two pens: mark strokes with data-pen="2" or name their stroke colour with --pen2. All pen 1
strokes are drawn first, then all pen 2 strokes. The rocker needs no manual change.

Default controller: Arduino Uno R3 + CNC Shield V3 + GRBL 1.1h with grbl_servo/ (M3 S<rocker>).
Optional --controller fluidnc emits MKS DLC32 v2.1 G53 G1 Z commands.
"""
import argparse
import csv
import json
import math
import re
from dataclasses import dataclass, fields
from pathlib import Path
import xml.etree.ElementTree as ET

WIDTH, HEIGHT = 594.0, 420.0
CENTRE = (WIDTH / 2, HEIGHT / 2)
SPAN, DROP = 1000.0, 300.0
RADIUS = 20 * 2 / math.tau  # GT2 20T pitch radius = 6.3662 mm
BLEED = 8.0
HOME_TAIL = 425.0  # counterweight belt end below the motor shafts, pen at the sheet centre
STEPS = 160  # 0.9° motor: 400 steps/rev × 1/16 microstep / 40 mm = 0.00625 mm/step
DOCK = (CENTRE[0], 462.0)  # pen axis when the deck rests in dock.stl (paper mm)
LANE_Y = 420.0  # leave and enter the dock vertically below this line
GRID = [(x * WIDTH / 4, y * HEIGHT / 4) for y in range(5) for x in range(5)]
MAX_SEGMENT = 3.0

# PTFE skid pad offsets in PAPER coordinates (+Y down) and radius (mm).
# Matches cad/polargraph_a2/parts.py: board [(16, 43), (32, -40), (-32, -40)].
PTFE_PADS_PAPER = ((16.0, -43.0), (32.0, 40.0), (-32.0, 40.0))
PTFE_PAD_R = 5.0
SURROUND_X = (-80.0, WIDTH + 80.0)   # 754 mm flush surround
SURROUND_Y = (-80.0, HEIGHT + 80.0)  # 580 mm flush surround

# White-gel-friendly defaults (Sakura Gelly Roll / Uni-ball Signo UM-153 / Posca)
PRESETS = {
    "white-gel": dict(draw=12.0, travel=55.0, dwell_down=0.18, dwell_up=0.15, anti_smudge=True, dry_time=25.0),
    "fineliner": dict(draw=20.0, travel=55.0, dwell_down=0.15, dwell_up=0.12, anti_smudge=False, dry_time=0.0),
}
DRAW = PRESETS["white-gel"]["draw"]
TRAVEL = PRESETS["white-gel"]["travel"]
DWELL_DOWN = PRESETS["white-gel"]["dwell_down"]
DWELL_UP = PRESETS["white-gel"]["dwell_up"]
# Rocker positions as GRBL S values. The timer has 64 us steps (16 S each); these sit in the middle of one.
PEN_UP_S = 136                   # 1.54 ms: rocker level, both pens up
PEN_DOWN_S = {1: 72, 2: 199}     # 1.28 ms: left pen down, 1.79 ms: right pen down
PEN_Z = {0: 0, 1: -3, 2: 3}      # the same for FluidNC (0 = both up)
PEN2_LIMIT = 3.0                 # mm, larger pen 2 offsets mean a mounting fault


class Stroke(list):
    """A list of points that remembers its pen. Plain lists are drawn with pen 1."""

    def __init__(self, points=(), pen=1):
        super().__init__(points)
        self.pen = pen


@dataclass(frozen=True)
class Machine:
    """Everything that differs between the drawing and the real wall. Defaults = nominal build."""

    span: float = SPAN          # motor shaft to motor shaft (mm)
    scale: float = 1.0          # commanded belt mm per true belt mm (pulley / belt pitch error)
    dock_left: float = 0.0      # true minus nominal belt length with the carriage docked (mm)
    dock_right: float = 0.0
    sheet_dx: float = 0.0       # sheet centre relative to its nominal place (mm)
    sheet_dy: float = 0.0
    sheet_rot: float = 0.0      # sheet rotation about its centre (rad, clockwise on the wall)
    carriage_kg: float = 0.375  # with both pens and all washers; weigh yours
    belt_kg_m: float = 0.0085   # 6 mm GT2; weigh 1 m of yours to refine
    belt_ea: float = 10000.0    # N; hang 1 kg on 1 m of belt: about 1 mm of stretch
    lean_deg: float = 8.0
    clamp: float = 55.0         # rigid swivel length between pen axis and free belt (mm)
    pen2_dx: float = 0.0        # where pen 2 writes minus where pen 1 writes (paper mm, from 05_pens)
    pen2_dy: float = 0.0

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        unknown = set(data) - {f.name for f in fields(cls)}
        if unknown or not all(isinstance(v, (int, float)) and math.isfinite(v) for v in data.values()):
            raise ValueError(f"Bad machine file {path}: {unknown or data}")
        machine = cls(**data)
        if max(abs(machine.pen2_dx), abs(machine.pen2_dy)) > PEN2_LIMIT:
            raise ValueError(f"Pen 2 is more than {PEN2_LIMIT:g} mm off. Seat both sleeves and pens again")
        return machine

    def wall(self, point):
        """Paper mm -> (x from sheet-centre line, y below the motor shafts)."""
        x, y = point[0] - CENTRE[0], point[1] - CENTRE[1]
        c, s = math.cos(self.sheet_rot), math.sin(self.sheet_rot)
        return c * x - s * y + self.sheet_dx, s * x + c * y + self.sheet_dy + DROP + CENTRE[1]

    def lengths(self, x, y):
        """Unloaded belt length per side so that sag and stretch land the pen exactly at (x, y)."""
        sides = []
        for inward in (self.span / 2 + x, self.span / 2 - x):
            distance = math.hypot(inward, y)
            angle = math.atan2(y, inward) + math.asin(RADIUS / distance)
            sides.append((math.sqrt(distance**2 - RADIUS**2), angle))
        (run_a, a), (run_b, b) = sides
        g = 9.81 * math.cos(math.radians(self.lean_deg))
        belt = self.belt_kg_m * g / 1000  # N per mm
        load = self.carriage_kg * g + belt * (run_a + run_b) / 4
        out = []
        for run, own, other in ((run_a, a, b), (run_b, b, a)):
            tension = load * math.cos(other) / math.sin(a + b)
            sag = (belt * math.cos(own)) ** 2 * max(run - self.clamp, 0) ** 3 / (24 * tension**2)
            out.append((run + sag) / (1 + tension / self.belt_ea) + RADIUS * (math.pi / 2 + own))
        return tuple(out), (a, b)

    def payout(self, point):
        """Exact signed belt payout from the dock, in commanded mm (not yet rounded to steps)."""
        (left, right), _ = self.lengths(*self.wall(point))
        # The dock is screwed to the board, so it does not move with the sheet.
        (dock_l, dock_r), _ = self.lengths(0.0, DROP + DOCK[1])
        return ((left - dock_l - self.dock_left) * self.scale,
                (right - dock_r - self.dock_right) * self.scale)

    def locate(self, commands, seed=CENTRE):
        """Inverse of payout(): where the pen really is for two commanded belt values."""
        x, y = seed
        for _ in range(30):
            l0, r0 = self.payout((x, y))
            el, er = commands[0] - l0, commands[1] - r0
            if max(abs(el), abs(er)) < 1e-9:
                return x, y
            h = 1e-3
            lx, rx = self.payout((x + h, y))
            ly, ry = self.payout((x, y + h))
            a, b, c, d = (lx - l0) / h, (ly - l0) / h, (rx - r0) / h, (ry - r0) / h
            det = a * d - b * c
            x += (d * el - b * er) / det
            y += (a * er - c * el) / det
        raise ValueError(f"Belt state {commands} cannot be reached")


NOMINAL = Machine()


def check_reach(point):
    x, y = point
    if not (math.isfinite(x) and math.isfinite(y)):
        raise ValueError(f"Non-finite point: {point}")
    on_sheet = -BLEED <= x <= WIDTH + BLEED and -BLEED <= y <= HEIGHT + BLEED
    in_lane = abs(x - DOCK[0]) < 0.01 and LANE_Y <= y <= DOCK[1]
    if not (on_sheet or in_lane):
        raise ValueError(f"Outside the mechanical envelope: {point}")


def geometry(point, machine=NOMINAL):
    """((left length, angle), (right length, angle)) for a paper point."""
    check_reach(point)
    lengths, angles = machine.lengths(*machine.wall(point))
    return tuple(zip(lengths, angles))


def belts(point, machine=NOMINAL):
    check_reach(point)
    commands = tuple(round(v * STEPS) / STEPS for v in machine.payout(point))
    centre = machine.payout(CENTRE)
    if not all(50 <= HOME_TAIL - (d - c) <= 795 for d, c in zip(commands, centre)):
        raise ValueError(f"Counterweight outside its 40×40 PVC channel: {point}")
    return commands


def load_map(path):
    """Read 25 measured actual-minus-target errors (mm) from an uncorrected 02_grid plot."""
    errors = {}
    with Path(path).open(newline="", encoding="utf-8-sig") as src:
        for row in csv.DictReader(src):
            p = (float(row["x_mm"]), float(row["y_mm"]))
            delta = (float(row["dx_mm"]), float(row["dy_mm"]))
            if p not in GRID or p in errors or not math.hypot(*delta) <= 2.0:
                raise ValueError(f"Check grid point or mechanical setup: {row}")
            errors[p] = delta
    if len(errors) != len(GRID):
        raise ValueError("Measure all 25 crosses before enabling compensation")

    def correct(point):
        x, y = point
        u, v = 4 * x / WIDTH, 4 * y / HEIGHT
        i, j = min(3, max(0, math.floor(u))), min(3, max(0, math.floor(v)))
        a, b = min(1, max(0, u - i)), min(1, max(0, v - j))
        start = i + 5 * j
        weights = ((0, (1 - a) * (1 - b)), (1, a * (1 - b)), (5, (1 - a) * b), (6, a * b))
        return tuple(
            coord - sum(w * errors[GRID[start + k]][axis] for k, w in weights)
            for axis, coord in enumerate(point)
        )
    return correct


def interpolate(a, b):
    count = math.ceil(math.dist(a, b) / MAX_SEGMENT)
    for k in range(1, count + 1):
        yield b if k == count else tuple(x + (y - x) * k / count for x, y in zip(a, b))


def _split_tall_stroke(stroke, max_h=22.0):
    """Split tall multi-edge strokes (>22 mm, below bottom-foot reach 35 mm) into top-to-bottom edges."""
    ys = [p[1] for p in stroke]
    if max(ys) - min(ys) <= max_h:
        return [stroke]
    # Split into individual segments and orient every segment top-to-bottom (y0 <= y1).
    out = []
    for a, b in zip(stroke, stroke[1:]):
        seg = [a, b] if a[1] <= b[1] else [b, a]
        out.append(seg)
    return out


def order_anti_smudge(strokes, *, strip_h=12.0):
    """Order strokes top-to-bottom in narrow horizontal strips (serpentine left-right / right-left).

    Because the non-cardinal PTFE tripod sits at dy = -43 mm (top, +16 mm X) and
    dy = +40 mm (bottom ±32 mm X):
      - The two bottom feet always glide over un-inked paper ahead of the top-to-bottom wave.
      - The top foot misses vertical rules by 11 mm and only reaches ink >= 38 mm higher up.
      - Combined with the real-time wet-ink dwell guard in compile_job(), zero PTFE feet
        ever touch white gel ink younger than dry_time seconds.
    """
    expanded = []
    for s in strokes:
        expanded.extend(_split_tall_stroke(s))
    buckets = {}
    for s in expanded:
        # Orient non-closed strokes top-to-bottom when vertical span is significant.
        if s[0] != s[-1] and s[0][1] > s[-1][1] + 2.0:
            s = list(reversed(s))
        ymin = min(p[1] for p in s)
        ymax = max(p[1] for p in s)
        xmid = 0.5 * (min(p[0] for p in s) + max(p[0] for p in s))
        strip = max(0, int(ymin // strip_h))
        # Sort by top Y first; long downward verticals run after same-strip short strokes.
        buckets.setdefault(strip, []).append((ymax - ymin > 40.0, xmid, ymin, s))

    ordered = []
    for strip in sorted(buckets):
        # Serpentine X order alternates left->right and right->left across the 594 mm sheet,
        # giving ink across the full sheet extra drying time before the top foot descends.
        rev = bool(strip % 2)
        items = sorted(buckets[strip], key=lambda item: (item[0], -item[1] if rev else item[1], item[2]))
        ordered.extend(item[3] for item in items)
    return ordered


def compile_job(
    strokes,
    *,
    draw=DRAW,
    travel=TRAVEL,
    dwell_down=DWELL_DOWN,
    dwell_up=DWELL_UP,
    dry=False,
    bleed=0.0,
    correct=None,
    controller="grbl-servo",
    pen_up_s=PEN_UP_S,
    pen_down_s=None,
    anti_smudge=False,
    dry_time=25.0,
    double_pass=False,
    machine=NOMINAL,
):
    """Build and verify the entire G-code file before writing. Absolute belt rounding avoids drift."""
    if not (1 <= draw <= 35 and 1 <= travel <= 65 and 0 <= bleed <= BLEED):
        raise ValueError("Draw 1–35 mm/s, travel 1–65 mm/s, bleed 0–8 mm")
    if controller not in ("grbl-servo", "fluidnc"):
        raise ValueError("Controller must be 'grbl-servo' or 'fluidnc'")

    pen_down_s = {**PEN_DOWN_S, **(pen_down_s or {})}
    strokes = list(strokes)
    if not strokes:
        raise ValueError("No strokes found")
    for stroke in strokes:
        if len(stroke) < 2:
            raise ValueError("Each stroke needs at least two points")
        if getattr(stroke, "pen", 1) not in (1, 2):
            raise ValueError("Pens are numbered 1 and 2")
        for x, y in stroke:
            if not (math.isfinite(x) and math.isfinite(y)):
                raise ValueError(f"Non-finite coordinate: {(x, y)}")
            if not (-bleed <= x <= WIDTH + bleed and -bleed <= y <= HEIGHT + bleed):
                raise ValueError(f"Outside the requested sheet or bleed: {(x, y)}")

    def pen_up_cmds(dwell=dwell_up):
        if controller == "fluidnc":
            return [f"G53 G1 Z{PEN_Z[0]} F1800", f"G4 P{dwell:.2f}"]
        return [f"M3 S{pen_up_s}", f"G4 P{dwell:.2f}"]

    def pen_down_cmds(pen, dwell=dwell_down):
        if controller == "fluidnc":
            return [f"G53 G1 Z{PEN_Z[pen]} F1800", f"G4 P{dwell:.2f}"]
        return [f"M3 S{pen_down_s[pen]}", f"G4 P{dwell:.2f}"]

    move_prefix = "G53 G1" if controller == "fluidnc" else "G1"
    commands = [
        f"(POLARGRAPH A2 [{controller}] - seat carriage in dock & Zero XY - X left Y right)",
        "G21 G90 G94",
        *pen_up_cmds(0.25),
    ]
    # Belt (0, 0) is the seated carriage; a shifted sheet moves that point slightly in paper mm.
    last = (0.0, 0.0)
    actual = machine.locate(last, DOCK)
    lane = (DOCK[0], LANE_Y)
    sim_time = 0.25
    ink_cells = {}  # (ix, iy) 2 mm bucket -> latest ink timestamp

    def _needed_dry_wait(path_segments, start_time):
        """Return extra wait seconds needed so no PTFE foot touches ink younger than dry_time."""
        if not anti_smudge or dry or dry_time <= 0 or not ink_cells:
            return 0.0
        extra = 0.0
        t_cur = start_time
        for a, b, spd in path_segments:
            dist = math.dist(a, b)
            dt = dist / spd if dist > 0 else 0.0
            nsteps = max(1, math.ceil(dist / 2.0))
            for k in range(1, nsteps + 1):
                frac = k / nsteps
                cx = a[0] + (b[0] - a[0]) * frac
                cy = a[1] + (b[1] - a[1]) * frac
                ct = t_cur + dt * frac
                for dx, dy in PTFE_PADS_PAPER:
                    fx, fy = cx + dx, cy + dy
                    gx, gy = int(fx // 2), int(fy // 2)
                    for ix in range(gx - 3, gx + 4):
                        for iy in range(gy - 3, gy + 4):
                            t_ink = ink_cells.get((ix, iy))
                            if t_ink is not None:
                                if math.hypot(fx - (ix * 2 + 1), fy - (iy * 2 + 1)) <= PTFE_PAD_R + 1.5:
                                    shortfall = dry_time - (ct - t_ink)
                                    if shortfall > extra:
                                        extra = shortfall
            t_cur += dt
        return extra

    def _record_ink(a, b, t0, t1):
        dist = math.dist(a, b)
        nsteps = max(1, math.ceil(dist / 1.5))
        for k in range(nsteps + 1):
            frac = k / nsteps
            cx = a[0] + (b[0] - a[0]) * frac
            cy = a[1] + (b[1] - a[1]) * frac
            ink_cells[(int(cx // 2), int(cy // 2))] = t0 + (t1 - t0) * frac

    def target_of(point, pen, compensate=True):
        """Machine point that puts this pen's tip on a paper point."""
        x, y = correct(point) if correct and compensate else point
        return (x - machine.pen2_dx, y - machine.pen2_dy) if pen == 2 else (x, y)

    def move(source, to, speed, compensate, inking=False, pen=1):
        nonlocal actual, last, sim_time
        # Apply bilinear correction along every interpolated chord, not just endpoints.
        for point in interpolate(source, to):
            target = target_of(point, pen, compensate) if compensate else point
            next_pos = belts(target, machine)
            if last == next_pos:
                continue
            dist = math.dist(actual, target)
            if dist <= 0:
                raise ValueError("Degenerate corrected move")
            belt_dist = math.dist(last, next_pos)
            feed = min(60.0 * speed * belt_dist / dist, 4200.0)
            t0 = sim_time
            sim_time += belt_dist / (feed / 60.0)
            if inking and anti_smudge and not dry:
                _record_ink(actual, target, t0, sim_time)
            commands.append(f"{move_prefix} X{next_pos[0]:.5f} Y{next_pos[1]:.5f} F{feed:.1f}")
            last, actual = next_pos, target

    ordered = []
    for pen in (1, 2):
        own = [s for s in strokes if getattr(s, "pen", 1) == pen]
        own = order_anti_smudge(own) if (anti_smudge and not dry) else own
        ordered += [(pen, s) for s in own] * (2 if double_pass and not dry else 1)

    move(DOCK, lane, 20.0, False)
    current = 0
    for pen, stroke in ordered:
        if pen != current:
            commands.append(f"(PEN {pen})")
            current = pen
        start = target_of(stroke[0], pen)
        if anti_smudge and not dry:
            # Preview travel + draw path against wet ink; wait pen-up if any foot would touch wet ink.
            preview = [(actual, start, travel)]
            if not dry:
                for a, b in zip(stroke, stroke[1:]):
                    preview.append((a, b, draw))
            wait = _needed_dry_wait(preview, sim_time)
            if wait > 0.05:
                wait = math.ceil(wait * 10) / 10.0 + 0.5
                commands.append(f"G4 P{wait:.1f}")
                sim_time += wait
        move(actual, start, travel, False, inking=False)
        if not dry:
            commands.extend(pen_down_cmds(pen))
            sim_time += dwell_down
        for source, point in zip(stroke, stroke[1:]):
            move(source, point, draw, True, inking=not dry, pen=pen)
        if not dry:
            commands.extend(pen_up_cmds())
            sim_time += dwell_up

    if anti_smudge and not dry:
        wait = _needed_dry_wait([(actual, lane, travel), (lane, DOCK, 20.0)], sim_time)
        if wait > 0.05:
            wait = math.ceil(wait * 10) / 10.0 + 0.5
            commands.append(f"G4 P{wait:.1f}")
            sim_time += wait
    move(actual, lane, travel, False, inking=False)
    move(lane, DOCK, 20.0, False, inking=False)
    if last != (0.0, 0.0):
        commands.append(f"{move_prefix} X0.00000 Y0.00000 F600.0")
    return "\n".join([*commands, "M2", ""])


def path_lines(data):
    """Optional SVG <path> parser (0.15 mm curve step fits GRBL 1.1h planner smoothly)."""
    try:
        from svgpathtools import Line, parse_path
    except ImportError as exc:
        raise ValueError("For SVG <path> elements install svgpathtools, or export polylines") from exc
    for subpath in parse_path(data).continuous_subpaths():
        points = [(subpath.start.real, subpath.start.imag)]
        for segment in subpath:
            n = 1 if isinstance(segment, Line) else max(1, math.ceil(segment.length() / 0.15))
            for i in range(1, n + 1):
                p = segment.point(i / n)
                points.append((p.real, p.imag))
        yield points


def read_svg(path, pen2=()):
    """Strict plot-only SVG in physical mm. Refuses ambiguous scaling or filled raster art.

    A stroke goes to pen 2 if it (or its group) has data-pen="2", or if its colour is listed in pen2.
    """
    pen2 = {c.strip().lower() for c in pen2}
    seen = set()
    root = ET.parse(path).getroot()
    if (
        root.tag.split("}")[-1] != "svg"
        or root.get("width") != "594mm"
        or root.get("height") != "420mm"
        or [float(x) for x in root.get("viewBox", "").replace(",", " ").split()] != [0, 0, 594, 420]
    ):
        raise ValueError("Require 594mm × 420mm SVG with viewBox='0 0 594 420'")

    def walk(el, fill, stroke, pen):
        kind = el.tag.split("}")[-1]
        if kind in {"metadata", "title", "desc", "defs", "namedview"}:
            return
        # Allow a single preview-only background rect marked data-preview="paper".
        if kind == "rect" and el.get("data-preview") == "paper":
            return
        if any(
            key in el.attrib
            for key in ("transform", "clip-path", "style", "display", "mask", "class", "visibility", "stroke-dasharray")
        ):
            raise ValueError(f"Flatten transforms, style, dashes and clipping first ({kind})")
        fill, stroke = el.get("fill", fill), el.get("stroke", stroke)
        pen = el.get("data-pen", pen)
        if pen not in (None, "1", "2"):
            raise ValueError(f"data-pen must be 1 or 2, not {pen}")
        if el is root or kind == "g":
            for child in el:
                yield from walk(child, fill, stroke, pen)
            return
        if fill != "none" or stroke == "none":
            raise ValueError("Use visible centre lines with fill='none'. Hatch solid areas.")
        seen.add(stroke.lower())
        number = int(pen) if pen else 2 if stroke.lower() in pen2 else 1
        if kind in ("polyline", "polygon"):
            values = list(map(float, re.split(r"[,\s]+", el.attrib["points"].strip())))
            if len(values) < 4 or len(values) % 2:
                raise ValueError("Incomplete polyline")
            points = list(zip(values[::2], values[1::2]))
            yield Stroke(points + ([points[0]] if kind == "polygon" else []), number)
        elif kind == "line":
            yield Stroke([(float(el.attrib["x" + i]), float(el.attrib["y" + i])) for i in "12"], number)
        elif kind == "path":
            yield from (Stroke(points, number) for points in path_lines(el.attrib["d"]))
        else:
            raise ValueError(f"Convert <{kind}> to strokes or polylines before plotting")

    yield from walk(root, "black", "none", None)
    if pen2 - seen:
        raise ValueError(f"No stroke has the --pen2 colour {', '.join(sorted(pen2 - seen))}; "
                         f"found {', '.join(sorted(seen))}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--map", type=Path, help="25 measured dx,dy residuals in CSV format")
    parser.add_argument("--dry", action="store_true", help="keep the pen up for clearance dry-run")
    parser.add_argument("--preset", choices=tuple(PRESETS), default="white-gel")
    parser.add_argument("--draw", type=float, help="override paper draw speed in mm/s")
    parser.add_argument("--travel", type=float, help="override paper travel speed in mm/s")
    parser.add_argument("--bleed", type=float, default=0.0, help="allow 0–8 mm beyond paper edges")
    parser.add_argument("--controller", choices=("grbl-servo", "fluidnc"), default="grbl-servo")
    parser.add_argument("--pen-up", type=int, default=PEN_UP_S, help="M3 S value with both pens up")
    parser.add_argument("--pen1-down", type=int, default=PEN_DOWN_S[1], help="M3 S value with pen 1 (left) down")
    parser.add_argument("--pen2-down", type=int, default=PEN_DOWN_S[2], help="M3 S value with pen 2 (right) down")
    parser.add_argument("--pen2", default="", metavar="COLOURS",
                        help="stroke colours drawn with pen 2, e.g. '#ff0000,orange'")
    parser.add_argument("--anti-smudge", dest="anti_smudge", action="store_true", default=None)
    parser.add_argument("--no-anti-smudge", dest="anti_smudge", action="store_false")
    parser.add_argument("--dry-time", type=float, help="min white-ink dry time (s) before any foot may cross")
    parser.add_argument("--double-pass", action="store_true", help="draw twice for extra-opaque white ink")
    parser.add_argument("--machine", type=Path, help="calibration from calibrate.py "
                        "(default: machine.json next to plot.py, if present)")
    args = parser.parse_args()
    local = Path(__file__).with_name("machine.json")
    machine_file = args.machine or (local if local.is_file() else None)
    if args.output.suffix.lower() != ".gcode":
        parser.error("Choose a .gcode output file")
    cfg = dict(PRESETS[args.preset])
    if args.draw is not None:
        cfg["draw"] = args.draw
    if args.travel is not None:
        cfg["travel"] = args.travel
    if args.anti_smudge is not None:
        cfg["anti_smudge"] = args.anti_smudge
    if args.dry_time is not None:
        cfg["dry_time"] = args.dry_time
    try:
        result = compile_job(
            read_svg(args.source, [c for c in args.pen2.split(",") if c.strip()]),
            draw=cfg["draw"],
            travel=cfg["travel"],
            dwell_down=cfg["dwell_down"],
            dwell_up=cfg["dwell_up"],
            dry=args.dry,
            bleed=args.bleed,
            correct=load_map(args.map) if args.map else None,
            controller=args.controller,
            pen_up_s=args.pen_up,
            pen_down_s={1: args.pen1_down, 2: args.pen2_down},
            anti_smudge=cfg["anti_smudge"],
            dry_time=cfg["dry_time"],
            double_pass=args.double_pass,
            machine=Machine.load(machine_file) if machine_file else NOMINAL,
        )
    except (ValueError, KeyError, TypeError, ET.ParseError, OSError) as exc:
        parser.error(str(exc))
    args.output.write_text(result, encoding="ascii")
    print(f"{len(result.splitlines())} lines [{args.controller}], calibration: {machine_file or 'nominal'}. "
          "Seat the carriage in the dock & Zero XY before running.")


if __name__ == "__main__":
    main()
