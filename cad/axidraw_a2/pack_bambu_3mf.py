#!/usr/bin/env python3
"""
Pack all 22 physical part instances of A2-AxiDraw CoreXY Cantilever tightly onto
2 Bambu Lab A1 (256 x 256 x 256 mm) build plates and export valid Bambu Studio .3mf files:
  - cad/axidraw_a2/bambu_a1/A2_AxiDraw_CoreXY_Complete_A1_PETG.3mf
  - cad/axidraw_a2/bambu_a1/Plate_1_A1_PETG.3mf
  - cad/axidraw_a2/bambu_a1/Plate_2_A1_PETG.3mf
  - cad/axidraw_a2/bambu_a1/plates_manifest.json
  - cad/axidraw_a2/print_plates_bambu_a1.scad (auto-synced coordinates!)

Pure Python 3 standard library. Uses BambuStudio CLI for validation slicing into /tmp when available.
"""

from __future__ import annotations

import json
import math
import re
import shutil
import struct
import subprocess
import uuid
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
AX_DIR = ROOT / "cad" / "axidraw_a2"
AX_STL_DIR = AX_DIR / "stl"
SHARED_STL_DIR = ROOT / "cad" / "stl"
OUT_DIR = AX_DIR / "bambu_a1"
BAMBU_CLI = Path("/Applications/BambuStudio.app/Contents/MacOS/BambuStudio")
REF_3MF = ROOT / "cad" / "bambu_a1" / "Plate_1_A1_PETG.3mf"

BED_X = 256.0
BED_Y = 256.0
SAFE_X0 = 6.0
SAFE_X1 = 250.0
SAFE_Y0 = 16.0
SAFE_Y1 = 250.0
PART_GAP = 4.0

# (stl_dir_tag, stl_filename, instance_name, desc_en, desc_pl)
PART_SPECS = [
    ("ax",     "axidraw_pedestal_left.stl",   "axidraw_pedestal_left",    "Left anti-tip pedestal + Motor A + X-Min",   "Lewa stopa przeciwprzechyłowa + silnik A + X-Min"),
    ("ax",     "axidraw_pedestal_right.stl",  "axidraw_pedestal_right",   "Right anti-tip pedestal + Motor B",          "Prawa stopa przeciwprzechyłowa + silnik B"),
    ("ax",     "axidraw_x_carriage.stl",      "axidraw_x_carriage",       "Twin-MGN12H Central X-Carriage + 4 idlers",  "Centralny wózek X (2× MGN12H + 4 rolki)"),
    ("ax",     "axidraw_center_foot.stl",     "axidraw_center_foot",      "Mid-span 4040 anti-sag support foot",        "Środkowa stopa podpierająca profil 4040"),
    ("shared", "electronics_case_base.stl",   "electronics_case_base",    "Shared MKS DLC32 v2.1 case base",            "Wspólna obudowa MKS DLC32 v2.1 — dół"),
    ("shared", "electronics_case_lid.stl",    "electronics_case_lid",     "Shared ventilated electronics lid",          "Wspólna wentylowana pokrywa elektroniki"),
    ("ax",     "axidraw_z_head.stl",          "axidraw_z_head",           "Cantilever nose Z-head + front belt clamps", "Głowica nosa ramienia Z + napinacze paska"),
    ("ax",     "axidraw_arm_rear_cap.stl",    "axidraw_arm_rear_cap",     "Rear Y-arm twin 20T toothed return cap",     "Tylna końcówka ramienia Y (2× rolki zębate)"),
    ("shared", "pen_height_jig.stl",          "pen_height_jig",           "Shared 14.0 mm pen height datum jig",        "Wspólny przymiar wysokości pisaka 14,0 mm"),
    ("shared", "z_slider_kinematic.stl",      "z_slider_kinematic",       "Shared LM6UU Z-slider + magnetic dovetail",  "Wspólny suwak Z (LM6UU + magnesy)"),
    ("shared", "toolhead_pen_angled_45_60.stl", "toolhead_pen_angled_45_60", "Shared 55°/45° angled calligraphy holder","Wspólny uchwyt skośny 55°/45° (kaligrafia)"),
    ("shared", "toolhead_pen_vertical.stl",   "toolhead_pen_vertical",    "Shared 90° V-prism pen collet (6–20 mm)",    "Wspólny uchwyt pionowy 90° (6–20 mm)"),
    ("shared", "paper_corner_guide.stl",      "paper_corner_guide_1",     "A2 paper corner guide #1",                   "Ogranicznik rogu arkusza A2 #1"),
    ("shared", "paper_corner_guide.stl",      "paper_corner_guide_2",     "A2 paper corner guide #2",                   "Ogranicznik rogu arkusza A2 #2"),
    ("shared", "paper_corner_guide.stl",      "paper_corner_guide_3",     "A2 paper corner guide #3",                   "Ogranicznik rogu arkusza A2 #3"),
    ("shared", "paper_corner_guide.stl",      "paper_corner_guide_4",     "A2 paper corner guide #4",                   "Ogranicznik rogu arkusza A2 #4"),
    ("shared", "servo_lift_cam.stl",          "servo_lift_cam",           "Shared involute MG90S Z-lift cam",           "Wspólna krzywka podnoszenia MG90S"),
    ("shared", "pen_clamp_thumbwheel.stl",    "pen_clamp_thumbwheel",     "Shared knurled M3 clamp thumbwheel",         "Wspólne pokrętło docisku pisaka M3"),
    ("ax",     "axidraw_cable_clip.stl",      "axidraw_cable_clip_1",     "V-Slot snap-in cable clip #1",               "Klips kablowy V-Slot #1"),
    ("ax",     "axidraw_cable_clip.stl",      "axidraw_cable_clip_2",     "V-Slot snap-in cable clip #2",               "Klips kablowy V-Slot #2"),
    ("ax",     "axidraw_cable_clip.stl",      "axidraw_cable_clip_3",     "V-Slot snap-in cable clip #3",               "Klips kablowy V-Slot #3"),
    ("ax",     "axidraw_cable_clip.stl",      "axidraw_cable_clip_4",     "V-Slot snap-in cable clip #4",               "Klips kablowy V-Slot #4"),
]


