#!/usr/bin/env bash
set -euo pipefail

# Build all 7 new A2-AxiDraw CoreXY Cantilever STLs, auto-pack 2 tight Bambu Lab A1
# .3mf build plates (including 9 shared v1 toolhead/Z/electronics STLs = 22 instances),
# compile 2 plate STLs, and render 7 OpenSCAD Manifold PNG views.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
AX_DIR="${ROOT_DIR}/cad/axidraw_a2"
STL_DIR="${AX_DIR}/stl"
IMG_DIR="${ROOT_DIR}/docs/images/axidraw_a2"
OPENSCAD="/opt/homebrew/bin/openscad"

if [[ ! -x "${OPENSCAD}" ]]; then
  echo "ERROR: OpenSCAD binary not found at ${OPENSCAD}" >&2
  exit 1
fi

mkdir -p "${STL_DIR}" "${IMG_DIR}"

export_stl() {
  local out_file="$1"
  local scad_file="$2"
  shift 2
  echo ">> Compiling AxiDraw A2 STL: ${out_file}"
  "${OPENSCAD}" --backend=Manifold -o "${STL_DIR}/${out_file}" "$@" "${AX_DIR}/${scad_file}"
}

# --- 7 New AxiDraw A2 Cantilever Standalone Parts ---
export_stl "axidraw_pedestal_left.stl"  "parts/pedestal_motor_mount.scad"       -D 'SIDE=-1'
export_stl "axidraw_pedestal_right.stl" "parts/pedestal_motor_mount.scad"       -D 'SIDE=1'
export_stl "axidraw_center_foot.stl"    "parts/center_support_foot.scad"
export_stl "axidraw_x_carriage.stl"     "parts/central_x_carriage.scad"
export_stl "axidraw_z_head.stl"         "parts/cantilever_z_head.scad"
export_stl "axidraw_arm_rear_cap.stl"      "parts/cantilever_rear_pulley_cap.scad"
export_stl "axidraw_cable_clip.stl"        "parts/rail_cable_clip.scad"
export_stl "axidraw_arduino_case_base.stl" "parts/arduino_cnc_case.scad" -D 'PART_MODE="base"'
export_stl "axidraw_arduino_case_lid.stl"  "parts/arduino_cnc_case.scad" -D 'PART_MODE="lid"'

# --- First pack pass to generate print_plates_bambu_a1.scad ---
python3 "${AX_DIR}/pack_bambu_3mf.py" --skip-slice
export_stl "plate_1_tight.stl" "print_plates_bambu_a1.scad" -D 'PLATE=1'
export_stl "plate_2_tight.stl" "print_plates_bambu_a1.scad" -D 'PLATE=2'
export_stl "plate_3_tight.stl" "print_plates_bambu_a1.scad" -D 'PLATE=3'

# --- Render 7 High-Resolution OpenSCAD Manifold PNGs ---
render_png() {
  local out_png="$1"
  local scad_file="$2"
  shift 2
  echo ">> Rendering AxiDraw A2 PNG: ${out_png}"
  "${OPENSCAD}" --backend=Manifold --imgsize=1600,1100 --colorscheme=ClearSky \
    -o "${IMG_DIR}/${out_png}" "$@" "${AX_DIR}/${scad_file}"
}

render_png "axidraw_a2_iso.png" "assembly.scad" \
  --projection=p --viewall --autocenter \
  --camera=580,-660,500,20,60,40 \
  -D 'PEN_ANGLE_MODE=0' -D 'HEAD_X=115' -D 'HEAD_Y_EXT=235' -D 'Z_LIFT=0'

render_png "axidraw_a2_top_corexy.png" "assembly.scad" \
  --projection=o --viewall --autocenter \
  --camera=0,110,1600,0,110,0 \
  -D 'PEN_ANGLE_MODE=0' -D 'HEAD_X=115' -D 'HEAD_Y_EXT=210' -D 'Z_LIFT=0'

render_png "axidraw_a2_carriage_detail.png" "assembly.scad" \
  --projection=p \
  --camera=300,80,220,115,300,72 \
  -D 'PEN_ANGLE_MODE=0' -D 'HEAD_X=115' -D 'HEAD_Y_EXT=210' -D 'Z_LIFT=4'

render_png "axidraw_a2_z_head.png" "assembly.scad" \
  --projection=p \
  --camera=245,-225,135,115,-35,52 \
  -D 'PEN_ANGLE_MODE=1' -D 'HEAD_X=115' -D 'HEAD_Y_EXT=235' -D 'Z_LIFT=6'

render_png "axidraw_a2_plate_1.png" "print_plates_bambu_a1.scad" \
  --projection=o --viewall --autocenter \
  --camera=128,128,900,128,128,0 -D 'PLATE=1'

render_png "axidraw_a2_plate_2.png" "print_plates_bambu_a1.scad" \
  --projection=o --viewall --autocenter \
  --camera=128,128,900,128,128,0 -D 'PLATE=2'

render_png "axidraw_a2_plate_3.png" "print_plates_bambu_a1.scad" \
  --projection=o --viewall --autocenter \
  --camera=128,128,900,128,128,0 -D 'PLATE=3'

render_png "axidraw_a2_bambu_plates.png" "print_plates_bambu_a1.scad" \
  --projection=o --viewall --autocenter \
  --camera=408,128,1200,408,128,0 -D 'PLATE=0'

render_png "axidraw_a2_arduino_case.png" "arduino_case_preview.scad" \
  --projection=p --viewall --autocenter \
  --camera=165,-245,195,0,-40,22

# --- Re-pack 3MFs so embedded plate_1.png & plate_2.png thumbnails are inside every .3mf! ---
python3 "${AX_DIR}/pack_bambu_3mf.py"

echo "ALL AXIDRAW A2 STLS, 3MF PACKAGES AND PNG RENDERS COMPLETED SUCCESSFULLY."
