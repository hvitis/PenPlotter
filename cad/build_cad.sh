#!/usr/bin/env bash
set -euo pipefail

# Build all 18 standalone Bambu Lab A1 STLs, 3 arranged build-plate STLs,
# and 5 high-resolution OpenSCAD proof-of-concept renders using Manifold backend.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CAD_DIR="${ROOT_DIR}/cad"
STL_DIR="${CAD_DIR}/stl"
IMG_DIR="${ROOT_DIR}/docs/images"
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
  echo ">> Compiling STL: ${out_file}"
  "${OPENSCAD}" --backend=Manifold -o "${STL_DIR}/${out_file}" "$@" "${CAD_DIR}/${scad_file}"
}

# --- 18 Standalone Printable Parts ---
export_stl "corner_motor_left.stl"         "parts/corner_motor_mount.scad"    -D 'SIDE=-1'
export_stl "corner_motor_right.stl"        "parts/corner_motor_mount.scad"    -D 'SIDE=1'
export_stl "corner_idler_left.stl"         "parts/corner_idler_tower.scad"    -D 'SIDE=-1'
export_stl "corner_idler_right.stl"        "parts/corner_idler_tower.scad"    -D 'SIDE=1'
export_stl "y_carriage_left.stl"           "parts/y_carriage.scad"            -D 'SIDE=-1'
export_stl "y_carriage_right.stl"          "parts/y_carriage.scad"            -D 'SIDE=1'
export_stl "x_carriage.stl"                "parts/x_carriage.scad"
export_stl "z_slider_kinematic.stl"        "parts/z_slider_kinematic.scad"
export_stl "servo_lift_cam.stl"            "parts/servo_lift_cam.scad"
export_stl "toolhead_pen_vertical.stl"     "parts/toolhead_pen_vertical.scad" -D 'PART_MODE="collet"'
export_stl "pen_clamp_thumbwheel.stl"      "parts/toolhead_pen_vertical.scad" -D 'PART_MODE="thumbwheel"'
export_stl "toolhead_pen_angled_45_60.stl" "parts/toolhead_pen_angled.scad"
export_stl "pen_height_jig.stl"            "parts/pen_height_jig.scad"
export_stl "paper_corner_guide.stl"        "parts/paper_corner_guide.scad"
export_stl "electronics_case_base.stl"     "parts/electronics_case.scad"      -D 'PART_MODE="base"'
export_stl "electronics_case_lid.stl"      "parts/electronics_case.scad"      -D 'PART_MODE="lid"'
export_stl "v2_pen_dock_slot_poc.stl"      "parts/v2_pen_dock_slot.scad"      -D 'PART_MODE="dock"'
export_stl "v2_pen_collar_puck.stl"        "parts/v2_pen_dock_slot.scad"      -D 'PART_MODE="puck"'

# --- 2 Tightly Packed Bambu Lab A1 (256x256x256 mm) Build Plate STLs + 3MFs ---
python3 "${CAD_DIR}/pack_bambu_3mf.py"
export_stl "plate_1_tight.stl" "print_plates_bambu_a1.scad" -D 'PLATE=1'
export_stl "plate_2_tight.stl" "print_plates_bambu_a1.scad" -D 'PLATE=2'

# --- 7 Proof-of-Concept Assembly & Print-Bed PNG Renders ---
render_png() {
  local out_png="$1"
  local scad_file="$2"
  shift 2
  echo ">> Rendering PNG: ${out_png}"
  "${OPENSCAD}" --backend=Manifold --imgsize=1600,1100 --colorscheme=ClearSky \
    -o "${IMG_DIR}/${out_png}" "$@" "${CAD_DIR}/${scad_file}"
}

render_png "poc_assembly_a3_iso.png" "assembly.scad" \
  --projection=p --viewall --autocenter \
  --camera=450,-620,460,0,0,28 \
  -D 'CONFIG_MODE="A3"' -D 'PEN_ANGLE_MODE=0' -D 'HEAD_X=40' -D 'HEAD_Y=-15' -D 'Z_LIFT=0'

render_png "poc_assembly_top_corexy.png" "assembly.scad" \
  --projection=o --viewall --autocenter \
  --camera=0,0,1200,0,0,0 \
  -D 'CONFIG_MODE="A3"' -D 'PEN_ANGLE_MODE=0' -D 'HEAD_X=20' -D 'HEAD_Y=10' -D 'Z_LIFT=0'

render_png "poc_toolhead_z_lifter.png" "assembly.scad" \
  --projection=p \
  --camera=130,-230,115,25,-36,42 \
  -D 'CONFIG_MODE="A3"' -D 'PEN_ANGLE_MODE=0' -D 'HEAD_X=25' -D 'HEAD_Y=-10' -D 'Z_LIFT=6'

render_png "poc_v2_a2_multipen_upgrade.png" "assembly.scad" \
  --projection=p --viewall --autocenter \
  --camera=600,-860,600,0,-40,28 \
  -D 'CONFIG_MODE="A2_V2"' -D 'PEN_ANGLE_MODE=1' -D 'HEAD_X=-35' -D 'HEAD_Y=-45' -D 'Z_LIFT=8'

render_png "bambu_plate_1.png" "print_plates_bambu_a1.scad" \
  --projection=o --viewall --autocenter \
  --camera=128,128,900,128,128,0 -D 'PLATE=1'

render_png "bambu_plate_2.png" "print_plates_bambu_a1.scad" \
  --projection=o --viewall --autocenter \
  --camera=128,128,900,128,128,0 -D 'PLATE=2'

render_png "bambu_a1_print_plates.png" "print_plates_bambu_a1.scad" \
  --projection=o --viewall --autocenter \
  --camera=268,128,900,268,128,0 -D 'PLATE=0'

echo "ALL STL EXPORTS, 3MF PACKAGES AND PNG RENDERS COMPLETED SUCCESSFULLY."