def load_stl(path: Path):
    data = path.read_bytes()
    tris = []
    if len(data) >= 84 and 84 + struct.unpack_from("<I", data, 80)[0] * 50 == len(data):
        n = struct.unpack_from("<I", data, 80)[0]
        off = 84
        for _ in range(n):
            vals = struct.unpack_from("<12fH", data, off)
            off += 50
            tris.append(((vals[3], vals[4], vals[5]), (vals[6], vals[7], vals[8]), (vals[9], vals[10], vals[11])))
    else:
        verts = []
        for line in data.decode("utf-8").splitlines():
            s = line.strip()
            if s.startswith("vertex "):
                p = s.split()
                verts.append((float(p[1]), float(p[2]), float(p[3])))
                if len(verts) == 3:
                    tris.append((verts[0], verts[1], verts[2]))
                    verts = []
    mn = [math.inf, math.inf, math.inf]
    mx = [-math.inf, -math.inf, -math.inf]
    vol6 = 0.0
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
    return {
        "tris": tris,
        "min": mn,
        "max": mx,
        "size": [mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]],
        "vol_cm3": round(vol6 / 6000.0, 2),
    }


def rotate_tris_local_and_shift(tris, rot_deg: int):
    rad = math.radians(rot_deg)
    c, s = math.cos(rad), math.sin(rad)
    rtris = []
    mnx = mny = mnz = math.inf
    mxx = mxy = mxz = -math.inf
    for tri in tris:
        rt = []
        for vx, vy, vz in tri:
            rx = vx * c - vy * s
            ry = vx * s + vy * c
            rz = vz
            mnx = min(mnx, rx); mxx = max(mxx, rx)
            mny = min(mny, ry); mxy = max(mxy, ry)
            mnz = min(mnz, rz); mxz = max(mxz, rz)
            rt.append((rx, ry, rz))
        rtris.append(rt)
    out_tris = [tuple((v[0] - mnx, v[1] - mny, v[2] - mnz) for v in rt) for rt in rtris]
    return out_tris, (mxx - mnx, mxy - mny, mxz - mnz), (mnx, mny, mnz)


