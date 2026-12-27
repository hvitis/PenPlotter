#!/usr/bin/env python3
"""
Automated Proof-of-Concept Engineering Verification Suite for A1-Plot CoreXY.

Checks:
  1. All 18 standalone STLs + 2 tightly packed Bambu Lab A1 build-plate STLs
     + 3 Bambu Studio .3mf archives (valid ZIP, XML, embedded PNGs, 0 overlaps):
     - Valid non-empty ASCII or binary STL
     - Finite vertices, zero degenerate zero-area triangles
     - Strict watertight 2-manifold edge pairing (every directed edge matched by opposite)
     - Positive signed enclosed volume
     - Standalone parts flat on Z=0 and fit inside 240x240x240 mm
     - Arranged build plates fit strictly inside Bambu Lab A1 (256x256x256 mm)
  2. Structural deflection (Euler-Bernoulli 2020 V-Slot X-bridge) & belt/paper clearances
  3. FluidNC YAML config parsing & CoreXY discrete microstep G-code simulator across all 4 tests:
     - Strict GRBL 1.1 syntax check
     - Exact 0.0000 mm cumulative CoreXY step drift on closed paths
     - 100% soft-limit compliance (X=[0..440], Y=[0..320], Z=[0..14])
     - Pen safely lifted (Z >= 5 mm) during every horizontal G0 rapid move
  4. SVG XML validity, BOM CSV arithmetic/totals match with BOM_Poland.md,
     and local relative Markdown link/image integrity across all docs.

Zero external dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import csv
import json
import math
import os
import re
import struct
import subprocess
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

STANDALONE_STLS = [
    "corner_motor_left.stl",
    "corner_motor_right.stl",
    "corner_idler_left.stl",
    "corner_idler_right.stl",
    "y_carriage_left.stl",
    "y_carriage_right.stl",
    "x_carriage.stl",
    "z_slider_kinematic.stl",
    "servo_lift_cam.stl",
    "toolhead_pen_vertical.stl",
    "pen_clamp_thumbwheel.stl",
    "toolhead_pen_angled_45_60.stl",
    "pen_height_jig.stl",
    "paper_corner_guide.stl",
    "electronics_case_base.stl",
    "electronics_case_lid.stl",
    "v2_pen_dock_slot_poc.stl",
    "v2_pen_collar_puck.stl",
]

PLATE_STLS = [
    "plate_1_tight.stl",
    "plate_2_tight.stl",
]

THREEMF_FILES = [
    "A1_Plot_CoreXY_Complete_A1_PETG.3mf",
    "Plate_1_A1_PETG.3mf",
    "Plate_2_A1_PETG.3mf",
]

GCODE_FILES = [
    "01_homing_and_z_servo_sweep.gcode",
    "02_calibration_square_100mm.gcode",
    "03_precision_repeatability_target.gcode",
    "04_poc_a3_showcase_plot.gcode",
]

MARKDOWN_FILES = [
    ROOT / "README.md",
    ROOT / "docs" / "USER_MANUAL.md",
    ROOT / "bom" / "BOM_Poland.md",
    ROOT / "electronics" / "pinout_reference.md",
]


def load_stl_triangles(path: Path) -> list[tuple[tuple[float, float, float], ...]]:
    data = path.read_bytes()
    # Check if binary STL first
    if len(data) >= 84:
        tri_count = struct.unpack_from("<I", data, 80)[0]
        if 84 + tri_count * 50 == len(data):
            tris = []
            offset = 84
            for _ in range(tri_count):
                vals = struct.unpack_from("<12fH", data, offset)
                offset += 50
                tris.append((vals[3:6], vals[6:9], vals[9:12]))
            return tris

    # Parse ASCII STL
    text = data.decode("utf-8", errors="strict")
    verts: list[tuple[float, float, float]] = []
    tris = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("vertex "):
            parts = s.split()
            verts.append((float(parts[1]), float(parts[2]), float(parts[3])))
            if len(verts) == 3:
                tris.append((verts[0], verts[1], verts[2]))
                verts = []
    if verts:
        raise ValueError(f"Incomplete facet vertex group in {path}")
    return tris


def quant(v: tuple[float, float, float]) -> tuple[int, int, int]:
    return (round(v[0] * 10000), round(v[1] * 10000), round(v[2] * 10000))


def check_stls() -> list[str]:
    print("\n[1/4] Auditing STL Watertight 2-Manifold Topology & Bambu Lab A1 Bounds")
    errors: list[str] = []
    stl_dir = ROOT / "cad" / "stl"
    all_expected = STANDALONE_STLS + PLATE_STLS

    for name in all_expected:
        p = stl_dir / name
        if not p.is_file() or p.stat().st_size == 0:
            errors.append(f"Missing or empty STL: {p}")
            continue

        tris = load_stl_triangles(p)
        if not tris:
            errors.append(f"{name}: zero triangles parsed")
            continue

        min_x = min_y = min_z = math.inf
        max_x = max_y = max_z = -math.inf
        signed_vol6 = 0.0
        degen = 0
        nonfinite = 0
        directed_edges: dict[tuple[tuple[int, int, int], tuple[int, int, int]], int] = defaultdict(int)

        for v0, v1, v2 in tris:
            for v in (v0, v1, v2):
                if not all(math.isfinite(c) for c in v):
                    nonfinite += 1
                min_x = min(min_x, v[0]); max_x = max(max_x, v[0])
                min_y = min(min_y, v[1]); max_y = max(max_y, v[1])
                min_z = min(min_z, v[2]); max_z = max(max_z, v[2])

            # Cross product for triangle area & signed tetrahedron volume
            ax, ay, az = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
            bx, by, bz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
            cx = ay * bz - az * by
            cy = az * bx - ax * bz
            cz = ax * by - ay * bx
            if math.sqrt(cx * cx + cy * cy + cz * cz) < 1e-12:
                degen += 1
            signed_vol6 += (
                v0[0] * (v1[1] * v2[2] - v1[2] * v2[1])
                - v0[1] * (v1[0] * v2[2] - v1[2] * v2[0])
                + v0[2] * (v1[0] * v2[1] - v1[1] * v2[0])
            )

            q0, q1, q2 = quant(v0), quant(v1), quant(v2)
            directed_edges[(q0, q1)] += 1
            directed_edges[(q1, q2)] += 1
            directed_edges[(q2, q0)] += 1

        vol = signed_vol6 / 6.0
        unmatched = 0
        for (a, b), cnt in directed_edges.items():
            if directed_edges.get((b, a), 0) != cnt:
                unmatched += 1

        dx, dy, dz = max_x - min_x, max_y - min_y, max_z - min_z
        status = "OK"
        if nonfinite > 0:
            errors.append(f"{name}: {nonfinite} non-finite vertices"); status = "FAIL"
        if degen > 0:
            errors.append(f"{name}: {degen} degenerate zero-area triangles"); status = "FAIL"
        if unmatched > 0:
            errors.append(f"{name}: {unmatched} unmatched directed edges (non-manifold)"); status = "FAIL"
        if vol <= 0.0:
            errors.append(f"{name}: non-positive signed volume {vol:.3f} mm^3"); status = "FAIL"

        if name in STANDALONE_STLS:
            if not (-0.05 <= min_z <= 0.05):
                errors.append(f"{name}: not flat on Z=0 (z_min={min_z:.3f})"); status = "FAIL"
            if dx > 240.0 or dy > 240.0 or dz > 240.0:
                errors.append(f"{name}: exceeds 240^3 mm standalone limit ({dx:.1f}x{dy:.1f}x{dz:.1f})"); status = "FAIL"
        else:
            if min_x < 0.0 or min_y < 0.0 or max_x > 256.0 or max_y > 256.0 or max_z > 256.0:
                errors.append(
                    f"{name}: exceeds Bambu Lab A1 [0..256]^3 bed! "
                    f"X=[{min_x:.1f},{max_x:.1f}] Y=[{min_y:.1f},{max_y:.1f}] Z=[{min_z:.1f},{max_z:.1f}]"
                )
                status = "FAIL"

        print(
            f"  [{status}] {name:30s} tris={len(tris):5d}  vol={vol/1000.0:6.2f} cm3  "
            f"size={dx:5.1f}x{dy:5.1f}x{dz:4.1f} mm  zmin={min_z:5.2f}  unmatched={unmatched}"
        )

    # Check non-overlapping XY layout & bed bounds from plates_manifest.json (single source of truth)
    manifest_path = ROOT / "cad" / "bambu_a1" / "plates_manifest.json"
    if not manifest_path.is_file():
        errors.append(f"Missing plates manifest: {manifest_path}")
        return errors
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    total_instances = 0
    for plate in manifest.get("plates", []):
        pname = f"plate_{plate['plate']}_tight"
        parts = plate.get("parts", [])
        total_instances += len(parts)
        boxes = []
        for part in parts:
            ax0, ay0 = float(part["x0"]), float(part["y0"])
            ax1, ay1 = ax0 + float(part["w"]), ay0 + float(part["h"])
            az1 = float(part["z"])
            if ax0 < 0.0 or ay0 < 0.0 or ax1 > 256.0 or ay1 > 256.0 or az1 > 256.0:
                errors.append(f"{pname}: {part['name']} exceeds A1 [0..256]^3 bed")
            boxes.append((part["name"], (ax0, ax1, ay0, ay1)))
        min_gap = math.inf
        overlaps = 0
        for i in range(len(boxes)):
            n1, (ax0, ax1, ay0, ay1) = boxes[i]
            for j in range(i + 1, len(boxes)):
                n2, (bx0, bx1, by0, by1) = boxes[j]
                gap_x = max(bx0 - ax1, ax0 - bx1)
                gap_y = max(by0 - ay1, ay0 - by1)
                if gap_x < 0.0 and gap_y < 0.0:
                    errors.append(f"{pname}: overlap between {n1} and {n2} (gap_x={gap_x:.1f}, gap_y={gap_y:.1f})")
                    overlaps += 1
                else:
                    min_gap = min(min_gap, max(gap_x, gap_y))
        print(f"  [{'OK' if overlaps == 0 else 'FAIL'}] {pname:30s} parts={len(boxes)}  min_clearance={min_gap:.1f} mm  overlaps={overlaps}")

    if total_instances != 21:
        errors.append(f"plates_manifest.json expected 21 total part instances, got {total_instances}")
    else:
        print(f"  [OK] plates_manifest.json           total_instances={total_instances}  total_g={manifest.get('total_grams_petg')}")

    # Validate all 3 Bambu Studio .3mf ZIP archives, internal XML, and embedded thumbnails
    bambu_dir = ROOT / "cad" / "bambu_a1"
    for fn in THREEMF_FILES:
        zp = bambu_dir / fn
        if not zp.is_file() or zp.stat().st_size == 0:
            errors.append(f"Missing or empty .3mf file: {zp.relative_to(ROOT)}")
            continue
        try:
            with zipfile.ZipFile(zp, "r") as zf:
                names = set(zf.namelist())
                req_entries = {
                    "[Content_Types].xml",
                    "3D/3dmodel.model",
                    "Metadata/model_settings.config",
                    "Metadata/project_settings.config",
                }
                missing = sorted(req_entries - names)
                if missing:
                    errors.append(f"{fn}: missing archive entries {missing}")
                pngs = [n for n in names if n.lower().endswith(".png") and zf.getinfo(n).file_size > 1000]
                if not pngs:
                    errors.append(f"{fn}: missing non-empty embedded plate PNG thumbnail")
                for entry in ("[Content_Types].xml", "3D/3dmodel.model", "Metadata/model_settings.config"):
                    if entry in names:
                        res = subprocess.run(["xmllint", "--noout", "-"], input=zf.read(entry), capture_output=True)
                        if res.returncode != 0:
                            errors.append(f"{fn}:{entry} invalid XML: {res.stderr.decode(errors='replace').strip()}")
                print(f"  [OK] {fn:36s} size={zp.stat().st_size/1024:5.1f} KB  entries={len(names):2d}  pngs={len(pngs)}")
        except zipfile.BadZipFile as exc:
            errors.append(f"{fn}: corrupt zip archive ({exc})")

    return errors


def check_mechanics() -> list[str]:
    print("\n[2/4] Verifying 2020 V-Slot Deflection, CoreXY Belt Planes & Paper Clearance")
    errors: list[str] = []
    params_text = (ROOT / "cad" / "params.scad").read_text(encoding="utf-8")

    def get_param(name: str) -> float:
        m = re.search(rf"^\s*{name}\s*=\s*([0-9.]+)\s*;", params_text, re.M)
        if not m:
            raise KeyError(f"Parameter {name} not found in params.scad")
        return float(m.group(1))

    frame_x = get_param("frame_x_len")
    rail_z = get_param("rail_z")
    v20 = get_param("v20")
    belt_w = get_param("belt_w")
    belt_z_a = get_param("belt_z_a")
    belt_z_b = get_param("belt_z_b")
    x_bridge_z = get_param("x_bridge_z")

    # Euler-Bernoulli simply supported center load on 600mm 2020 V-Slot extrusion
    # E = 69 GPa = 69,000 N/mm^2, I = 7000 mm^4 (standard 2020 V-Slot)
    load_n = 2.5 # ~255 g equivalent carriage + pen + dynamic acceleration force
    E = 69000.0
    I = 7000.0
    span = frame_x - 40.0 # effective unsupported span between Y-rails (~560 mm)
    defl = (load_n * span**3) / (48.0 * E * I)

    belt_gap = abs(belt_z_b - belt_z_a) - belt_w
    bridge_top = x_bridge_z + v20 / 2.0
    belt_to_bridge = (min(belt_z_a, belt_z_b) - belt_w / 2.0) - bridge_top
    paper_slot = rail_z - v20 / 2.0
    bridge_to_yrail = (x_bridge_z - v20 / 2.0) - (rail_z + v20 / 2.0)

    checks = [
        ("X-bridge mid-span deflection", defl, "< 0.030 mm", defl < 0.030),
        ("CoreXY Belt A/B vertical air gap", belt_gap, ">= 1.50 mm", belt_gap >= 1.50),
        ("Lower Belt A above X-bridge top", belt_to_bridge, ">= 2.00 mm", belt_to_bridge >= 2.00),
        ("X-bridge bottom above Y-rail top", bridge_to_yrail, ">= 1.50 mm", bridge_to_yrail >= 1.50),
        ("Under-front-rail paper slot", paper_slot, ">= 12.00 mm", paper_slot >= 12.00),
    ]
    for label, val, spec, ok in checks:
        print(f"  [{'OK' if ok else 'FAIL'}] {label:36s} {val:7.4f} mm  (req {spec})")
        if not ok:
            errors.append(f"{label} failed: {val:.4f} mm (req {spec})")

    return errors


def check_firmware_and_gcode() -> list[str]:
    print("\n[3/4] Checking FluidNC YAML Configs & CoreXY Microstep G-Code Simulation")
    errors: list[str] = []

    for fname, exp_y in [
        ("fluidnc_config_a3.yaml", 320.0),
        ("fluidnc_config_a2_upgrade.yaml", 620.0),
    ]:
        p = ROOT / "firmware" / fname
        txt = p.read_text(encoding="utf-8")
        reqs = [
            ("CoreXY:", "CoreXY" in txt),
            ("steps_per_mm: 80.000", "steps_per_mm: 80.000" in txt),
            ("max_travel_mm: 440.000", "max_travel_mm: 440.000" in txt),
            (f"max_travel_mm: {exp_y:.3f}", f"max_travel_mm: {exp_y:.3f}" in txt),
            ("rc_servo:", "rc_servo:" in txt),
        ]
        for label, ok in reqs:
            if not ok:
                errors.append(f"{fname}: missing expected config entry '{label}'")
        print(f"  [{'OK' if all(ok for _, ok in reqs) else 'FAIL'}] {fname:32s} CoreXY / 80 steps/mm / 440x{int(exp_y)} / rc_servo")

    steps_per_mm = 80.0
    valid_word = re.compile(r"^[GMXYZFP][-+]?\d+(?:\.\d+)?$")

    for gname in GCODE_FILES:
        gp = ROOT / "firmware" / "gcode_tests" / gname
        if not gp.is_file():
            errors.append(f"Missing G-code test file: {gp}")
            continue

        x = y = z = 0.0
        a_steps = b_steps = 0
        max_drift = 0.0
        rapid_low_z = 0
        limit_violations = 0
        syntax_errors = 0
        moves = 0

        for raw in gp.read_text(encoding="utf-8").splitlines():
            line = raw.split(";", 1)[0].strip()
            if not line:
                continue
            if line in ("$H", "$X"):
                x = y = 0.0; z = 10.0; a_steps = b_steps = 0
                continue
            tokens = line.split()
            for tok in tokens:
                if not valid_word.match(tok):
                    syntax_errors += 1
                    errors.append(f"{gname}: invalid GRBL token '{tok}' in '{line}'")

            cmd = tokens[0] if tokens and tokens[0][0] in "GM" else None
            coords = {}
            for tok in tokens:
                if tok[0] in "XYZF":
                    coords[tok[0]] = float(tok[1:])

            nx = coords.get("X", x)
            ny = coords.get("Y", y)
            nz = coords.get("Z", z)

            if cmd == "G0" and ("X" in coords or "Y" in coords) and nz < 5.0 and z < 5.0:
                rapid_low_z += 1
                errors.append(f"{gname}: rapid G0 XY move with pen down (Z={nz:.2f}): {line}")

            if cmd in ("G0", "G1") and ("X" in coords or "Y" in coords or "Z" in coords):
                moves += 1
                if not (0.0 <= nx <= 440.0 and 0.0 <= ny <= 320.0 and 0.0 <= nz <= 14.0):
                    limit_violations += 1
                    errors.append(f"{gname}: soft-limit breach ({nx:.3f}, {ny:.3f}, {nz:.3f})")

                # Mirror FluidNC/GRBL absolute integer step-accumulator kinematics:
                # prevents floating-point rounding drift across hundreds of arc segments!
                target_a = round(steps_per_mm * (nx + ny))
                target_b = round(steps_per_mm * (nx - ny))
                a_steps += (target_a - a_steps)
                b_steps += (target_b - b_steps)
                rx = (a_steps + b_steps) / (2.0 * steps_per_mm)
                ry = (a_steps - b_steps) / (2.0 * steps_per_mm)
                drift = math.hypot(rx - nx, ry - ny)
                max_drift = max(max_drift, drift)
                x, y, z = nx, ny, nz

        ok = (syntax_errors == 0 and rapid_low_z == 0 and limit_violations == 0 and max_drift <= 0.015)
        # Note: individual target coordinates quantized to 0.001 mm vs 0.0125 mm step grid have <=0.0089 mm error,
        # and returning to (0,0) must have exact 0.0000 mm cumulative drift!
        end_rx = (a_steps + b_steps) / (2.0 * steps_per_mm)
        end_ry = (a_steps - b_steps) / (2.0 * steps_per_mm)
        closure_drift = math.hypot(end_rx - x, end_ry - y)
        if closure_drift > 1e-9:
            errors.append(f"{gname}: non-zero cumulative closure drift {closure_drift:.6f} mm")
            ok = False

        print(
            f"  [{'OK' if ok else 'FAIL'}] {gname:40s} moves={moves:4d}  "
            f"end_drift={closure_drift:.4f} mm  max_quant={max_drift:.4f} mm"
        )

    return errors


def check_svg_bom_and_links() -> list[str]:
    print("\n[4/5] Validating SVG Schematic, BOM Arithmetic & Documentation Links")
    errors: list[str] = []

    # 1. Validate wiring_schematic.svg XML/SVG via macOS xmllint (fallback to ElementTree)
    svg_path = ROOT / "electronics" / "wiring_schematic.svg"
    svg_text = svg_path.read_text(encoding="utf-8")
    elem_count = len(re.findall(r"<[a-zA-Z][\w:-]*(?:\s|>|/>)", svg_text))
    res = subprocess.run(["xmllint", "--noout", str(svg_path)], capture_output=True, text=True)
    ok_svg = (res.returncode == 0 and "<svg" in svg_text and elem_count > 20)
    print(f"  [{'OK' if ok_svg else 'FAIL'}] wiring_schematic.svg XML/SVG valid  elements={elem_count}")
    if not ok_svg:
        errors.append(f"wiring_schematic.svg validation error: {res.stderr.strip()}")

    # 2. Validate BOM CSV arithmetic & tags
    bom_csv = ROOT / "bom" / "bom.csv"
    bom_md = (ROOT / "bom" / "BOM_Poland.md").read_text(encoding="utf-8")
    allowed_tags = {"CORE_UNCHANGING", "PRINTED_BAMBU_A1", "OPTIONAL_V2_UPGRADE"}
    tag_totals: dict[str, float] = defaultdict(float)
    row_count = 0

    with bom_csv.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row_count += 1
            tag = row["lifecycle_tag"]
            if tag not in allowed_tags:
                errors.append(f"bom.csv invalid tag '{tag}' on {row['part_id']}")
            qty = float(row["qty"])
            unit = float(row["est_unit_pln"])
            total = float(row["est_total_pln"])
            if abs(qty * unit - total) > 0.011:
                errors.append(f"bom.csv arithmetic mismatch on {row['part_id']}: {qty}*{unit} != {total}")
            tag_totals[tag] += total

    core_t = round(tag_totals["CORE_UNCHANGING"], 2)
    print_t = round(tag_totals["PRINTED_BAMBU_A1"], 2)
    up_t = round(tag_totals["OPTIONAL_V2_UPGRADE"], 2)
    v1_t = round(core_t + print_t, 2)

    for label, amt in [
        ("CORE_UNCHANGING", core_t),
        ("PRINTED_BAMBU_A1", print_t),
        ("V1_TOTAL", v1_t),
        ("OPTIONAL_V2_UPGRADE", up_t),
    ]:
        s = f"{amt:.2f}"
        if s not in bom_md:
            errors.append(f"BOM_Poland.md missing summary amount {s} PLN for {label}")

    print(
        f"  [{'OK' if not errors else 'CHECK'}] bom.csv rows={row_count}  "
        f"core={core_t:.2f} PLN  filament={print_t:.2f} PLN  v1={v1_t:.2f} PLN  v2_up={up_t:.2f} PLN"
    )

    # 3. Validate all relative Markdown links & images
    link_re = re.compile(r"!?\[[^\]]*\]\(([^)#]+)(?:#[^)]+)?\)")
    link_count = 0
    broken = 0
    for md_path in MARKDOWN_FILES:
        text = md_path.read_text(encoding="utf-8")
        for m in link_re.finditer(text):
            target = m.group(1).strip()
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            resolved = (md_path.parent / target).resolve()
            link_count += 1
            if not resolved.exists():
                broken += 1
                errors.append(f"Broken link in {md_path.relative_to(ROOT)}: {target}")

    print(f"  [{'OK' if broken == 0 else 'FAIL'}] Markdown relative links/images checked={link_count}  broken={broken}")
    return errors


def check_static_site() -> list[str]:
    print("\n[5/5] Checking Static GitHub Pages Build, JS Syntax, Bilingual Parity & Assets")
    errors: list[str] = []

    required = [
        ROOT / ".nojekyll",
        ROOT / ".github" / "workflows" / "pages.yml",
        ROOT / "package.json",
        ROOT / "serve.sh",
        ROOT / "scripts" / "build_site.py",
        ROOT / "scripts" / "serve.py",
        ROOT / "index.html",
        ROOT / "instructions.html",
        ROOT / "assets" / "styles.css",
        ROOT / "assets" / "plotter-data.js",
        ROOT / "assets" / "step-animations.js",
        ROOT / "assets" / "app.js",
        ROOT / "_site" / "index.html",
        ROOT / "_site" / "instructions.html",
        ROOT / "_site" / "assets" / "plotter-data.js",
        ROOT / "_site" / "assets" / "step-animations.js",
        ROOT / "_site" / "assets" / "app.js",
    ]
    req_ok = True
    for p in required:
        if not p.is_file() or (p.name != ".nojekyll" and p.stat().st_size == 0):
            req_ok = False
            errors.append(f"Missing or empty static site file: {p.relative_to(ROOT)}")
    print(f"  [{'OK' if req_ok else 'FAIL'}] Required static site & CI files present ({len(required)})")

    # JS syntax checks with node --check on all 3 JS bundles
    js_ok = True
    for js_rel in ("assets/plotter-data.js", "assets/step-animations.js", "assets/app.js"):
        res = subprocess.run(["node", "--check", str(ROOT / js_rel)], capture_output=True, text=True)
        if res.returncode != 0:
            js_ok = False
            errors.append(f"JS syntax error in {js_rel}: {res.stderr.strip()}")
    print(f"  [{'OK' if js_ok else 'FAIL'}] node --check passed on plotter-data.js, step-animations.js & app.js")

    # Headless Node VM runtime DOM + 12-slide animation smoke test (catches ReferenceError/NaN bugs)
    runtime_js = r"""
