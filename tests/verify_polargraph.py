#!/usr/bin/env python3
"""Automated verification suite for v3 Polargraph A2 (Python 3 stdlib only).

Verifies:
  1. All 12 standalone STLs + 2-plate Bambu Lab A1 .3mf archive (valid geometry, Z=0, 0 overlaps)
  2. Full A2 + 8 mm bleed surface kinematics, pulley wrap angle, PVC lane clearance,
     swivel-vs-ballast clearance, rocker lifts of both pens, non-cardinal PTFE surround bounds, and 17HM15-0904S torque reserve
  3. All 5 G-code jobs (grbl-servo default + optional fluidnc), midpoint error < 0.025 mm,
     AND real-time white-ink PTFE foot dry-time verification (0 contacts < 25 s on 04_detail)
  4. 25-point bilinear compensation, pen 2 selection and offset, strict SVG/bounds guards, and GRBL/FluidNC configs
  5. 3D guide data, film, Polish BOM CSV arithmetic == BOM_Poland.md == polargraph-a2-data.js, SVG XML & _site links
"""
import csv
from dataclasses import replace
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FW = ROOT / "firmware/polargraph_a2"
CAD = ROOT / "cad/polargraph_a2"
BOM = ROOT / "bom/polargraph_a2"
sys.path[:0] = [str(FW), str(CAD / "animation")]
import calibrate
import plot
import rig


def load_stl_bounds_vol(path: Path):
    data = path.read_bytes()
    tris = []
    if len(data) >= 84 and 84 + struct.unpack_from("<I", data, 80)[0] * 50 == len(data):
        n = struct.unpack_from("<I", data, 80)[0]
        off = 84
        for _ in range(n):
            v = struct.unpack_from("<12fH", data, off)
            off += 50
            tris.append((v[3:6], v[6:9], v[9:12]))
    else:
        verts = []
        for line in data.decode("utf-8").splitlines():
            s = line.strip()
            if s.startswith("vertex "):
                p = s.split()
                verts.append((float(p[1]), float(p[2]), float(p[3])))
                if len(verts) == 3:
                    tris.append(tuple(verts))
                    verts = []
    assert tris, f"Empty STL: {path}"
    mn = [math.inf] * 3
    mx = [-math.inf] * 3
    vol6 = 0.0
    for v0, v1, v2 in tris:
        for v in (v0, v1, v2):
            for i in range(3):
                assert math.isfinite(v[i])
                mn[i] = min(mn[i], v[i])
                mx[i] = max(mx[i], v[i])
        vol6 += (
            v0[0] * (v1[1] * v2[2] - v1[2] * v2[1])
            - v0[1] * (v1[0] * v2[2] - v1[2] * v2[0])
            + v0[2] * (v1[0] * v2[1] - v1[1] * v2[0])
        )
    return mn, mx, vol6 / 6000.0


def position(commands, seed):
    """Sheet (X, Y) reached by two commanded belt values on the nominal machine."""
    return plot.NOMINAL.locate(commands, seed)


def true_belt(point, machine=plot.NOMINAL):
    """Independent check of the belt model: exact catenary arc (not the parabola) + elastic stretch."""
    x, y = point[0] - 297.0, point[1] + 300.0
    r, g = 40 / math.tau, 9.81 * math.cos(math.radians(machine.lean_deg))
    runs, angs = [], []
    for inward in (500.0 + x, 500.0 - x):
        # Tangent from the pulley top-outside: solve the contact angle numerically.
        lo, hi = 0.0, math.pi / 2
        for _ in range(60):
            t = (lo + hi) / 2
            # pulley contact point is r * (sin t, -cos t) in (inward, down); belt leaves along (cos t, sin t)
            cross = (inward - r * math.sin(t)) * math.sin(t) - (y + r * math.cos(t)) * math.cos(t)
            lo, hi = (t, hi) if cross < 0 else (lo, t)
        runs.append(math.hypot(inward - r * math.sin(t), y + r * math.cos(t)))
        angs.append(t)
    w = machine.belt_kg_m * g / 1000
    load = machine.carriage_kg * g + w * sum(runs) / 4
    out = []
    for i in (0, 1):
        tension = load * math.cos(angs[1 - i]) / math.sin(sum(angs))
        free = runs[i] - machine.clamp
        c = tension / (w * math.cos(angs[i]))
        arc = 2 * c * math.sinh(free / (2 * c)) + machine.clamp
        out.append(arc / (1 + tension / machine.belt_ea) + r * (math.pi / 2 + angs[i]))
    return out