def _run_maxrects(ordered, score_mode: str, start_rot: int):
    W = SAFE_X1 - SAFE_X0
    H = SAFE_Y1 - SAFE_Y0
    bins = []
    for item in ordered:
        pw, ph = item["size"][0], item["size"][1]
        placed = False
        for b in bins:
            best = None
            for fx, fy, fw, fh in b["free"]:
                for rot, aw, ah in [(0, pw, ph), (90, ph, pw)]:
                    rw, rh = aw + PART_GAP, ah + PART_GAP
                    if rw <= fw + 1e-6 and rh <= fh + 1e-6:
                        short_fit = min(fw - rw, fh - rh)
                        long_fit = max(fw - rw, fh - rh)
                        area_fit = fw * fh - rw * rh
                        if score_mode == "bssf":
                            score = (short_fit, long_fit, fy, fx)
                        elif score_mode == "baf":
                            score = (area_fit, short_fit, fy, fx)
                        else:
                            score = (fy + rh, fx, short_fit)
                        if best is None or score < best[0]:
                            best = (score, rot, fx, fy, rw, rh, aw, ah)
            if best:
                _, rot, px, py, rw, rh, aw, ah = best
                b["placed"].append({
                    **item,
                    "x0": round(SAFE_X0 + px, 2),
                    "y0": round(SAFE_Y0 + py, 2),
                    "rot": rot,
                    "w": round(aw, 2),
                    "h": round(ah, 2),
                    "z": round(item["size"][2], 2),
                })
                qx0, qy0, qx1, qy1 = px, py, px + rw, py + rh
                nf = []
                for fx, fy, fw, fh in b["free"]:
                    fx1, fy1 = fx + fw, fy + fh
                    if qx1 <= fx or qx0 >= fx1 or qy1 <= fy or qy0 >= fy1:
                        nf.append((fx, fy, fw, fh))
                    else:
                        if qx0 > fx: nf.append((fx, fy, qx0 - fx, fh))
                        if qx1 < fx1: nf.append((qx1, fy, fx1 - qx1, fh))
                        if qy0 > fy: nf.append((fx, fy, fw, qy0 - fy))
                        if qy1 < fy1: nf.append((fx, qy1, fw, fy1 - qy1))
                b["free"] = [
                    r1 for i, r1 in enumerate(nf)
                    if not any(
                        i != j
                        and r2[0] <= r1[0] + 1e-6 and r2[1] <= r1[1] + 1e-6
                        and r2[0] + r2[2] >= r1[0] + r1[2] - 1e-6
                        and r2[1] + r2[3] >= r1[1] + r1[3] - 1e-6
                        for j, r2 in enumerate(nf)
                    )
                ]
                placed = True
                break
        if not placed:
            aw, ah = (ph, pw) if start_rot == 90 else (pw, ph)
            rw, rh = aw + PART_GAP, ah + PART_GAP
            b = {
                "free": [(rw, 0, W - rw, H), (0, rh, W, H - rh)],
                "placed": [{
                    **item,
                    "x0": round(SAFE_X0, 2),
                    "y0": round(SAFE_Y0, 2),
                    "rot": start_rot,
                    "w": round(aw, 2),
                    "h": round(ah, 2),
                    "z": round(item["size"][2], 2),
                }],
            }
            bins.append(b)
    return bins


def pack_maxrects(items):
    orders = [
        sorted(items, key=lambda x: x["size"][0] * x["size"][1], reverse=True),
        sorted(items, key=lambda x: max(x["size"][0], x["size"][1]), reverse=True),
        sorted(items, key=lambda x: x["size"][0] + x["size"][1], reverse=True),
        list(items),
    ]
    best_bins = None
    for ordered in orders:
        for mode in ("bssf", "baf", "bl"):
            for srot in (0, 90):
                cand = _run_maxrects(ordered, mode, srot)
                if best_bins is None or len(cand) < len(best_bins):
                    best_bins = cand
                if len(best_bins) == 2:
                    return best_bins
    return best_bins


def build_object_model_xml(obj_id: int, tris) -> tuple[str, int]:
    vmap = {}
    verts = []
    t_idx = []
    for tri in tris:
        ids = []
        for vx, vy, vz in tri:
            key = (round(vx, 4), round(vy, 4), round(vz, 4))
            idx = vmap.get(key)
            if idx is None:
                idx = len(verts)
                vmap[key] = idx
                verts.append(key)
            ids.append(idx)
        t_idx.append(ids)

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">',
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>',
        ' <resources>',
        f'  <object id="{obj_id}" p:UUID="{uuid.uuid4()}" type="model">',
        '   <mesh>',
        '    <vertices>',
    ]
    for vx, vy, vz in verts:
        lines.append(f'     <vertex x="{vx:.4f}" y="{vy:.4f}" z="{vz:.4f}"/>')
    lines.append('    </vertices>')
    lines.append('    <triangles>')
    for i0, i1, i2 in t_idx:
        lines.append(f'     <triangle v1="{i0}" v2="{i1}" v3="{i2}"/>')
    lines.extend(['    </triangles>', '   </mesh>', '  </object>', ' </resources>', ' <build/>', '</model>'])
    return "\n".join(lines) + "\n", len(t_idx)