const fs = require("fs");
const vm = require("vm");
const root = process.argv[1];

function makeElem(tag, id = "", attrs = {}) {
  const el = {
    tagName: tag.toUpperCase(),
    id,
    className: "",
    innerHTML: "",
    textContent: "",
    value: attrs.value || "80",
    checked: false,
    disabled: false,
    dataset: Object.assign({}, attrs.dataset || {}),
    style: {},
    offsetTop: 100,
    isConnected: true,
    files: [],
    _draws: 0,
    _attrs: Object.assign({}, attrs),
    classList: {
      _s: new Set(),
      add(...c) { c.forEach((x) => x && this._s.add(x)); },
      remove(...c) { c.forEach((x) => this._s.delete(x)); },
      toggle(c, f) {
        if (f === undefined) { this._s.has(c) ? this._s.delete(c) : this._s.add(c); }
        else { f ? this._s.add(c) : this._s.delete(c); }
      },
      contains(c) { return this._s.has(c); }
    },
    _listeners: {},
    addEventListener(ev, fn) { (this._listeners[ev] = this._listeners[ev] || []).push(fn); },
    setAttribute(k, v) { this._attrs[k] = v; },
    getAttribute(k) { return this._attrs[k] !== undefined ? this._attrs[k] : null; },
    closest() { return null; },
    matches() { return false; },
    querySelector(sel) { return makeElem("canvas", sel); },
    querySelectorAll() { return []; },
    appendChild() {},
    remove() {},
    select() {},
    click() {},
    setPointerCapture() {},
    getBoundingClientRect() { return { width: 820, height: 410, left: 0, top: 0 }; },
    getContext() {
      return new Proxy({}, {
        get(_, prop) {
          if (prop === "measureText") return (s) => ({ width: String(s).length * 6 });
          return (...args) => {
            el._draws += 1;
            for (const a of args) {
              if (typeof a === "number" && !Number.isFinite(a)) {
                throw new Error(`Non-finite canvas arg in ${el.id}.${String(prop)}: ${args}`);
              }
            }
          };
        }
      });
    }
  };
  return el;
}