def simulate(text, controller="grbl-servo"):
    """Reconstruct motions (with timestamps & chord midpoints) from emitted G-code."""
    old = (0.0, 0.0)
    p = plot.DOCK
    down = 0  # pen on the paper: 0, 1 or 2
    t = 0.0
    rocker = {plot.PEN_UP_S: 0, **{v: k for k, v in plot.PEN_DOWN_S.items()}}
    height = {v: k for k, v in plot.PEN_Z.items()}
    move_re = (
        r"G53 G1 X(-?[0-9.]+) Y(-?[0-9.]+) F([0-9.]+)"
        if controller == "fluidnc"
        else r"G1 X(-?[0-9.]+) Y(-?[0-9.]+) F([0-9.]+)"
    )
    for line in text.splitlines():
        if line.startswith("(") or line in ("G21 G90 G94", "M2"):
            continue
        if line.startswith("G4 P"):
            t += float(line[4:])
            continue
        if controller == "fluidnc" and line.startswith("G53 G1 Z"):
            down = height[int(re.fullmatch(r"G53 G1 Z(-?\d+) F1800", line)[1])]
            continue
        if controller == "grbl-servo" and line.startswith("M3 S"):
            down = rocker[int(line[4:])]
            continue
        match = re.fullmatch(move_re, line)
        assert match, f"Unexpected G-code line [{controller}]: {line}"
        left, right, speed = map(float, match.groups())
        new = (left, right)
        assert 0 < speed <= 4200.1
        assert all(abs(n * 160 - round(n * 160)) < 1e-6 for n in new)
        dt = math.hypot(new[0] - old[0], new[1] - old[1]) / (speed / 60.0)
        mid = position([(x + y) / 2 for x, y in zip(old, new)], p)
        q = position(new, p)
        yield p, mid, q, down, t, t + dt
        t += dt
        p, old = q, new
    assert old == (0.0, 0.0) and not down


