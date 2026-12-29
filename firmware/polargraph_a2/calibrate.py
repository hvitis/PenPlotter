#!/usr/bin/env python3
"""Fit the real wall geometry from tape-measured distances on one plotted 02_grid sheet.

1. Plot gcode_tests/02_grid.gcode with a thin pen (0.3 mm).
2. Fill distances.csv with a steel rule, to 0.1-0.2 mm if you can:
     dist,a,b  distance between numbered cross centres a and b (diagonals matter most)
     left,n    gap from the left paper edge to cross n
     top,n     gap from the top paper edge to cross n
3. python3 calibrate.py   ->  writes machine.json, which plot.py then loads by itself.
4. Plot gcode_tests/05_pens.gcode with both pens. On each scale find the number where the two lines
   meet best, then: python3 calibrate.py --pen2 <top scale number> <left scale number>

Only the standard library is needed. Leave a row empty if you could not measure it.
"""
import argparse
import csv
import json
import math
from dataclasses import asdict, replace
from pathlib import Path

from plot import CENTRE, HEIGHT, NOMINAL, PEN2_LIMIT, STEPS, WIDTH, Machine

HERE = Path(__file__).parent
MARKS = {1 + col + 3 * row: (x, y)
         for row, y in enumerate((12.0, HEIGHT / 2, HEIGHT - 12.0))
         for col, x in enumerate((12.0, WIDTH / 2, WIDTH - 12.0))}
PAIRS = [(1, 9), (3, 7), (1, 3), (4, 6), (7, 9), (1, 7), (2, 8), (3, 9), (1, 8), (3, 8), (2, 7), (2, 9)]
# Fitted value -> how far the nominal build can plausibly be off (1 sigma). Keeps the fit sane.
SHAPE = {"span": 1.5, "scale": 5e-4, "dock_left": 1.5, "dock_right": 1.5}
PLACE = {"sheet_dx": 2.0, "sheet_dy": 2.0, "sheet_rot": 5e-3}
SIGMA = {"dist": 0.15, "left": 0.2, "top": 0.2}


def plotted(machine, used):
    """Where the marks landed on paper: `used` made the G-code, `machine` is the real wall."""
    return {n: machine.locate([round(v * STEPS) / STEPS for v in used.payout(p)], p)
            for n, p in MARKS.items()}


def solve(matrix, vector):
    """Small linear system by Gaussian elimination with pivoting."""
    rows = [list(r) + [v] for r, v in zip(matrix, vector)]
    n = len(rows)
    for i in range(n):
        pivot = max(range(i, n), key=lambda k: abs(rows[k][i]))
        rows[i], rows[pivot] = rows[pivot], rows[i]
        for k in range(n):
            if k != i:
                f = rows[k][i] / rows[i][i]
                rows[k] = [a - f * b for a, b in zip(rows[k], rows[i])]
    return [rows[i][n] / rows[i][i] for i in range(n)]


def predict(points, kind, a, b):
    if kind == "dist":
        return math.dist(points[a], points[b])
    return points[a][0 if kind == "left" else 1]


def fit(rows, used=NOMINAL, real=None):
    """Weighted Gauss-Newton with weak priors at the nominal build. `real` carries weighed values (carriage, belt)."""
    priors = {**SHAPE, **PLACE}
    names = list(priors)
    machine = real or used
    for _ in range(12):
        base = plotted(machine, used)
        eps = {k: v * 1e-2 for k, v in priors.items()}
        bumped = {k: plotted(replace(machine, **{k: getattr(machine, k) + eps[k]}), used) for k in names}
        jac, res = [], []
        for kind, a, b, mm in rows:
            here = predict(base, kind, a, b)
            jac.append([(predict(bumped[k], kind, a, b) - here) / eps[k] / SIGMA[kind] for k in names])
            res.append((mm - here) / SIGMA[kind])
        for i, k in enumerate(names):
            jac.append([1 / priors[k] if j == i else 0.0 for j in range(len(names))])
            res.append((getattr(NOMINAL, k) - getattr(machine, k)) / priors[k])
        # Work in prior-sized units so the normal matrix stays well scaled.
        sc = [priors[k] for k in names]
        m = [[sum(r[i] * r[j] for r in jac) * sc[i] * sc[j] for j in range(len(names))] for i in range(len(names))]
        v = [sum(r[i] * e for r, e in zip(jac, res)) * sc[i] for i in range(len(names))]
        step = [d * c for d, c in zip(solve(m, v), sc)]
        machine = replace(machine, **{k: getattr(machine, k) + d for k, d in zip(names, step)})
        if max(abs(d / c) for d, c in zip(step, sc)) < 1e-6:
            break
    return machine