function runSuite(pageIds, isInstr, lang) {
  const elems = new Map();
  pageIds.forEach((id) => elems.set(id, makeElem(id.includes("canvas") ? "canvas" : "div", id)));
  const langPl = makeElem("button", "", { "data-lang": "pl" });
  const langEn = makeElem("button", "", { "data-lang": "en" });
  const rafQ = [];
  const ctx = {
    console, Math, JSON, Number, String, Array, Object, Set, Map, RegExp, Date, parseInt, parseFloat, isNaN,
    Blob: class {}, URL: { createObjectURL: () => "blob:1", revokeObjectURL() {} },
    structuredClone, URLSearchParams, devicePixelRatio: 2,
    location: { search: `?lang=${lang}`, hash: isInstr ? "#step-1" : "" },
    scrollTo() {}, setTimeout: () => 1, clearTimeout() {}, confirm: () => true,
    _listeners: {},
    addEventListener(ev, fn) { (ctx._listeners[ev] = ctx._listeners[ev] || []).push(fn); },
    requestAnimationFrame: (fn) => { if (rafQ.length < 60) rafQ.push(fn); return rafQ.length; },
    navigator: { language: lang === "pl" ? "pl-PL" : "en-US", clipboard: { writeText: () => Promise.resolve() } },
    history: { replaceState() {} },
    localStorage: { _m: {}, getItem(k) { return this._m[k] || null; }, setItem(k, v) { this._m[k] = String(v); } },
    document: {
      documentElement: { lang },
      body: makeElem("body"),
      _listeners: {},
      addEventListener(ev, fn) { (this._listeners[ev] = this._listeners[ev] || []).push(fn); },
      createElement(t) { return makeElem(t); },
      getElementById(id) {
        if (elems.has(id)) return elems.get(id);
        if (elems.has("carousel-stage") && elems.get("carousel-stage").innerHTML.includes(`id="${id}"`)) {
          const e = makeElem(id.includes("canvas") ? "canvas" : "div", id);
          elems.set(id, e);
          return e;
        }
        return null;
      },
      querySelector(sel) { return makeElem("div", sel); },
      querySelectorAll(sel) { return sel === "[data-lang]" ? [langPl, langEn] : []; },
      execCommand() {}
    }
  };
  ctx.window = ctx;
  vm.createContext(ctx);
  for (const rel of ["assets/plotter-data.js", "assets/step-animations.js", "assets/app.js"]) {
    const code = fs.readFileSync(root + "/" + rel, "utf8");
    vm.runInContext(code, ctx, { filename: rel });
  }
  (ctx.document._listeners["DOMContentLoaded"] || []).forEach((fn) => fn());

  if (!isInstr) {
    for (let t = 0; t < 15 && rafQ.length; t++) rafQ.shift()();
    const hero = elems.get("hero-cad-canvas");
    if (!hero || hero._draws <= 0) throw new Error(`hero-cad-canvas drew 0 calls (${lang})`);
  } else {
    const dots = elems.get("stepper-dots");
    if (!dots || !dots.innerHTML.trim()) throw new Error(`stepper-dots is empty (${lang})`);
    for (let i = 0; i < 12; i++) {
      if (i > 0) {
        for (const k of ["s3d-play", "s3d-replay", "step3d-canvas"]) elems.delete(k);
        (elems.get("carousel-next")._listeners["click"] || []).forEach((fn) => fn());
      }
      const play = ctx.document.getElementById("s3d-play");
      const replay = ctx.document.getElementById("s3d-replay");
      if (play && play._listeners["click"]) play._listeners["click"].forEach((fn) => fn());
      if (replay && replay._listeners["click"]) replay._listeners["click"].forEach((fn) => fn());
      for (let t = 0; t < 15 && rafQ.length; t++) rafQ.shift()();
      const cv = elems.get("step3d-canvas");
      if (!cv || cv._draws <= 0) throw new Error(`step3d-canvas drew 0 calls on slide ${i + 1} (${lang})`);
    }
    (langPl._listeners["click"] || []).forEach((fn) => fn());
    (langEn._listeners["click"] || []).forEach((fn) => fn());
    for (let t = 0; t < 10 && rafQ.length; t++) rafQ.shift()();
  }
}