def build_project_settings_json() -> str:
    cfg = {}
    if REF_3MF.is_file():
        with zipfile.ZipFile(REF_3MF) as z:
            if "Metadata/project_settings.config" in z.namelist():
                cfg = json.loads(z.read("Metadata/project_settings.config").decode("utf-8"))
    cfg.update({
        "printer_settings_id": "Bambu Lab A1 0.4 nozzle",
        "printer_model": "Bambu Lab A1",
        "print_settings_id": "0.20mm Strength @BBL A1",
        "layer_height": "0.2",
        "initial_layer_print_height": "0.2",
        "wall_loops": "4",
        "top_shell_layers": "5",
        "bottom_shell_layers": "4",
        "sparse_infill_density": "25%",
        "sparse_infill_pattern": "gyroid",
        "enable_support": "0",
        "brim_type": "no_brim",
        "filament_colour": ["#1D4ED8"],
        "filament_type": ["PETG"],
        "filament_settings_id": ["Bambu PETG Basic @BBL A1"],
        "curr_bed_type": "Textured PEI Plate",
    })
    return json.dumps(cfg, indent=4)


def make_3mf(out_path: Path, plate_bins: list[dict], title: str, plate_pngs: list[Path] | None = None):
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        ' <Default Extension="png" ContentType="image/png"/>\n'
        ' <Default Extension="gcode" ContentType="text/x.gcode"/>\n'
        '</Types>\n'
    )
    root_rels = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
        ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>',
    ]
    if plate_pngs:
        root_rels.append(
            ' <Relationship Target="/Metadata/plate_1.png" Id="rel-2" '
            'Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail"/>'
        )
    root_rels.append('</Relationships>')

    model_rels = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
    ]
    main_resources, main_build, ms_objects, ms_plates, ms_assemble = [], [], [], [], []
    obj_files = {}

    next_id = 1
    for pi, b in enumerate(plate_bins, start=1):
        plate_offset_x = (pi - 1) * 300.0
        plate_instances = []
        for idx_on_plate, part in enumerate(b["placed"]):
            sub_id = next_id
            comp_id = next_id + 1
            next_id += 2
            ident_id = pi * 100 + idx_on_plate + 1

            rtris, (rw, rh, rz), _ = rotate_tris_local_and_shift(part["raw"]["tris"], part["rot"])
            obj_xml, face_count = build_object_model_xml(sub_id, rtris)
            rel_path = f"/3D/Objects/object_{comp_id}.model"
            obj_files[rel_path.lstrip("/")] = obj_xml
            model_rels.append(
                f' <Relationship Target="{rel_path}" Id="rel-{comp_id}" '
                'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            )

            cx = plate_offset_x + part["x0"] + rw / 2.0
            cy = part["y0"] + rh / 2.0
            main_resources.append(
                f'  <object id="{comp_id}" p:UUID="{uuid.uuid4()}" type="model">\n'
                f'   <components>\n'
                f'    <component p:path="{rel_path}" objectid="{sub_id}" p:UUID="{uuid.uuid4()}" '
                f'transform="1 0 0 0 1 0 0 0 1 {-rw/2:.4f} {-rh/2:.4f} 0"/>\n'
                f'   </components>\n'
                f'  </object>'
            )
            main_build.append(
                f'  <item objectid="{comp_id}" p:UUID="{uuid.uuid4()}" '
                f'transform="1 0 0 0 1 0 0 0 1 {cx:.4f} {cy:.4f} 0" printable="1"/>'
            )
            ms_objects.append(
                f'  <object id="{comp_id}">\n'
                f'    <metadata key="name" value="{part["name"]}"/>\n'
                f'    <metadata key="extruder" value="1"/>\n'
                f'    <metadata face_count="{face_count}"/>\n'
                f'    <part id="{sub_id}" subtype="normal_part" uuid="{uuid.uuid4()}">\n'
                f'      <metadata key="name" value="{part["name"]}.stl"/>\n'
                f'      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                f'      <metadata key="source_file" value="{part["stl"]}"/>\n'
                f'      <metadata key="source_object_id" value="{comp_id}"/>\n'
                f'      <metadata key="source_volume_id" value="1"/>\n'
                f'      <metadata key="extruder" value="1"/>\n'
                f'      <mesh_stat face_count="{face_count}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
                f'    </part>\n'
                f'  </object>'
            )
            plate_instances.append(
                f'    <model_instance>\n'
                f'      <metadata key="object_id" value="{comp_id}"/>\n'
                f'      <metadata key="instance_id" value="0"/>\n'
                f'      <metadata key="identify_id" value="{ident_id}"/>\n'
                f'    </model_instance>'
            )
            ms_assemble.append(
                f'   <assemble_item object_id="{comp_id}" instance_id="0" '
                f'transform="1 0 0 0 1 0 0 0 1 {cx:.4f} {cy:.4f} 0" offset="0 0 0" />'
            )

        ms_plates.append(
            f'  <plate>\n'
            f'    <metadata key="plater_id" value="{pi}"/>\n'
            f'    <metadata key="plater_name" value="A2-AxiDraw Plate {pi} ({len(b["placed"])} parts)"/>\n'
            f'    <metadata key="locked" value="false"/>\n'
            f'    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
            f'    <metadata key="filament_maps" value="1"/>\n'
            f'    <metadata key="filament_volume_maps" value="0"/>\n'
            + (f'    <metadata key="thumbnail_file" value="Metadata/plate_{pi}.png"/>\n' if plate_pngs and pi <= len(plate_pngs) else '')
            + "\n".join(plate_instances) + "\n  </plate>"
        )

    model_rels.append('</Relationships>')
    main_model = "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">',
        ' <metadata name="Application">BambuStudio-02.09.02.65</metadata>',
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>',
        f' <metadata name="Title">{title}</metadata>',
        ' <metadata name="Designer">A2-AxiDraw CoreXY</metadata>',
        ' <metadata name="CreationDate">2026-12-27</metadata>',
        ' <resources>', *main_resources, ' </resources>',
        ' <build>', *main_build, ' </build>',
        '</model>', '',
    ])
    model_settings = "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<config>', *ms_objects, *ms_plates,
        '  <assemble>', *ms_assemble, '  </assemble>',
        '</config>', '',
    ])
    slice_info = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n  <header>\n'
        '    <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
        '    <header_item key="X-BBL-Client-Version" value="02.09.02.65"/>\n'
        '  </header>\n</config>\n'
    )
    cut_info = '<?xml version="1.0" encoding="UTF-8"?>\n<objects/>\n'

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", "\n".join(root_rels) + "\n")
        z.writestr("3D/3dmodel.model", main_model)
        z.writestr("3D/_rels/3dmodel.model.rels", "\n".join(model_rels) + "\n")
        for path_k, xml_v in obj_files.items():
            z.writestr(path_k, xml_v)
        z.writestr("Metadata/model_settings.config", model_settings)
        z.writestr("Metadata/project_settings.config", build_project_settings_json())
        z.writestr("Metadata/slice_info.config", slice_info)
        z.writestr("Metadata/cut_information.xml", cut_info)
        if plate_pngs:
            for pi, png in enumerate(plate_pngs, start=1):
                if png.is_file():
                    z.write(png, f"Metadata/plate_{pi}.png")