def read_rows(path):
    rows = []
    with Path(path).open(newline="", encoding="utf-8-sig") as src:
        for line, row in enumerate(csv.DictReader(src), 2):
            if not (row["mm"] or "").strip():
                continue
            kind, a, b = row["kind"].strip(), int(row["a"]), int(row["b"]) if row["b"] else None
            mm = float(row["mm"].replace(",", "."))
            if kind not in SIGMA or a not in MARKS or (kind == "dist") != (b in MARKS):
                raise ValueError(f"{path} line {line}: check kind and mark numbers")
            nominal = predict(MARKS, kind, a, b)
            if not abs(mm - nominal) <= 8:
                raise ValueError(f"{path} line {line}: {mm} mm, but about {nominal:.1f} mm is expected")
            rows.append((kind, a, b, mm))
    if sum(r[0] == "dist" for r in rows) < 8 or len({r[:2] for r in rows if r[0] != "dist"}) < 3:
        raise ValueError("Measure at least 8 distances (with both diagonals) and 3 edge gaps")
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("distances", nargs="?", type=Path, default=HERE / "distances.csv")
    ap.add_argument("-o", "--output", type=Path, default=HERE / "machine.json")
    ap.add_argument("--used", type=Path, help="machine.json that produced the measured sheet (second round)")
    ap.add_argument("--pen2", nargs=2, type=float, metavar=("TOP", "LEFT"),
                    help="scale numbers read on 05_pens (0.1 mm each); added to the offset already stored")
    args = ap.parse_args()
    try:
        stored = Machine.load(args.output) if args.output.is_file() else NOMINAL
        if args.pen2:
            machine = replace(stored, pen2_dx=round(stored.pen2_dx + args.pen2[0] / 10, 3),
                              pen2_dy=round(stored.pen2_dy + args.pen2[1] / 10, 3))
            if max(abs(machine.pen2_dx), abs(machine.pen2_dy)) > PEN2_LIMIT:
                raise ValueError(f"Pen 2 would be more than {PEN2_LIMIT:g} mm off. Seat both sleeves and pens again")
            args.output.write_text(json.dumps(asdict(machine), indent=2) + "\n", encoding="ascii")
            print(f"pen 2 offset {machine.pen2_dx:+.2f} / {machine.pen2_dy:+.2f} mm -> {args.output}")
            return
        used = Machine.load(args.used) if args.used else NOMINAL
        rows = read_rows(args.distances)
        keep = {k: getattr(stored, k) for k in ("carriage_kg", "belt_kg_m", "belt_ea", "lean_deg", "clamp", "pen2_dx", "pen2_dy")}
        machine = fit(rows, used, replace(used, **keep))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        ap.error(str(exc))
    before, after = MARKS, plotted(machine, used)
    print(f"{'measured':>14s} {'rule':>8s} {'drawing':>8s} {'model':>8s}  left over")
    worst = 0.0
    for kind, a, b, mm in rows:
        model = predict(after, kind, a, b)
        worst = max(worst, abs(mm - model))
        print(f"{kind + ' ' + str(a) + ('-' + str(b) if b else ''):>14s} {mm:8.2f} "
              f"{predict(before, kind, a, b):8.2f} {model:8.2f}  {mm - model:+.2f}")
    if worst > 0.6:
        print(f"WARNING: {worst:.2f} mm is not explained. Re-measure that row; check belt clamps and grub screws.")
    args.output.write_text(json.dumps(asdict(machine), indent=2) + "\n", encoding="ascii")
    print(f"span {machine.span:.2f} mm, dock {machine.dock_left:+.2f}/{machine.dock_right:+.2f} mm, "
          f"scale {machine.scale:.5f} -> {args.output}")


if __name__ == "__main__":
    main()