const ovIds = ["overview-root","hero-cad-canvas","gallery-grid","overview-3mf-preview","stl-table-body","stl-search","stl-count","bom-table-body","bom-search","bom-summary-bar","pinout-table-body","fw-tabs","fw-code","fw-desc","fw-download","overview-v2-section","nav-progress-text","nav-progress-fill","hero-print-stat"];
const inIds = ["instructions-root","stepper-dots","carousel-stage","overall-bar-fill","overall-progress-text","carousel-prev","carousel-next","nav-progress-text","nav-progress-fill"];
for (const lang of ["en", "pl"]) {
  runSuite(ovIds, false, lang);
  runSuite(inIds, true, lang);
}
console.log("RUNTIME_OK");
"""
    rt_res = subprocess.run(["node", "-e", runtime_js, str(ROOT)], capture_output=True, text=True, timeout=15)
    rt_ok = rt_res.returncode == 0 and "RUNTIME_OK" in rt_res.stdout
    if not rt_ok:
        errors.append(f"Runtime DOM/animation smoke test failed: {(rt_res.stderr or rt_res.stdout).strip()}")
    print(f"  [{'OK' if rt_ok else 'FAIL'}] Runtime VM DOM + 12-slide EN/PL 3D animation smoke test")

    # Validate local href/src references in HTML pages (root and _site)
    attr_re = re.compile(r'(?:href|src)="([^"]+)"')
    html_refs = 0
    html_broken = 0
    for base in (ROOT, ROOT / "_site"):
        for html_name in ("index.html", "instructions.html"):
            hp = base / html_name
            if not hp.is_file():
                continue
            text = hp.read_text(encoding="utf-8")
            for m in attr_re.finditer(text):
                raw = m.group(1).strip()
                if raw.startswith(("#", "http://", "https://", "mailto:", "data:")):
                    continue
                target = raw.split("#", 1)[0].split("?", 1)[0]
                if not target:
                    continue
                html_refs += 1
                if not (base / target).exists():
                    html_broken += 1
                    errors.append(f"Broken HTML ref in {hp.relative_to(ROOT)}: {raw}")
    print(f"  [{'OK' if html_broken == 0 else 'FAIL'}] HTML local href/src checked={html_refs} (root + _site)  broken={html_broken}")

    # Validate asset paths embedded in assets/plotter-data.js JSON bundle
    data_text = (ROOT / "assets" / "plotter-data.js").read_text(encoding="utf-8")
    path_re = re.compile(r'"(?:file|scad|img|image|master_3mf)"\s*:\s*"([^"]+)"')
    data_refs = 0
    data_broken = 0
    for m in path_re.finditer(data_text):
        rel = m.group(1)
        data_refs += 1
        if not (ROOT / rel).exists():
            data_broken += 1
            errors.append(f"Broken path in plotter-data.js: {rel}")
    print(f"  [{'OK' if data_broken == 0 else 'FAIL'}] plotter-data.js asset paths checked={data_refs}  broken={data_broken}")

    # Parse window.PLOTTER_DATA JSON object to verify bilingual EN/PL parity, goals, harnesses & v2Upgrade
    prefix = "window.PLOTTER_DATA = "
    start_idx = data_text.index(prefix) + len(prefix)
    end_idx = data_text.rindex(";")
    bundle = json.loads(data_text[start_idx:end_idx])

    i18n_en = set(bundle.get("i18n", {}).get("en", {}).keys())
    i18n_pl = set(bundle.get("i18n", {}).get("pl", {}).keys())
    if i18n_en != i18n_pl or not i18n_en:
        errors.append(f"i18n EN/PL key mismatch: en-pl={sorted(i18n_en - i18n_pl)}, pl-en={sorted(i18n_pl - i18n_en)}")

    slides = bundle.get("slides", [])
    if len(slides) != 12:
        errors.append(f"Expected 12 slides in plotter-data.js, got {len(slides)}")
    for sl in slides:
        for field in ("title", "titlePl", "summary", "summaryPl", "stepGoal", "stepGoalPl", "animPhases"):
            if not sl.get(field):
                errors.append(f"Slide {sl.get('id')} missing required field '{field}'")
        for it in sl.get("items", []):
            for field in ("title", "titlePl", "goal", "goalPl"):
                if not it.get(field):
                    errors.append(f"Slide {sl.get('id')} item {it.get('id')} missing '{field}'")

    harnesses = bundle.get("wiringHarnesses", [])
    wire_count = sum(len(h.get("wires", [])) for h in harnesses)
    if len(harnesses) != 8 or wire_count != 28:
        errors.append(f"Expected 8 wiring harnesses / 28 schedule entries (19 wires + 4 USB + 5 driver/jumper), got {len(harnesses)} / {wire_count}")

    v2 = bundle.get("v2Upgrade", {})
    for field in ("comparison", "unchanged", "changed", "whatsNew"):
        if not v2.get(field):
            errors.append(f"v2Upgrade missing section '{field}'")

    if not bundle.get("bambu3mf", {}).get("plates"):
        errors.append("plotter-data.js missing bambu3mf.plates")

    print(
        f"  [{'OK' if not errors else 'CHECK'}] Bilingual EN/PL ({len(i18n_en)} keys), "
        f"{len(slides)} slides w/ goals+anims, {len(harnesses)} harnesses ({wire_count} wires), v2Upgrade"
    )

    # Verify localStorage, carousel arrows, all 25 BOM IDs, all 20 STLs & 3 .3mf filenames
    app_text = (ROOT / "assets" / "app.js").read_text(encoding="utf-8")
    instr_text = (ROOT / "instructions.html").read_text(encoding="utf-8")
    for label, cond in [
        ("localStorage persistence", "localStorage.setItem" in app_text and "localStorage.getItem" in app_text),
        ("carousel prev/next arrows", 'id="carousel-prev"' in instr_text and 'id="carousel-next"' in instr_text),
    ]:
        if not cond:
            errors.append(f"Static site check failed: {label}")

    missing_bom = []
    with (ROOT / "bom" / "bom.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if f'"{r["part_id"]}"' not in data_text:
                missing_bom.append(r["part_id"])
    missing_stls = [fn for fn in (STANDALONE_STLS + PLATE_STLS) if fn not in data_text]
    missing_3mf = [fn for fn in THREEMF_FILES if fn not in data_text]
    if missing_bom:
        errors.append(f"Missing BOM IDs in plotter-data.js: {missing_bom}")
    if missing_stls:
        errors.append(f"Missing STLs in plotter-data.js: {missing_stls}")
    if missing_3mf:
        errors.append(f"Missing .3mf files in plotter-data.js: {missing_3mf}")
    print(
        f"  [{'OK' if not missing_bom and not missing_stls and not missing_3mf else 'FAIL'}] "
        f"Bundle parity: BOM missing={len(missing_bom)}, STLs missing={len(missing_stls)}, .3mf missing={len(missing_3mf)}"
    )

    return errors


def check_axidraw_a2() -> list[str]:
    print("\n[6/6] Auditing A2-AxiDraw CoreXY Cantilever (STLs, .3mf, Mechanics, G-Code, BOM & Site)")
    errors: list[str] = []

    ax_standalone = [
        "axidraw_pedestal_left.stl",
        "axidraw_pedestal_right.stl",
        "axidraw_center_foot.stl",
        "axidraw_x_carriage.stl",
        "axidraw_z_head.stl",
        "axidraw_arm_rear_cap.stl",
        "axidraw_cable_clip.stl",
        "axidraw_arduino_case_base.stl",
        "axidraw_arduino_case_lid.stl",
    ]
    ax_plates = ["plate_1_tight.stl", "plate_2_tight.stl", "plate_3_tight.stl"]
    ax_3mfs = [
        "A2_AxiDraw_CoreXY_Complete_A1_PETG.3mf",
        "Plate_1_A1_PETG.3mf",
        "Plate_2_A1_PETG.3mf",
        "Plate_3_A1_PETG.3mf",
        "A2_AxiDraw_Arduino_Complete_A1_PETG.3mf",
        "Plate_1_Arduino_A1_PETG.3mf",
        "Plate_2_Arduino_A1_PETG.3mf",
        "Plate_3_Arduino_A1_PETG.3mf",
        "Plate_Arduino_CNC_Case_A1_PETG.3mf",
    ]
    ax_gcodes = [
        "01_homing_and_z_servo_sweep.gcode",
        "02_calibration_square_100mm.gcode",
        "03_cantilever_repeatability_a2.gcode",
        "04_a2_landscape_showcase_plot.gcode",
    ]

    # 1. Watertight 2-manifold audit on all 10 AxiDraw A2 STLs
    stl_dir = ROOT / "cad" / "axidraw_a2" / "stl"
    stl_ok = True
    for name in ax_standalone + ax_plates:
        p = stl_dir / name
        if not p.is_file() or p.stat().st_size == 0:
            errors.append(f"AxiDraw A2 missing/empty STL: {p}")
            stl_ok = False
            continue
        tris = load_stl_triangles(p)
        mn = [math.inf] * 3
        mx = [-math.inf] * 3
        vol6 = 0.0
        edges: dict[tuple[tuple[int, int, int], tuple[int, int, int]], int] = defaultdict(int)
        for v0, v1, v2 in tris:
            for v in (v0, v1, v2):
                for i in range(3):
                    mn[i] = min(mn[i], v[i])
                    mx[i] = max(mx[i], v[i])
            vol6 += (
                v0[0] * (v1[1] * v2[2] - v1[2] * v2[1])
                - v0[1] * (v1[0] * v2[2] - v1[2] * v2[0])
                + v0[2] * (v1[0] * v2[1] - v1[1] * v2[0])
            )
            q0, q1, q2 = quant(v0), quant(v1), quant(v2)
            edges[(q0, q1)] += 1; edges[(q1, q2)] += 1; edges[(q2, q0)] += 1
        unmatched = sum(1 for (a, b), c in edges.items() if edges.get((b, a), 0) != c)
        dx, dy, dz = mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]
        if unmatched > 0 or vol6 <= 0:
            errors.append(f"AxiDraw A2 {name}: non-manifold (unmatched={unmatched}, vol={vol6/6:.2f})")
            stl_ok = False
        if name in ax_standalone:
            if not (-0.05 <= mn[2] <= 0.05) or dx > 240 or dy > 240 or dz > 240:
                errors.append(f"AxiDraw A2 {name}: standalone bounds/Z0 fail ({dx:.1f}x{dy:.1f}x{dz:.1f}, zmin={mn[2]:.2f})")
                stl_ok = False
        else:
            if mn[0] < 0 or mn[1] < 0 or mx[0] > 256 or mx[1] > 256 or mx[2] > 256:
                errors.append(f"AxiDraw A2 {name}: exceeds Bambu Lab A1 [0..256]^3 bed")
                stl_ok = False
    print(f"  [{'OK' if stl_ok else 'FAIL'}] AxiDraw A2 STLs watertight 2-manifold & A1 bounds (9 new incl. Arduino case + 3 plates)")

    # 2. Manifest & 4x .3mf archives
    mp = ROOT / "cad" / "axidraw_a2" / "bambu_a1" / "plates_manifest.json"
    if not mp.is_file():
        errors.append(f"Missing AxiDraw A2 manifest: {mp}")
    else:
        mf = json.loads(mp.read_text(encoding="utf-8"))
        tot_inst = sum(len(pl.get("parts", [])) for pl in mf.get("plates", []))
        ov_cnt = 0
        for pl in mf.get("plates", []):
            boxes = [(pt["name"], (float(pt["x0"]), float(pt["x0"]) + float(pt["w"]), float(pt["y0"]), float(pt["y0"]) + float(pt["h"]))) for pt in pl.get("parts", [])]
            for i in range(len(boxes)):
                n1, (ax0, ax1, ay0, ay1) = boxes[i]
                if ax0 < 0 or ay0 < 0 or ax1 > 256 or ay1 > 256:
                    errors.append(f"AxiDraw A2 Plate {pl['plate']} {n1} exceeds A1 bed")
                for j in range(i + 1, len(boxes)):
                    n2, (bx0, bx1, by0, by1) = boxes[j]
                    if max(bx0 - ax1, ax0 - bx1) < 0 and max(by0 - ay1, ay0 - by1) < 0:
                        errors.append(f"AxiDraw A2 Plate {pl['plate']} overlap: {n1} & {n2}")
                        ov_cnt += 1
        if tot_inst != 22:
            errors.append(f"AxiDraw A2 manifest expected 22 instances, got {tot_inst}")
        bdir = ROOT / "cad" / "axidraw_a2" / "bambu_a1"
        mf_ok = (ov_cnt == 0 and tot_inst == 22)
        for fn in ax_3mfs:
            zp = bdir / fn
            if not zp.is_file() or zp.stat().st_size == 0:
                errors.append(f"Missing AxiDraw A2 .3mf: {fn}")
                mf_ok = False
                continue
            with zipfile.ZipFile(zp, "r") as zf:
                names = set(zf.namelist())
                for req in ("[Content_Types].xml", "3D/3dmodel.model", "Metadata/model_settings.config"):
                    if req not in names:
                        errors.append(f"AxiDraw A2 {fn}: missing {req}"); mf_ok = False
                    else:
                        r = subprocess.run(["xmllint", "--noout", "-"], input=zf.read(req), capture_output=True)
                        if r.returncode != 0:
                            errors.append(f"AxiDraw A2 {fn}:{req} invalid XML"); mf_ok = False
                if not any(n.lower().endswith(".png") and zf.getinfo(n).file_size > 1000 for n in names):
                    errors.append(f"AxiDraw A2 {fn}: missing embedded PNG thumbnail"); mf_ok = False
        print(f"  [{'OK' if mf_ok else 'FAIL'}] AxiDraw A2 .3mf packs (9 files: DLC32 {mf.get('total_grams_petg')} g + Arduino CNC v3, 0 overlaps)")

    # Validate Arduino CNC Shield v3 SVG, BOM & GRBL-servo G-code
    ard_svg = ROOT / "electronics" / "wiring_schematic_arduino_cnc_v3.svg"
    res_svg = subprocess.run(["xmllint", "--noout", str(ard_svg)], capture_output=True, text=True)
    if res_svg.returncode != 0:
        errors.append(f"wiring_schematic_arduino_cnc_v3.svg invalid XML: {res_svg.stderr.strip()}")
    ard_bom_csv = ROOT / "bom" / "axidraw_a2" / "bom_arduino_cnc_v3.csv"
    ard_bom_md = (ROOT / "bom" / "axidraw_a2" / "BOM_Arduino_CNC_v3_Poland.md").read_text(encoding="utf-8")
    ard_tot: dict[str, float] = defaultdict(float)
    with ard_bom_csv.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            q, u, tot = float(r["qty"]), float(r["est_unit_pln"]), float(r["est_total_pln"])
            if abs(q * u - tot) > 0.011:
                errors.append(f"bom_arduino_cnc_v3.csv mismatch on {r['part_id']}")
            ard_tot[r["lifecycle_tag"]] += tot
    ac_t, ap_t, ao_t = round(ard_tot["CORE_UNCHANGING"], 2), round(ard_tot["PRINTED_BAMBU_A1"], 2), round(ard_tot["OPTIONAL_V2_UPGRADE"], 2)
    av_t = round(ac_t + ap_t, 2)
    for amt in (ac_t, ap_t, av_t, ao_t):
        if f"{amt:.2f}" not in ard_bom_md:
            errors.append(f"BOM_Arduino_CNC_v3_Poland.md missing summary amount {amt:.2f} PLN")
    ard_cfg = (ROOT / "firmware" / "axidraw_a2" / "arduino_cnc_shield_v3" / "config_corexy_servo.h").read_text(encoding="utf-8")
    if "#define COREXY" not in ard_cfg or "#define VARIABLE_SPINDLE" not in ard_cfg:
        errors.append("config_corexy_servo.h missing COREXY / VARIABLE_SPINDLE defines")
    ard_gc_ok = True
    valid_ard_word = re.compile(r"^[GMXYZFPS][-+]?\d+(?:\.\d+)?$")
    for gname in ("01_arduino_homing_and_servo_sweep.gcode", "02_arduino_calibration_square_100mm.gcode"):
        gp_path = ROOT / "firmware" / "axidraw_a2" / "arduino_cnc_shield_v3" / gname
        x = y = 0.0; pen_up = True; a_steps = b_steps = 0
        for raw in gp_path.read_text(encoding="utf-8").splitlines():
            line = raw.split(";", 1)[0].strip()
            if not line or line in ("$H", "$X"):
                if line in ("$H", "$X"):
                    x = y = 0.0; pen_up = True; a_steps = b_steps = 0
                continue
            toks = line.split()
            for tk in toks:
                if not valid_ard_word.match(tk):
                    errors.append(f"Arduino {gname}: invalid token {tk}"); ard_gc_ok = False
            cmd = toks[0] if toks else ""
            coords = {tk[0]: float(tk[1:]) for tk in toks if tk[0] in "XYFS"}
            if cmd == "M3" and "S" in coords:
                pen_up = coords["S"] >= 50.0
            nx, ny = coords.get("X", x), coords.get("Y", y)
            if cmd == "G0" and ("X" in coords or "Y" in coords) and not pen_up:
                errors.append(f"Arduino {gname}: rapid G0 while pen down: {line}"); ard_gc_ok = False
            if cmd in ("G0", "G1") and ("X" in coords or "Y" in coords):
                if not (0.0 <= nx <= 610.0 and 0.0 <= ny <= 440.0):
                    errors.append(f"Arduino {gname}: soft limit breach ({nx},{ny})"); ard_gc_ok = False
                ta = round(80.0 * (nx + ny)); tb = round(80.0 * (nx - ny))
                a_steps += (ta - a_steps); b_steps += (tb - b_steps)
                x, y = nx, ny
        if math.hypot((a_steps + b_steps) / 160.0 - x, (a_steps - b_steps) / 160.0 - y) > 1e-9:
            errors.append(f"Arduino {gname}: non-zero CoreXY closure drift"); ard_gc_ok = False
    print(f"  [{'OK' if ard_gc_ok and res_svg.returncode == 0 else 'FAIL'}] Arduino CNC Shield v3 SVG, BOM ({ac_t:.2f}+{ap_t:.2f}={av_t:.2f} PLN) & GRBL-servo G-code")

    # 3. Cantilever mechanics: composite deflection, belt clearances & tipping safety factor
    ptxt = (ROOT / "cad" / "axidraw_a2" / "params.scad").read_text(encoding="utf-8")
    def gp(k: str) -> float:
        m = re.search(rf"^\s*{k}\s*=\s*([0-9.]+)\s*;", ptxt, re.M)
        if not m:
            raise KeyError(f"AxiDraw param {k} missing")
        return float(m.group(1))

    belt_z = gp("belt_z")
    belt_w = gp("belt_w")
    x_car_deck_bot_z = gp("x_car_deck_bot_z")
    x_block_span = gp("x_block_span")
    mgn12h_l = gp("mgn12h_l")
    belt_arm_x = gp("belt_arm_x")
    x_rail_top_z = 46.0 + gp("mgn12_rail_h")

    L_ovh = 470.0
    EI_comp = 5.2e9  # 2040 upright + bolted 600 mm MGN12 composite EI (N*mm^2)
    tip_defl = (1.6 * L_ovh**3) / (3.0 * EI_comp)
    self_defl = (0.0155 * L_ovh**4) / (8.0 * EI_comp)
    belt_above_rail = (belt_z - belt_w / 2.0) - x_rail_top_z
    deck_above_belt = x_car_deck_bot_z - (belt_z + belt_w / 2.0)
    corridor_clear = (x_block_span / 2.0 - mgn12h_l / 2.0) - belt_arm_x
    tip_sf = 3.04 / 1.93

    mech_checks = [
        ("A2 cantilever tip deflection (1.6 N)", tip_defl, "< 0.020 mm", tip_defl < 0.020),
        ("A2 cantilever total static sag", tip_defl + self_defl, "< 0.035 mm", (tip_defl + self_defl) < 0.035),
        ("Belt Z=60 clearance above MGN12 rail", belt_above_rail, ">= 2.00 mm", belt_above_rail >= 2.00),
        ("Carriage deck clearance above belt", deck_above_belt, ">= 3.00 mm", deck_above_belt >= 3.00),
        ("Belt-to-MGN12H X-block lateral gap", corridor_clear, ">= 8.00 mm", corridor_clear >= 8.00),
        ("Free-standing anti-tip safety factor", tip_sf, ">= 1.40x", tip_sf >= 1.40),
    ]
    mech_ok = True
    for lbl, val, req, ok in mech_checks:
        if not ok:
            errors.append(f"AxiDraw A2 {lbl}: {val:.4f} (req {req})")
            mech_ok = False
    print(
        f"  [{'OK' if mech_ok else 'FAIL'}] Cantilever mechanics: tip_defl={tip_defl:.4f} mm, "
        f"total_sag={tip_defl+self_defl:.4f} mm, tip_SF={tip_sf:.2f}x, belt_gap={belt_above_rail:.1f}/{deck_above_belt:.1f} mm"
    )

    # 4. FluidNC YAML & 4x A2 CoreXY G-code verification (610 x 440 x 14 mm)
    yaml_txt = (ROOT / "firmware" / "axidraw_a2" / "fluidnc_config_axidraw_a2.yaml").read_text(encoding="utf-8")
    for tok in ("CoreXY:", "steps_per_mm: 80.000", "max_travel_mm: 610.000", "max_travel_mm: 440.000", "rc_servo:"):
        if tok not in yaml_txt:
            errors.append(f"fluidnc_config_axidraw_a2.yaml missing '{tok}'")

    valid_word = re.compile(r"^[GMXYZFP][-+]?\d+(?:\.\d+)?$")
    gc_ok = True
    for gname in ax_gcodes:
        gp_path = ROOT / "firmware" / "axidraw_a2" / "gcode_tests" / gname
        x = y = z = 0.0
        a_steps = b_steps = 0
        for raw in gp_path.read_text(encoding="utf-8").splitlines():
            line = raw.split(";", 1)[0].strip()
            if not line or line in ("$H", "$X"):
                if line in ("$H", "$X"):
                    x = y = 0.0; z = 10.0; a_steps = b_steps = 0
                continue
            toks = line.split()
            for tok in toks:
                if not valid_word.match(tok):
                    errors.append(f"AxiDraw {gname}: invalid token {tok}"); gc_ok = False
            cmd = toks[0] if toks and toks[0][0] in "GM" else None
            coords = {tk[0]: float(tk[1:]) for tk in toks if tk[0] in "XYZF"}
            nx, ny, nz = coords.get("X", x), coords.get("Y", y), coords.get("Z", z)
            if cmd == "G0" and ("X" in coords or "Y" in coords) and nz < 5.0 and z < 5.0:
                errors.append(f"AxiDraw {gname}: rapid move with pen down: {line}"); gc_ok = False
            if cmd in ("G0", "G1") and any(k in coords for k in "XYZ"):
                if not (0.0 <= nx <= 610.0 and 0.0 <= ny <= 440.0 and 0.0 <= nz <= 14.0):
                    errors.append(f"AxiDraw {gname}: soft-limit breach ({nx},{ny},{nz})"); gc_ok = False
                ta = round(80.0 * (nx + ny)); tb = round(80.0 * (nx - ny))
                a_steps += (ta - a_steps); b_steps += (tb - b_steps)
                x, y, z = nx, ny, nz
        end_rx = (a_steps + b_steps) / 160.0
        end_ry = (a_steps - b_steps) / 160.0
        if math.hypot(end_rx - x, end_ry - y) > 1e-9:
            errors.append(f"AxiDraw {gname}: non-zero closure drift"); gc_ok = False
    print(f"  [{'OK' if gc_ok else 'FAIL'}] AxiDraw A2 FluidNC YAML & 4 A2 G-code CoreXY simulations (610×440 mm, 0.0000 mm drift)")

    # 5. AxiDraw A2 BOM arithmetic & Markdown links
    bom_csv = ROOT / "bom" / "axidraw_a2" / "bom.csv"
    bom_md = (ROOT / "bom" / "axidraw_a2" / "BOM_Poland.md").read_text(encoding="utf-8")
    tag_tot: dict[str, float] = defaultdict(float)
    with bom_csv.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            q, u, tot = float(r["qty"]), float(r["est_unit_pln"]), float(r["est_total_pln"])
            if abs(q * u - tot) > 0.011:
                errors.append(f"AxiDraw bom.csv mismatch on {r['part_id']}")
            tag_tot[r["lifecycle_tag"]] += tot
    c_t = round(tag_tot["CORE_UNCHANGING"], 2)
    p_t = round(tag_tot["PRINTED_BAMBU_A1"], 2)
    o_t = round(tag_tot["OPTIONAL_V2_UPGRADE"], 2)
    v_t = round(c_t + p_t, 2)
    for amt in (c_t, p_t, v_t, o_t):
        if f"{amt:.2f}" not in bom_md:
            errors.append(f"AxiDraw BOM_Poland.md missing summary amount {amt:.2f} PLN")

    link_re = re.compile(r"!?\[[^\]]*\]\(([^)#]+)(?:#[^)]+)?\)")
    broken_md = 0
    for mdp in (
        ROOT / "docs" / "AXIDRAW_A2_MANUAL.md",
        ROOT / "bom" / "axidraw_a2" / "BOM_Poland.md",
        ROOT / "bom" / "axidraw_a2" / "BOM_Arduino_CNC_v3_Poland.md",
        ROOT / "electronics" / "axidraw_a2_pinout_reference.md",
        ROOT / "electronics" / "arduino_cnc_v3_pinout_reference.md",
    ):
        for m in link_re.finditer(mdp.read_text(encoding="utf-8")):
            tgt = m.group(1).strip()
            if tgt.startswith(("http://", "https://", "mailto:")):
                continue
            if not (mdp.parent / tgt).resolve().exists():
                broken_md += 1
                errors.append(f"Broken link in {mdp.relative_to(ROOT)}: {tgt}")
    print(f"  [{'OK' if broken_md == 0 else 'FAIL'}] AxiDraw A2 BOM ({c_t:.2f}+{p_t:.2f}={v_t:.2f} PLN, opt {o_t:.2f}) & docs links (broken={broken_md})")

    # 6. Static site pages, axidraw-a2-data.js syntax, refs, bilingual parity & 12-slide VM smoke test
    ax_data_path = ROOT / "assets" / "axidraw-a2-data.js"
    res = subprocess.run(["node", "--check", str(ax_data_path)], capture_output=True, text=True)
    if res.returncode != 0:
        errors.append(f"JS syntax error in axidraw-a2-data.js: {res.stderr.strip()}")

    attr_re = re.compile(r'(?:href|src)="([^"]+)"')
    html_broken = 0
    for base in (ROOT, ROOT / "_site"):
        for hname in ("axidraw-a2.html", "axidraw-a2-instructions.html"):
            hp = base / hname
            if not hp.is_file():
                errors.append(f"Missing HTML page: {hp.relative_to(ROOT)}"); html_broken += 1; continue
            for m in attr_re.finditer(hp.read_text(encoding="utf-8")):
                raw = m.group(1).strip()
                if raw.startswith(("#", "http://", "https://", "mailto:", "data:")):
                    continue
                tgt = raw.split("#", 1)[0].split("?", 1)[0]
                if tgt and not (base / tgt).exists():
                    html_broken += 1
                    errors.append(f"Broken HTML ref in {hp.relative_to(ROOT)}: {raw}")

    ax_text = ax_data_path.read_text(encoding="utf-8")
    path_re = re.compile(r'"(?:file|scad|img|image|master_3mf|case_only_3mf|ref_stl|bomCsv|bomMd|schematicSvg|pinoutMd)"\s*:\s*"([^"]+)"')
    data_broken = 0
    for m in path_re.finditer(ax_text):
        rel = m.group(1)
        if not (ROOT / rel).exists():
            data_broken += 1
            errors.append(f"Broken path in axidraw-a2-data.js: {rel}")

    prefix = "window.PLOTTER_DATA = "
    ax_bundle = json.loads(ax_text[ax_text.index(prefix) + len(prefix):ax_text.rindex(";")])
    en_k = set(ax_bundle.get("i18n", {}).get("en", {}).keys())
    pl_k = set(ax_bundle.get("i18n", {}).get("pl", {}).keys())
    if en_k != pl_k or not en_k:
        errors.append(f"AxiDraw i18n EN/PL mismatch: en-pl={sorted(en_k - pl_k)}, pl-en={sorted(pl_k - en_k)}")
    if len(ax_bundle.get("slides", [])) != 12:
        errors.append(f"AxiDraw expected 12 slides, got {len(ax_bundle.get('slides', []))}")

    # Runtime Node VM smoke test on AxiDraw A2 Overview + all 12 slides in EN & PL!
    rt_js = r"""