class PolargraphTests(unittest.TestCase):
    def test_01_cad_stls_and_3mf(self):
        expected_stls = ["chassis", "uno_tray", "mount", "swivel", "sled", "sleeve", "collar", "spacer", "dock", "mast", "vholder", "rocker"]
        self.assertEqual(sorted(expected_stls), sorted(p.stem for p in (CAD / "stl").glob("*.stl")))
        for name in expected_stls:
            mn, mx, vol = load_stl_bounds_vol(CAD / "stl" / f"{name}.stl")
            self.assertGreater(vol, 0.2, name)
            self.assertLess(abs(mn[2]), 0.02, f"{name} not flat on Z=0")
            self.assertLessEqual(mx[0] - mn[0], 240.0, name)
            self.assertLessEqual(mx[1] - mn[1], 240.0, name)
        manifest = json.loads((CAD / "bambu_a1/plates_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["total_instances"], 17)
        self.assertEqual([p["parts_count"] for p in manifest["plates"]], [13, 4])
        # Verify strictly inside Bambu A1 safe zone & zero 2D overlaps.
        for plate in manifest["plates"]:
            parts = plate["parts"]
            for i, a in enumerate(parts):
                self.assertGreaterEqual(a["x0"], 5.9)
                self.assertGreaterEqual(a["y0"], 15.9)
                self.assertLessEqual(a["x0"] + a["w"], 250.1)
                self.assertLessEqual(a["y0"] + a["h"], 250.1)
                for b in parts[i + 1 :]:
                    sep_x = a["x0"] + a["w"] <= b["x0"] + 0.01 or b["x0"] + b["w"] <= a["x0"] + 0.01
                    sep_y = a["y0"] + a["h"] <= b["y0"] + 0.01 or b["y0"] + b["h"] <= a["y0"] + 0.01
                    self.assertTrue(sep_x or sep_y, f"3MF overlap: {a['name']} vs {b['name']}")
        for mf in [ROOT / manifest["master_3mf"], *(ROOT / p["file"] for p in manifest["plates"])]:
            with zipfile.ZipFile(mf) as zf:
                self.assertIsNone(zf.testzip())
                self.assertIn("3D/3dmodel.model", zf.namelist())
                ET.fromstring(zf.read("3D/3dmodel.model"))
        print(f"  CAD & 3MF: 12 STLs valid, 17 parts on 2 A1 plates ({manifest['total_grams_petg']} g PETG, 0 overlaps)")

    def test_02_surface_physics_and_ptfe_bounds(self):
        # Verify non-cardinal PTFE pads stay strictly off X=0 and Y=0 (anti-smudge rules).
        for dx, dy in plot.PTFE_PADS_PAPER:
            self.assertGreaterEqual(abs(dx) - plot.PTFE_PAD_R, 10.0)
            self.assertGreaterEqual(abs(dy) - plot.PTFE_PAD_R, 24.0)

        worst, low, high, min_t_ratio, max_t_ratio = 0.0, 1000.0, 0.0, 10.0, 0.0
        min_jaw_gap = 1000.0
        for pad in (0, 8):
            w, h = 594 + pad, 420 + pad
            for y in range(-pad, h + 1):
                step = 1 if y in (-pad, h) else 5
                xs = range(-pad, w + 1, step) if step == 1 or y % 5 == 0 else ()
                for x in (*xs, -pad, w):
                    p = (x, y)
                    # All 3 PTFE feet (r=5 mm) stay strictly inside 754×580 flush surround.
                    for dx, dy in plot.PTFE_PADS_PAPER:
                        self.assertGreaterEqual(x + dx - plot.PTFE_PAD_R, plot.SURROUND_X[0])
                        self.assertLessEqual(x + dx + plot.PTFE_PAD_R, plot.SURROUND_X[1])
                        self.assertGreaterEqual(y + dy - plot.PTFE_PAD_R, plot.SURROUND_Y[0])
                        self.assertLessEqual(y + dy + plot.PTFE_PAD_R, plot.SURROUND_Y[1])
                    state = plot.belts(p)
                    centre = plot.NOMINAL.payout(plot.CENTRE)
                    low = min(low, *(plot.HOME_TAIL - n + c - 8 for n, c in zip(state, centre)))
                    high = max(high, *(plot.HOME_TAIL - n + c + 38 for n, c in zip(state, centre)))
                    worst = max(worst, math.dist(p, position(state, p)))
                    (_, a), (_, b) = plot.geometry(p)
                    self.assertGreater(min(a, b), math.radians(18))  # >6 GT2 teeth engaged
                    # Live belt clears 40×40 PVC channel inner wall (12 mm inboard, 60 mm below shaft).
                    self.assertGreater(60 / math.tan(max(a, b)) + plot.RADIUS / math.sin(max(a, b)), 22.0)
                    # The arms turn 2.5 mm above the washers. Only the screw heads (r = 2.9 mm at 42.4 / -3.3 mm)
                    # reach into their plane, so the 15 mm wide jaw must pass beside them.
                    low_arm = min(a, b)
                    min_jaw_gap = min(min_jaw_gap, 42.4 * math.sin(low_arm) + 3.3 * math.cos(low_arm) - 7.5 - 2.9)
                    t_a = math.cos(b) / math.sin(a + b)
                    t_b = math.cos(a) / math.sin(a + b)
                    min_t_ratio = min(min_t_ratio, t_a, t_b)
                    max_t_ratio = max(max_t_ratio, t_a, t_b)

        # The sled (8 mm above to 38 mm below the belt end) stays inside the 800 mm channel, 41..841 mm below the shafts.
        self.assertGreater(low, 41.0)
        self.assertLess(high, 841.0)
        self.assertGreater(min_jaw_gap, 3.0)
        self.assertGreater(min_t_ratio, 0.27)
        self.assertLess(worst, 0.01)  # 160 steps/mm rounding

        # 17HM15-0904S: 36 N*cm at 0.9 A, run at 0.75 A -> 30 N*cm. 375 g carriage, 135 g counterweights.
        w_down = plot.NOMINAL.carriage_kg * 9.81 * math.cos(math.radians(8))
        f_cw = 0.135 * 9.81 * math.cos(math.radians(8))
        t_peak = max_t_ratio * w_down + 0.45  # +0.45 N pen drag + accel + friction
        t_min = min_t_ratio * w_down
        net_torque_ncm = max(abs(t_peak - f_cw), abs(f_cw - t_min)) * plot.RADIUS * 0.1
        gross_torque_ncm = t_peak * plot.RADIUS * 0.1
        sf_net = 30.0 / net_torque_ncm
        sf_gross = 30.0 / gross_torque_ncm
        self.assertGreater(sf_net, 12.0)
        self.assertGreater(sf_gross, 9.0)
        print(
            f"  Surface & Physics: err <= {worst:.5f} mm, sled {low:.1f}..{high:.1f} mm, "
            f"17HM15 net SF={sf_net:.1f}x (gross {sf_gross:.1f}x), jaw to screw heads >= {min_jaw_gap:.1f} mm"
        )

    def test_02c_motor_bracket(self):
        # Motor drawing: M3 threads at least 4.5 mm deep, boss 21.95..22.00 mm, holes 31 +/-0.1 mm. M3 x 8 countersunk screws.
        src = (CAD / "parts.py").read_text(encoding="utf-8")
        val = lambda name: float(re.search(rf"(?m)^{name} = ([0-9.]+)", src).group(1))  # noqa: E731
        plate, seat = map(float, re.search(r"(?m)^plate_t, bolt_seat = ([0-9.]+), ([0-9.]+)", src).groups())
        rim = float(re.search(r"(?m)^mount_rim, mount_cham = ([0-9.]+)", src).group(1))
        leg, _, wall = map(float, re.search(r"(?m)^mount_leg, mount_col, mount_wall = ([0-9.]+), ([0-9.]+), ([0-9.]+)", src).groups())
        self.assertTrue(3.0 <= 8.0 - seat <= 4.5 - 0.3)       # enough thread, never touching the bottom
        self.assertGreaterEqual(rig.MOTOR_FACE - rim - (rig.BELT_Z + 3.0), 3.0)  # rim above the belt edge
        self.assertGreaterEqual(6.5 - plate, 1.0)             # pulley hub starts 6.5 mm from the motor face
        # The same bracket is mirrored for the right side: both half walls must miss both belt runs on both sides.
        start, half, reach = val("wing"), wall / 2, 1e9
        for x in range(-8, 603, 10):
            for y in (*range(-8, 429, 12), rig.DOCK[1]):
                for side, s in ((0, -1), (1, 1)):
                    path = [((px - s * rig.MOTOR_X) * s, py - rig.MOTOR_Y) for px, py in rig.belt_path(side, (x, y))]
                    (ax, ay), (bx, by) = path[-2:]        # +x points outward, -x toward the sheet
                    reach = min(reach, start - (ay + (by - ay) * (-leg + half - ax) / (bx - ax)))
                    reach = min(reach, start - rig.RADIUS)
        self.assertGreater(reach, 5.0)
        mn, mx, _ = load_stl_bounds_vol(CAD / "stl/mount.stl")
        self.assertLess(mx[0] - mn[0], 2 * (rig.BOARD_W / 2 - rig.MOTOR_X))  # stays on the board
        self.assertAlmostEqual(mx[2] - mn[2], rig.MOTOR_FACE, places=2)
        self.assertTrue((CAD / "gauge/motor_fit_gauge.stl").is_file())
        print(f"  Motor bracket: M3x8 goes {8.0 - seat:.0f} mm into the motor, half walls miss the belts by {reach:.1f} mm on both sides")

    def test_02a_rocker_and_two_pens(self):
        # The servo timer counts in 64 us ticks: 15..31 for S0..S255 (see polargraph_a2_servo.patch).
        ticks = {k: 15 + 16 * v / 255 for k, v in {0: plot.PEN_UP_S, **plot.PEN_DOWN_S}.items()}
        self.assertEqual({k: int(v) for k, v in ticks.items()}, {0: 23, 1: 19, 2: 27})
        for v in ticks.values():  # away from a tick border, so rounding cannot change the position
            self.assertTrue(0.2 < v % 1 < 0.8, ticks)
        left, right = rig.lifts(rig.rocker_deg(0))
        self.assertAlmostEqual(left, right, places=6)
        self.assertGreater(left, 6.0)
        for pen in (1, 2):
            lift = dict(zip((1, 2), rig.lifts(rig.rocker_deg(pen))))
            self.assertLessEqual(lift[pen], 0.0)           # this pen rests on the paper by its own weight
            self.assertGreater(lift[3 - pen], left)        # and the other one is well clear

    def test_02b_belt_model_dock_and_calibration(self):
        # Parabolic sag + stretch in plot.py vs an exact catenary, over the sheet and the dock.
        worst, sag = 0.0, 0.0
        dock = true_belt(plot.DOCK)
        rigid = replace(plot.NOMINAL, belt_kg_m=1e-9, belt_ea=1e12)
        for x in range(-8, 603, 61):
            for y in range(-8, 429, 62):
                exact = [n - d for n, d in zip(true_belt((x, y)), dock)]
                model = plot.NOMINAL.payout((x, y))
                worst = max(worst, *(abs(a - b) for a, b in zip(exact, model)))
                sag = max(sag, math.dist((x, y), plot.NOMINAL.locate(rigid.payout((x, y)), (x, y))))
        self.assertLess(worst, 0.005)
        self.assertGreater(sag, 0.2)  # what the old rigid-belt model got wrong
        # The dock clears a carriage (r = 58 mm) drawing 8 mm below the sheet edge.
        crescent_top = plot.DOCK[1] + 61 * math.cos(math.radians(50))
        self.assertGreater(crescent_top - (420 + 8 + 58), 12.0)
        self.assertGreaterEqual(crescent_top, plot.SURROUND_Y[1])
        # Calibration recovers a badly built wall from exact tape readings.
        real = replace(plot.NOMINAL, span=1001.2, scale=1.0003, dock_left=0.8, dock_right=-0.6,
                       sheet_dx=0.5, sheet_dy=-0.7, sheet_rot=0.001)
        marks = calibrate.plotted(real, plot.NOMINAL)
        rows = [("dist", a, b, math.dist(marks[a], marks[b])) for a, b in calibrate.PAIRS]
        rows += [(k, n, None, calibrate.predict(marks, k, n, None)) for k, n in (("left", 1), ("top", 1), ("top", 3), ("left", 7))]
        fitted = calibrate.fit(rows)
        def worst_error(m):
            return max(math.dist(p, real.locate(m.payout(p), p)) for p in plot.GRID)
        before, after = worst_error(plot.NOMINAL), worst_error(fitted)
        self.assertGreater(before, 1.0)
        self.assertLess(after, 0.08)
        print(f"  Belt model vs exact catenary: {worst:.4f} mm; ignored sag+stretch was {sag:.2f} mm; "
              f"calibration {before:.2f} -> {after:.2f} mm")

    def test_03_jobs_and_white_ink_anti_smudge(self):
        job_cfgs = {
            "01_dry": dict(dry=True, bleed=8, travel=18),
            "02_grid": dict(draw=16, travel=55, anti_smudge=False),
            "03_return": dict(draw=16, travel=55, anti_smudge=False),
            "04_detail": dict(draw=12, travel=55, anti_smudge=True, dry_time=25.0),
            "05_pens": dict(draw=12, travel=55, anti_smudge=True, dry_time=25.0),
        }
        worst = 0.0
        for name, cfg in job_cfgs.items():
            svg = FW / f"{name}.svg"
            strokes = list(plot.read_svg(svg))
            if name == "02_grid":
                self.assertEqual(strokes[0], [(0, 0), (594, 0), (594, 420), (0, 420), (0, 0)])
            text = (FW / "gcode_tests" / f"{name}.gcode").read_text(encoding="ascii")
            self.assertEqual(text, plot.compile_job(strokes, **cfg), f"Stale G-code: {name}")
            self.assertTrue(text.endswith("M2\n"))
            if cfg.get("dry"):
                self.assertEqual(sum(text.count(f"M3 S{s}\n") for s in plot.PEN_DOWN_S.values()), 0)

            # Verify every move endpoint & midpoint stays within <0.025 mm of target chord.
            for p, mid, q, down, t0, t1 in simulate(text, "grbl-servo"):
                ideal = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                worst = max(worst, math.dist(ideal, mid))
                self.assertGreaterEqual(t1, t0)

            # Pens never alternate: all pen 1 strokes come first.
            used = [down for *_, down, _, _ in simulate(text, "grbl-servo") if down]
            self.assertEqual(used, sorted(used))
            self.assertEqual(set(used), {1, 2} if name == "05_pens" else set() if cfg.get("dry") else {1})

            # Verify zero wet-ink PTFE foot collisions (<25.0 s) on both white-ink jobs!
            if cfg.get("anti_smudge"):
                # True distance from foot centre to ink points, both sampled every 1 mm (0.5 mm safety margin).
                ink = {}
                min_age = float("inf")
                reach = plot.PTFE_PAD_R + 0.5
                near = [(i, j) for i in range(-6, 7) for j in range(-6, 7) if math.hypot(i, j) <= reach + 1.5]
                for p, _, q, down, t0, t1 in simulate(text, "grbl-servo"):
                    nsteps = max(1, math.ceil(math.dist(p, q)))
                    for k in range(1, nsteps + 1):
                        frac = k / nsteps
                        cx = p[0] + (q[0] - p[0]) * frac
                        cy = p[1] + (q[1] - p[1]) * frac
                        ct = t0 + (t1 - t0) * frac
                        for dx, dy in plot.PTFE_PADS_PAPER:
                            fx, fy = cx + dx, cy + dy
                            gx, gy = math.floor(fx), math.floor(fy)
                            for i, j in near:
                                spot = ink.get((gx + i, gy + j))
                                if spot and ct - spot[0] < min_age and math.hypot(fx - spot[1], fy - spot[2]) <= reach:
                                    min_age = ct - spot[0]
                        if down:
                            ink[(math.floor(cx), math.floor(cy))] = (ct, cx, cy)
                self.assertGreaterEqual(min_age, 25.0, f"Wet white-ink smudge risk: min age {min_age:.1f} s")
                print(f"  White-ink anti-smudge ({name}): min ink age at ANY PTFE foot touch = {min_age:.1f} s (>= 25.0 s)")

        self.assertLess(worst, 0.025)
        # Verify optional FluidNC controller mode & double-pass work cleanly.
        fl = plot.compile_job([[(10, 10), (100, 10)]], controller="fluidnc")
        self.assertIn("G53 G1 Z-3 F1800", fl)
        self.assertEqual({down for *_, down, _, _ in simulate(fl, "fluidnc")}, {0, 1})
        dp = plot.compile_job([[(10, 10), (100, 10)]], double_pass=True)
        self.assertEqual(dp.count(f"M3 S{plot.PEN_DOWN_S[1]}\n"), 2)
        print(f"  Five GRBL-servo jobs + FluidNC + double-pass: max midpoint chord err = {worst:.5f} mm")

    def test_03b_pen_2_selection_and_offset(self):
        head = '<svg width="594mm" height="420mm" viewBox="0 0 594 420" fill="none" stroke="white">'
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "two.svg"
            src.write_text(head + '<line x1="10" y1="10" x2="50" y2="10" stroke="#FFC531"/>'
                           '<line x1="10" y1="20" x2="50" y2="20"/>'
                           '<g data-pen="2"><line x1="10" y1="30" x2="50" y2="30"/></g></svg>')
            self.assertEqual([s.pen for s in plot.read_svg(src)], [1, 1, 2])
            both = list(plot.read_svg(src, pen2=["#ffc531"]))
            self.assertEqual([s.pen for s in both], [2, 1, 2])
            with self.assertRaises(ValueError):
                list(plot.read_svg(src, pen2=["#123456"]))
            src.write_text(head + '<line data-pen="3" x1="0" y1="0" x2="9" y2="9"/></svg>')
            with self.assertRaises(ValueError):
                list(plot.read_svg(src))
            bad = Path(tmp) / "machine.json"
            bad.write_text('{"pen2_dx": 3.5}')
            with self.assertRaises(ValueError):
                plot.Machine.load(bad)
        # Pen 2 writes 0.6 / -0.4 mm away from pen 1. With that stored, its ink lands on the drawing.
        off = (0.6, -0.4)
        job = plot.compile_job(both, machine=replace(plot.NOMINAL, pen2_dx=off[0], pen2_dy=off[1]))
        ends = {1: [], 2: []}
        for _, _, q, down, _, _ in simulate(job):
            if down:
                ends[down].append(q)
        self.assertLess(max(abs(y - 20) for _, y in ends[1]), 0.02)
        ink = [(x + off[0], y + off[1]) for x, y in ends[2]]
        self.assertLess(max(min(abs(y - 10), abs(y - 30)) for _, y in ink), 0.02)
        self.assertAlmostEqual(max(x for x, _ in ink), 50.0, delta=0.02)

    def test_04_compensation_guards_and_firmware(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "measure.csv"
            src.write_text(
                "x_mm,y_mm,dx_mm,dy_mm\n"
                + "".join(f"{x},{y},{x / 594},{-y / 420}\n" for x, y in plot.GRID)
            )
            correct = plot.load_map(src)
            self.assertEqual(correct((222.75, 52.5)), (222.375, 52.625))
            job = plot.compile_job([[(0, 0), (594, 420)]], correct=correct)
            self.assertLess(math.dist(list(simulate(job))[-1][2], plot.DOCK), 1e-6)
            for problem in ("nan", "2.1", ""):
                src.write_text(f"x_mm,y_mm,dx_mm,dy_mm\n0,0,{problem},0\n")
                with self.assertRaises(ValueError):
                    plot.load_map(src)
            for tag in ("<text/>", "<image/>", '<g transform="scale(2)"/>', '<path fill="black"/>'):
                src.write_text('<svg width="594mm" height="420mm" viewBox="0 0 594 420">' + tag + "</svg>")
                with self.assertRaises(ValueError):
                    list(plot.read_svg(src))
        for bad in ((-0.01, 0), (200, 421), (595, 3), (math.nan, 0), (0, math.inf)):
            with self.assertRaises(ValueError):
                plot.compile_job([[(0, 0), bad]])
        with self.assertRaises(ValueError):
            plot.compile_job([[(0, 0), (603, 0)]], bleed=9)
        with self.assertRaises(ValueError):
            plot.belts((603, 0))

        # Servo firmware: the patch and the ready hex agree with plot.py, plus EEPROM settings + optional FluidNC config.
        servo = FW / "grbl_servo"
        patch = (servo / "polargraph_a2_servo.patch").read_text(encoding="utf-8")
        for name, value in (("SHORT", 15), ("LONG", 31), ("REST", 23)):
            self.assertRegex(patch, rf"\n\+#define RC_SERVO_{name}\s+{value}\s")
        size = 0
        lines = (servo / "grbl_polargraph_a2_uno.hex").read_text(encoding="ascii").split()
        for line in lines:
            record = bytes.fromhex(line[1:])
            self.assertEqual((line[0], sum(record) % 256), (":", 0))
            size += record[0] if record[3] == 0 else 0
        self.assertEqual(lines[-1], ":00000001FF")
        self.assertLess(size, 32256)  # Uno flash without the bootloader
        self.assertIn("GNU GENERAL PUBLIC LICENSE", (servo / "COPYING").read_text(encoding="utf-8"))
        self.assertIn("vankesteren/grbl-servo", (servo / "README.md").read_text(encoding="utf-8"))
        ee = (FW / "grbl_settings_polargraph_a2.gcode").read_text(encoding="utf-8")
        for setting in ("$1=255", "$30=255", "$32=0", "$100=160.000", "$101=160.000", "$120=180.0"):
            self.assertIn(setting, ee)
        cfg = (FW / "config.yaml").read_text(encoding="utf-8")
        self.assertIn("Cartesian:", cfg)

    def test_04b_decorative_frame_stays_clear(self):
        # The frame is an add-on: the plotter's own sources must not know about it, and it must miss every part.
        for src in (FW / "plot.py", FW / "calibrate.py", CAD / "parts.py", BOM / "bom.csv"):
            self.assertNotRegex(src.read_text(encoding="utf-8"), r"\bTRIM\b|[Dd]ecorative frame", src.name)
        k, half_w, half_h = rig.TRIM, rig.BOARD_W / 2, rig.BOARD_H / 2
        inner_x, inner_y, front = half_w + k["gap"], half_h + k["gap"], k["t"] - rig.BOARD_T
        self.assertGreaterEqual(k["gap"], 5.0)
        gap = 1e9
        for x in range(0, 595, 27):
            for y in (*range(0, 421, 20), rig.DOCK[1]):
                for px, py, pz in rig.servo_loop((x, y)):
                    if abs(px) > inner_x - 5 or abs(py) > inner_y - 5:
                        gap = min(gap, pz - front)
        self.assertGreater(gap, 20.0)  # the free servo lead swings in front of the bottom slat
        for name, wire in rig.WIRES.items():
            for x, y, z in wire["pts"]:
                if y > inner_y - wire["r"] and -rig.BOARD_T <= z <= front:
                    self.assertIn(name, ("usb", "psu"))
                    self.assertTrue(k["slot"][0] + 5 < x - wire["r"] and x + wire["r"] < k["slot"][1] - 5, name)
                    self.assertLess(y + wire["r"], inner_y + k["slot_d"] - 3)
        # Motor caps rest on the bracket plate, on the far side from the belt, and clear the channels below.
        mn, mx, _ = load_stl_bounds_vol(CAD / "decor/motor_cap.stl")
        self.assertGreater(rig.MOTOR_FACE, rig.BELT_Z + 3.0 + 10.0)
        self.assertGreater(mx[2] - mn[2], 40.0 + 3.0)  # motor body plus an air gap
        self.assertGreater(rig.MOTOR_Y - (mx[0] - mn[0]) / 2, rig.DUCT_Y + rig.DUCT_L / 2 + 5.0)
        # Electronics tray (160 x 90 mm): the right belt must pass below it at every carriage position.
        left, right, low = rig.TRAY_X - 80, rig.TRAY_X + 80, rig.TRAY_Y - 45
        belt = 1e9
        for x in range(-8, 603, 10):
            for y in (*range(-8, 429, 12), rig.DOCK[1]):
                (x0, y0), (x1, y1) = rig.belt_path(1, (x, y))[-2:]
                for px in (left, right):
                    if min(x0, x1) <= px <= max(x0, x1):
                        belt = min(belt, low - (y0 + (y1 - y0) * (px - x0) / (x1 - x0)))
        self.assertGreater(belt, 8.0)
        print(f"  Electronics at the upper right: belts pass at least {belt:.0f} mm below the tray")
        print(f"  Decorative frame: {k['gap']:.0f} mm gap, servo lead passes {gap:.0f} mm in front, USB and 12 V inside the slot")

    def test_05_bom_svgs_and_site_links(self):
        # BOM CSV arithmetic == BOM_Poland.md == polargraph-a2-data.js
        total = 0.0
        with (BOM / "bom.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 17)
        for r in rows:
            calc = round(float(r["qty"]) * float(r["est_unit_pln"]), 2)
            self.assertAlmostEqual(calc, float(r["est_total_pln"]), places=2, msg=r["part_id"])
            total += float(r["est_total_pln"])
        total = round(total, 2)
        self.assertAlmostEqual(total, 510.70, places=2)
        bom_md = (BOM / "BOM_Poland.md").read_text(encoding="utf-8")
        self.assertIn("510.70 PLN", bom_md)

        # Valid XML for all Polargraph SVGs
        for svg_path in [
            ROOT / "electronics/polargraph_a2.svg",
            ROOT / "docs/images/polargraph_a2/layout.svg",
            *sorted(FW.glob("0*.svg")),
        ]:
            ET.parse(svg_path)

        # The 3D guide and the film use the same routes: every wire must be in the connection list once,
        # and the exported model must contain every part of the build order.
        guide = ROOT / "assets/polargraph3d"
        scene = json.loads((guide / "scene.json").read_text(encoding="utf-8"))
        glb = (guide / "scene.glb").read_bytes()
        self.assertEqual(len(glb), scene["bytes"])
        nodes = {n["name"] for n in json.loads(glb[20:20 + int.from_bytes(glb[12:16], "little")])["nodes"]}
        self.assertLessEqual(set(scene["parts"]) - {"belt_screws"}, nodes)
        self.assertEqual(sorted(r["wire"] for c in scene["cables"] for r in c["rows"]), sorted(scene["wires"]))
        by_colour = {r["colour"][0]: r["end"][0] for c in scene["cables"] if c["id"] == "servo" for r in c["rows"]}
        self.assertIn("OUT+", by_colour["red"])
        self.assertIn("D11", by_colour["orange"])

        # Images named in the site data must exist.
        data = (ROOT / "assets/polargraph-a2-data.js").read_text(encoding="utf-8")
        for ref in set(re.findall(r'"(docs/images/[^"]+|assets/polargraph3d/[^"#]+|cad/[^"]+|firmware/[^"]+|electronics/[^"]+)[#"]', data)):
            self.assertTrue((ROOT / ref).exists(), ref)
        for lang in ("en", "pl"):
            self.assertTrue((ROOT / f"docs/images/polargraph_a2/build_{lang}.mp4").is_file())

        # Check HTML pages + local relative links exist in repo root & _site/
        for base in (ROOT, ROOT / "_site"):
            for page in ("polargraph-a2.html", "polargraph-a2-instructions.html"):
                html = (base / page).read_text(encoding="utf-8")
                for ref in re.findall(r'(?:href|src)="([^"]+)"', html):
                    if ref.startswith(("http", "#", "mailto:")):
                        continue
                    clean = ref.split("?")[0].split("#")[0]
                    self.assertTrue((base / clean).exists(), f"Broken link in {base/page}: {ref}")
        print(f"  BOM ({total:.2f} PLN), 7 SVGs & _site Polargraph pages: all links & totals valid")


if __name__ == "__main__":
    unittest.main()