def write_plates_scad(bins: list[dict]):
    lines = [
        "// =============================================================================",
        "// print_plates_bambu_a1.scad — Auto-synced 2-Plate Bambu Lab A1 Layout (AxiDraw A2)",
        "// =============================================================================",
        "include <params.scad>;",
        "PLATE = 0;",
        "",
        "module bed_outline_a1(label_z = -0.6) {",
        "    color([0.92, 0.94, 0.97])",
        "        translate([a1_bed_x/2, a1_bed_y/2, label_z]) cube([a1_bed_x, a1_bed_y, 1.0], center = true);",
        "    color([0.15, 0.39, 0.92])",
        "        translate([a1_bed_x/2, a1_bed_y/2, label_z + 0.08])",
        "        difference() {",
        "            cube([a1_bed_x - 2, a1_bed_y - 2, 1.0], center = true);",
        "            cube([a1_bed_x - 6, a1_bed_y - 6, 1.4], center = true);",
        "        }",
        "}",
        "",
    ]
    for pi, b in enumerate(bins, start=1):
        lines.append(f"module plate_{pi}_tight() {{")
        for p in b["placed"]:
            _, _, (mnx, mny, mnz) = rotate_tris_local_and_shift(p["raw"]["tris"], p["rot"])
            tx = p["x0"] - mnx
            ty = p["y0"] - mny
            tz = -mnz
            rel_import = f"stl/{p['stl']}" if p["src_tag"] == "ax" else f"../stl/{p['stl']}"
            lines.append(f'    translate([{tx:.3f}, {ty:.3f}, {tz:.3f}]) rotate([0, 0, {p["rot"]}]) import("{rel_import}");')
        lines.append("}")
        lines.append("")
    lines.extend([
        "if (PLATE == 1) { plate_1_tight(); }",
        "else if (PLATE == 2) { plate_2_tight(); }",
        "else if (PLATE == 3) { plate_3_tight(); }",
        "else {",
        "    color([0.15, 0.39, 0.92]) { plate_1_tight(); translate([280, 0, 0]) plate_2_tight(); translate([560, 0, 0]) plate_3_tight(); }",
        "    bed_outline_a1(); translate([280, 0, 0]) bed_outline_a1(); translate([560, 0, 0]) bed_outline_a1();",
        "}",
        "",
    ])
    (AX_DIR / "print_plates_bambu_a1.scad").write_text("\n".join(lines), encoding="utf-8")