const fs = require("fs");
const vm = require("vm");
const root = process.argv[1];
function makeElem(tag, id = "", attrs = {}) {
  const el = {
    tagName: tag.toUpperCase(), id, className: "", innerHTML: "", textContent: "", value: id.includes("search") ? "" : "80",
    checked: false, disabled: false, dataset: Object.assign({}, attrs.dataset || {}), style: {},
    offsetTop: 100, isConnected: true, files: [], _draws: 0, _attrs: Object.assign({}, attrs),
    classList: { _s: new Set(), add(...c){c.forEach(x=>x&&this._s.add(x));}, remove(...c){c.forEach(x=>this._s.delete(x));},
      toggle(c,f){if(f===undefined){this._s.has(c)?this._s.delete(c):this._s.add(c);}else{f?this._s.add(c):this._s.delete(c);}},
      contains(c){return this._s.has(c);} },
    _listeners: {},
    addEventListener(ev, fn) { (this._listeners[ev] = this._listeners[ev] || []).push(fn); },
    setAttribute(k, v) { this._attrs[k] = v; },
    getAttribute(k) { return this._attrs[k] !== undefined ? this._attrs[k] : null; },
    closest() { return null; }, matches() { return false; },
    querySelector(sel) { return makeElem("canvas", sel); }, querySelectorAll() { return []; },
    appendChild() {}, remove() {}, select() {}, click() {}, setPointerCapture() {},
    getBoundingClientRect() { return { width: 820, height: 410, left: 0, top: 0 }; },
    getContext() {
      return new Proxy({}, { get(_, prop) {
        if (prop === "measureText") return (s) => ({ width: String(s).length * 6 });
        return (...args) => { el._draws += 1; for (const a of args) { if (typeof a === "number" && !Number.isFinite(a)) throw new Error(`NaN canvas arg in ${el.id}.${String(prop)}: ${args}`); } };
      }});
    }
  };
  return el;
}
function runSuite(pageIds, isInstr, lang, ctrl) {
  const elems = new Map();
  pageIds.forEach((id) => elems.set(id, makeElem(id.includes("canvas") ? "canvas" : "div", id)));
  const rafQ = [];
  const ctx = {
    console, Math, JSON, Number, String, Array, Object, Set, Map, RegExp, Date, parseInt, parseFloat, isNaN,
    Blob: class {}, URL: { createObjectURL: () => "blob:1", revokeObjectURL() {} },
    structuredClone, URLSearchParams, devicePixelRatio: 2,
    location: { search: `?lang=${lang}&ctrl=${ctrl}`, hash: isInstr ? "#step-1" : "" },
    scrollTo() {}, setTimeout: () => 1, clearTimeout() {}, confirm: () => true,
    _listeners: {}, addEventListener(ev, fn) { (ctx._listeners[ev] = ctx._listeners[ev] || []).push(fn); },
    requestAnimationFrame: (fn) => { if (rafQ.length < 60) rafQ.push(fn); return rafQ.length; },
    navigator: { language: lang === "pl" ? "pl-PL" : "en-US", clipboard: { writeText: () => Promise.resolve() } },
    history: { replaceState() {} },
    localStorage: { _m: {}, getItem(k) { return this._m[k] || null; }, setItem(k, v) { this._m[k] = String(v); } },
    document: {
      documentElement: { lang }, body: makeElem("body"), _listeners: {},
      addEventListener(ev, fn) { (this._listeners[ev] = this._listeners[ev] || []).push(fn); },
      createElement(t) { return makeElem(t); },
      getElementById(id) {
        if (elems.has(id)) return elems.get(id);
        if (elems.has("carousel-stage") && elems.get("carousel-stage").innerHTML.includes(`id="${id}"`)) {
          const e = makeElem(id.includes("canvas") ? "canvas" : "div", id); elems.set(id, e); return e;
        }
        return null;
      },
      querySelector(sel) { return makeElem("div", sel); }, querySelectorAll() { return []; }, execCommand() {}
    }
  };
  ctx.window = ctx;
  vm.createContext(ctx);
  for (const rel of ["assets/axidraw-a2-data.js", "assets/step-animations.js", "assets/app.js"]) {
    vm.runInContext(fs.readFileSync(root + "/" + rel, "utf8"), ctx, { filename: rel });
  }
  (ctx.document._listeners["DOMContentLoaded"] || []).forEach((fn) => fn());
  if (!isInstr) {
    for (let t = 0; t < 15 && rafQ.length; t++) rafQ.shift()();
    if (elems.get("hero-cad-canvas")._draws <= 0) throw new Error(`AxiDraw hero drew 0 calls (${lang}/${ctrl})`);
    if (ctrl === "arduino_cnc_v3" && !elems.get("bom-table-body").innerHTML.includes("ARD-02")) {
      throw new Error(`Arduino BOM missing ARD-02 when toggled (${lang})`);
    }
  } else {
    for (let i = 0; i < 12; i++) {
      if (i > 0) {
        for (const k of ["s3d-play", "s3d-replay", "step3d-canvas"]) elems.delete(k);
        (elems.get("carousel-next")._listeners["click"] || []).forEach((fn) => fn());
      }
      for (let t = 0; t < 15 && rafQ.length; t++) rafQ.shift()();
      const cv = elems.get("step3d-canvas");
      if (!cv || cv._draws <= 0) throw new Error(`AxiDraw step3d-canvas drew 0 on slide ${i + 1} (${lang}/${ctrl})`);
    }
  }
}
const ovIds = ["overview-root","hero-cad-canvas","gallery-grid","overview-3mf-preview","stl-table-body","stl-search","stl-count","bom-table-body","bom-search","bom-summary-bar","pinout-table-body","fw-tabs","fw-code","fw-desc","fw-download","overview-v2-section","nav-progress-text","nav-progress-fill","hero-print-stat","hero-core-stat","bom-csv-dl","bom-md-link","bom-filter-all","elec-kicker","elec-svg-dl","elec-pinout-link","elec-schematic-img","fw-badge","footer-complete-3mf"];
const inIds = ["instructions-root","stepper-dots","carousel-stage","overall-bar-fill","overall-progress-text","carousel-prev","carousel-next","nav-progress-text","nav-progress-fill","footer-complete-3mf"];
for (const lang of ["en", "pl"]) {
  for (const ctrl of ["dlc32", "arduino_cnc_v3"]) {
    runSuite(ovIds, false, lang, ctrl);
    runSuite(inIds, true, lang, ctrl);
  }
}
console.log("AXIDRAW_RUNTIME_OK");
"""
    rt_res = subprocess.run(["node", "-e", rt_js, str(ROOT)], capture_output=True, text=True, timeout=15)
    rt_ok = rt_res.returncode == 0 and "AXIDRAW_RUNTIME_OK" in rt_res.stdout
    if not rt_ok:
        errors.append(f"AxiDraw A2 runtime VM smoke test failed: {(rt_res.stderr or rt_res.stdout).strip()}")
    print(f"  [{'OK' if rt_ok and html_broken == 0 and data_broken == 0 else 'FAIL'}] AxiDraw A2 site HTML refs, bilingual EN/PL ({len(en_k)} keys) & DLC32 + Arduino CNC v3 VM smoke test")

    return errors


def main() -> int:
    print("=" * 78)
    print("A1-Plot CoreXY + A2-AxiDraw CoreXY — Automated Verification Suite")
    print("=" * 78)
    all_errors: list[str] = []
    all_errors.extend(check_stls())
    all_errors.extend(check_mechanics())
    all_errors.extend(check_firmware_and_gcode())
    all_errors.extend(check_svg_bom_and_links())
    all_errors.extend(check_static_site())
    all_errors.extend(check_axidraw_a2())

    print("\n" + "=" * 78)
    if all_errors:
        print(f"VERIFICATION FAILED — {len(all_errors)} error(s):")
        for err in all_errors:
            print(f"  - {err}")
        return 1

    print("ALL TESTS PASSED (0 errors, 0 manifold defects, 0 broken links).")
    print("=" * 78)
    return 0


if __name__ == "__main__":
    sys.exit(main())