def slice_check_with_bambu(mf_path: Path, plate_num: int):
    if not BAMBU_CLI.is_file():
        return None
    tmp_out = Path("/tmp/axidraw_a2_3mf_slice")
    if tmp_out.exists():
        shutil.rmtree(tmp_out)
    tmp_out.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(BAMBU_CLI),
        "--slice", str(plate_num),
        "--export-slicedata", str(tmp_out / "sdata"),
        "--outputdir", str(tmp_out),
        str(mf_path),
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        info = {"exit_code": res.returncode}
        for gc in tmp_out.rglob("*.gcode"):
            head = gc.read_text(encoding="utf-8", errors="ignore")[:8000]
            tm = re.search(r"total estimated time:\s*([^\n]+)", head)
            gm = re.search(r"total filament weight \[g\]\s*:\s*([0-9.]+)", head)
            if tm:
                info["estimated_time"] = tm.group(1).strip()
            if gm:
                info["filament_g"] = float(gm.group(1))
        return info
    except Exception as exc:
        return {"exit_code": -1, "error": str(exc)}


def main():
    import sys
    skip_slice = "--skip-slice" in sys.argv
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    items = []
    for src_tag, stl_name, inst_name, desc_en, desc_pl in PART_SPECS:
        stl_path = (AX_STL_DIR if src_tag == "ax" else SHARED_STL_DIR) / stl_name
        raw = load_stl(stl_path)
        items.append({
            "src_tag": src_tag,
            "stl": stl_name,
            "rel_file": f"cad/axidraw_a2/stl/{stl_name}" if src_tag == "ax" else f"cad/stl/{stl_name}",
            "name": inst_name,
            "desc_en": desc_en,
            "desc_pl": desc_pl,
            "raw": raw,
            "size": raw["size"],
            "vol_cm3": raw["vol_cm3"],
            "tris": len(raw["tris"]),
        })

    bins = pack_maxrects(items)
    if len(bins) != 3:
        raise RuntimeError(f"Expected 3 balanced Bambu A1 plates for AxiDraw A2, got {len(bins)}")

    write_plates_scad(bins)

    master_3mf = OUT_DIR / "A2_AxiDraw_CoreXY_Complete_A1_PETG.3mf"
    plate_3mfs = [OUT_DIR / f"Plate_{i}_A1_PETG.3mf" for i in range(1, len(bins) + 1)]

    img_dir = ROOT / "docs" / "images" / "axidraw_a2"
    plate_pngs = [img_dir / f"axidraw_a2_plate_{i}.png" for i in range(1, len(bins) + 1)]
    png_list = plate_pngs if all(p.is_file() for p in plate_pngs) else None

    make_3mf(master_3mf, bins, f"A2-AxiDraw CoreXY Cantilever Complete ({len(bins)} Plates — Bambu Lab A1 PETG)", png_list)
    for pi, (b, mf_p, png_p) in enumerate(zip(bins, plate_3mfs, plate_pngs), start=1):
        make_3mf(mf_p, [b], f"A2-AxiDraw CoreXY Plate {pi} (Bambu Lab A1 PETG)", [png_p] if png_p.is_file() else None)

    manifest_plates = []
    for pi, b in enumerate(bins, start=1):
        used_area = sum(p["w"] * p["h"] for p in b["placed"])
        tot_vol = sum(p["vol_cm3"] for p in b["placed"])
        max_x = max(p["x0"] + p["w"] for p in b["placed"])
        max_y = max(p["y0"] + p["h"] for p in b["placed"])
        max_z = max(p["z"] for p in b["placed"])
        min_x = min(p["x0"] for p in b["placed"])
        min_y = min(p["y0"] for p in b["placed"])
        est_g = round(tot_vol * 0.62, 0)
        est_h = round(tot_vol * 0.0115, 1)
        mf_file = f"cad/axidraw_a2/bambu_a1/Plate_{pi}_A1_PETG.3mf"
        parts_out = []
        for p in b["placed"]:
            parts_out.append({
                "stl": p["stl"],
                "file": p["rel_file"],
                "id": p["stl"].replace(".stl", ""),
                "name": p["name"],
                "desc_en": p["desc_en"],
                "desc_pl": p["desc_pl"],
                "shared": p["src_tag"] == "shared",
                "x0": p["x0"],
                "y0": p["y0"],
                "w": p["w"],
                "h": p["h"],
                "z": p["z"],
                "rot": p["rot"],
                "vol_cm3": p["vol_cm3"],
                "tris": p["tris"],
            })
        manifest_plates.append({
            "plate": pi,
            "file": mf_file,
            "filename": f"Plate_{pi}_A1_PETG.3mf",
            "ref_stl": f"cad/axidraw_a2/stl/plate_{pi}_tight.stl",
            "size_kb": round((ROOT / mf_file).stat().st_size / 1024.0, 1),
            "parts_count": len(parts_out),
            "utilization_pct": round(used_area / (BED_X * BED_Y) * 100.0, 1),
            "bbox": {"min_x": round(min_x, 1), "min_y": round(min_y, 1), "max_x": round(max_x, 1), "max_y": round(max_y, 1), "max_z": round(max_z, 1)},
            "vol_cm3": round(tot_vol, 2),
            "est_grams_petg": int(est_g),
            "est_hours": est_h,
            "parts": parts_out,
        })

    bambu_check = {}
    if not skip_slice:
        for pi, ppath in enumerate(plate_3mfs, start=1):
            res = slice_check_with_bambu(ppath, 1)
            bambu_check[f"plate_{pi}"] = res
            if res and res.get("filament_g"):
                manifest_plates[pi - 1]["est_grams_petg"] = round(res["filament_g"], 1)
            if res and res.get("estimated_time"):
                manifest_plates[pi - 1]["bambu_time"] = res["estimated_time"]
            print(f"BambuStudio CLI check AxiDraw A2 Plate {pi}:", res)

    manifest = {
        "master_3mf": "cad/axidraw_a2/bambu_a1/A2_AxiDraw_CoreXY_Complete_A1_PETG.3mf",
        "master_size_kb": round(master_3mf.stat().st_size / 1024.0, 1),
        "printer": "Bambu Lab A1 (256 × 256 × 256 mm)",
        "profile": "0.20mm Strength · 4 walls · 25% Gyroid · 0 supports · PETG Basic",
        "total_instances": sum(p["parts_count"] for p in manifest_plates),
        "total_grams_petg": round(sum(p["est_grams_petg"] for p in manifest_plates), 1),
        "plates": manifest_plates,
        "bambu_cli": bambu_check,
    }
    (OUT_DIR / "plates_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote AxiDraw A2 3MF project files & manifest to {OUT_DIR}")
    for mp in manifest_plates:
        print(f"  Plate {mp['plate']}: {mp['parts_count']} parts, {mp['utilization_pct']}% area, bbox={mp['bbox']}, ~{mp['est_grams_petg']}g, {mp['size_kb']} KB")


    # --- Also pack Arduino Uno + CNC Shield v3 complete 3-plate pack + standalone case plate! ---
    ard_specs = []
    for src_tag, stl_name, inst_name, desc_en, desc_pl in PART_SPECS:
        if stl_name == "electronics_case_base.stl":
            ard_specs.append(("ax", "axidraw_arduino_case_base.stl", "axidraw_arduino_case_base",
                              "Arduino Uno R3 + CNC Shield v3 + 5V Buck case base",
                              "Obudowa Arduino Uno R3 + Shield CNC V3 + Buck 5V — dół"))
        elif stl_name == "electronics_case_lid.stl":
            ard_specs.append(("ax", "axidraw_arduino_case_lid.stl", "axidraw_arduino_case_lid",
                              "Ventilated Arduino CNC Shield v3 case lid",
                              "Wentylowana pokrywa obudowy Arduino CNC V3"))
        else:
            ard_specs.append((src_tag, stl_name, inst_name, desc_en, desc_pl))

    ard_base_stl = AX_STL_DIR / "axidraw_arduino_case_base.stl"
    ard_lid_stl = AX_STL_DIR / "axidraw_arduino_case_lid.stl"
    if ard_base_stl.is_file() and ard_lid_stl.is_file():
        ard_items = []
        for src_tag, stl_name, inst_name, desc_en, desc_pl in ard_specs:
            stl_path = (AX_STL_DIR if src_tag == "ax" else SHARED_STL_DIR) / stl_name
            raw = load_stl(stl_path)
            ard_items.append({
                "src_tag": src_tag,
                "stl": stl_name,
                "rel_file": f"cad/axidraw_a2/stl/{stl_name}" if src_tag == "ax" else f"cad/stl/{stl_name}",
                "name": inst_name,
                "desc_en": desc_en,
                "desc_pl": desc_pl,
                "raw": raw,
                "size": raw["size"],
                "vol_cm3": raw["vol_cm3"],
                "tris": len(raw["tris"]),
            })
        ard_bins = pack_maxrects(ard_items)
        ard_master_3mf = OUT_DIR / "A2_AxiDraw_Arduino_Complete_A1_PETG.3mf"
        ard_plate_3mfs = [OUT_DIR / f"Plate_{i}_Arduino_A1_PETG.3mf" for i in range(1, len(ard_bins) + 1)]
        make_3mf(ard_master_3mf, ard_bins, f"A2-AxiDraw Arduino CNC Shield v3 Complete ({len(ard_bins)} Plates — Bambu A1 PETG)", png_list)
        for pi, (b, mf_p) in enumerate(zip(ard_bins, ard_plate_3mfs), start=1):
            t_png = [plate_pngs[pi - 1]] if pi <= len(plate_pngs) and plate_pngs[pi - 1].is_file() else None
            make_3mf(mf_p, [b], f"A2-AxiDraw Arduino Plate {pi} (Bambu A1 PETG)", t_png)

        # Standalone quick-print case-only .3mf (if upgrading from DLC32 -> Arduino CNC Shield v3!)
        case_only_items = [it for it in ard_items if it["stl"].startswith("axidraw_arduino_case_")]
        case_bins = pack_maxrects(case_only_items)
        case_3mf = OUT_DIR / "Plate_Arduino_CNC_Case_A1_PETG.3mf"
        ard_case_png = img_dir / "axidraw_a2_arduino_case.png"
        make_3mf(case_3mf, case_bins, "A2-AxiDraw Arduino Uno + CNC Shield v3 Case Plate (Bambu A1 PETG)", [ard_case_png] if ard_case_png.is_file() else None)

        ard_plates_out = []
        for pi, b in enumerate(ard_bins, start=1):
            used_area = sum(p["w"] * p["h"] for p in b["placed"])
            tot_vol = sum(p["vol_cm3"] for p in b["placed"])
            mf_file = f"cad/axidraw_a2/bambu_a1/Plate_{pi}_Arduino_A1_PETG.3mf"
            parts_out = [{
                "stl": p["stl"], "file": p["rel_file"], "id": p["stl"].replace(".stl", ""),
                "name": p["name"], "desc_en": p["desc_en"], "desc_pl": p["desc_pl"],
                "shared": p["src_tag"] == "shared",
                "x0": p["x0"], "y0": p["y0"], "w": p["w"], "h": p["h"], "z": p["z"],
                "rot": p["rot"], "vol_cm3": p["vol_cm3"], "tris": p["tris"],
            } for p in b["placed"]]
            ard_plates_out.append({
                "plate": pi, "file": mf_file, "filename": f"Plate_{pi}_Arduino_A1_PETG.3mf",
                "size_kb": round((ROOT / mf_file).stat().st_size / 1024.0, 1),
                "parts_count": len(parts_out),
                "utilization_pct": round(used_area / (BED_X * BED_Y) * 100.0, 1),
                "bbox": {
                    "min_x": round(min(p["x0"] for p in b["placed"]), 1),
                    "min_y": round(min(p["y0"] for p in b["placed"]), 1),
                    "max_x": round(max(p["x0"] + p["w"] for p in b["placed"]), 1),
                    "max_y": round(max(p["y0"] + p["h"] for p in b["placed"]), 1),
                    "max_z": round(max(p["z"] for p in b["placed"]), 1),
                },
                "vol_cm3": round(tot_vol, 2),
                "est_grams_petg": int(round(tot_vol * 0.62, 0)),
                "est_hours": round(tot_vol * 0.0115, 1),
                "parts": parts_out,
            })

        ard_bambu_check = {}
        if not skip_slice:
            for pi, ppath in enumerate(ard_plate_3mfs, start=1):
                res = slice_check_with_bambu(ppath, 1)
                ard_bambu_check[f"plate_{pi}"] = res
                if res and res.get("filament_g"):
                    ard_plates_out[pi - 1]["est_grams_petg"] = round(res["filament_g"], 1)
                if res and res.get("estimated_time"):
                    ard_plates_out[pi - 1]["bambu_time"] = res["estimated_time"]
                print(f"BambuStudio CLI check AxiDraw Arduino Plate {pi}:", res)

        ard_manifest = {
            "master_3mf": "cad/axidraw_a2/bambu_a1/A2_AxiDraw_Arduino_Complete_A1_PETG.3mf",
            "case_only_3mf": "cad/axidraw_a2/bambu_a1/Plate_Arduino_CNC_Case_A1_PETG.3mf",
            "master_size_kb": round(ard_master_3mf.stat().st_size / 1024.0, 1),
            "printer": "Bambu Lab A1 (256 × 256 × 256 mm)",
            "profile": "0.20mm Strength · 4 walls · 25% Gyroid · 0 supports · PETG Basic",
            "total_instances": sum(p["parts_count"] for p in ard_plates_out),
            "total_grams_petg": round(sum(p["est_grams_petg"] for p in ard_plates_out), 1),
            "plates": ard_plates_out,
            "bambu_cli": ard_bambu_check,
        }
        (OUT_DIR / "plates_manifest_arduino.json").write_text(json.dumps(ard_manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Wrote Arduino CNC Shield v3 3MF pack ({len(ard_plates_out)} plates, {ard_manifest['total_grams_petg']} g) to {OUT_DIR}")


if __name__ == "__main__":
    main()
