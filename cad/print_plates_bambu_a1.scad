// =============================================================================
// print_plates_bambu_a1.scad — Pre-Arranged Bambu Lab A1 (256 x 256 x 256 mm)
//                               Zero-Support Build Plates
// Exports:
//   plate_1_structural.stl        (PLATE=1 — 4 corners + 2 Y-carriages)
//   plate_2_motion_and_tools.stl  (PLATE=2 — X-carriage, Z-slider, cam, collets, jigs, dock)
//   plate_3_electronics_case.stl  (PLATE=3 — MKS DLC32 base & lid + 4x corner paper guides)
// Default PLATE=0 shows all 3 build plates side-by-side for visual preview!
// =============================================================================
include <params.scad>;
use <parts/corner_motor_mount.scad>;
use <parts/corner_idler_tower.scad>;
use <parts/y_carriage.scad>;
use <parts/x_carriage.scad>;
use <parts/z_slider_kinematic.scad>;
use <parts/servo_lift_cam.scad>;
use <parts/toolhead_pen_vertical.scad>;
use <parts/toolhead_pen_angled.scad>;
use <parts/pen_height_jig.scad>;
use <parts/paper_corner_guide.scad>;
use <parts/electronics_case.scad>;
use <parts/v2_pen_dock_slot.scad>;

PLATE = 0; // 0 = show all 3 plates with A1 outlines, 1/2/3 = export single plate STL

module bed_outline_a1(label_z = -0.6) {
    color([0.22, 0.24, 0.28])
        translate([a1_bed_x/2, a1_bed_y/2, label_z])
            cube([a1_bed_x, a1_bed_y, 1.0], center = true);
    color([0.45, 0.48, 0.54])
        translate([a1_bed_x/2, a1_bed_y/2, label_z + 0.05])
            difference() {
                cube([a1_bed_x - 2, a1_bed_y - 2, 1.0], center = true);
                cube([a1_bed_x - 8, a1_bed_y - 8, 1.4], center = true);
            }
}

// Plate 1: Structural Corners & Y-Carriages (~190 g PETG, ~3.4 h)
// Carefully spaced inside [10..246, 10..246] with >= 10 mm clear gap between every part!
module plate_1_structural() {
    // Row 1 (bottom, Y footprint ~12..84): Rear Left & Right Motor Mounts
    // Motor mount spans local X=[-20..+56], Y=[-51..+22] (76x73 mm)
    translate([ 34,  62, 0]) corner_motor_mount(-1);
    translate([222,  62, 0]) corner_motor_mount( 1);

    // Row 2 (middle, Y footprint ~94..165): Front Left & Right Idler Towers
    // Idler tower spans local X=[-20..+48], Y=[-21..+50] (68x71 mm)
    translate([ 34, 114, 0]) corner_idler_tower(-1);
    translate([222, 114, 0]) corner_idler_tower( 1);

    // Row 3 (top, Y footprint ~176..245): Left & Right Y-Carriages rotated 90 deg
    // Rotated Y-carriage spans ~80x69 mm
    translate([ 78, 206, 0]) rotate([0, 0,  90]) y_carriage(-1);
    translate([178, 206, 0]) rotate([0, 0, -90]) y_carriage( 1);
}

// Plate 2: Precision Motion, Z-Slide, Toolheads, Cam, Calibration Jig & POC Dock (~135 g PETG, ~2.3 h)
module plate_2_motion_and_tools() {
    translate([ 54,  52, 0]) x_carriage();
    translate([142,  46, 0]) z_slider_kinematic();
    translate([214,  48, 0]) servo_lift_cam();

    translate([ 50, 122, 0]) toolhead_pen_vertical();
    translate([112, 138, 0]) pen_clamp_thumbwheel();
    translate([174, 120, 0]) toolhead_pen_angled();

    translate([ 58, 208, 0]) pen_height_jig();
    translate([148, 194, 0]) v2_pen_dock_slot();
    translate([218, 212, 0]) v2_pen_collar_puck();
}

// Plate 3: MKS DLC32 Electronics Enclosure + 4x Paper Corner Guides (~95 g PETG, ~1.8 h)
// Case base = 124 x 123 (w/ rear ears), Case lid = 104 x 124 rotated 90 deg
// Positioned side-by-side: base X=[10..134], lid X=[144..248] (10 mm clear gap!)
module plate_3_electronics_case() {
    translate([ 72,  86, 0]) electronics_case_base();
    translate([196,  76, 0]) rotate([0, 0, 90]) electronics_case_lid();

    // 4x Low-profile A3/A2 paper registration guides (each ~44 x 44 mm, X=[22..234])
    translate([ 34, 186, 0]) paper_corner_guide();
    translate([ 90, 186, 0]) paper_corner_guide();
    translate([146, 186, 0]) paper_corner_guide();
    translate([202, 186, 0]) paper_corner_guide();
}

if (PLATE == 1) {
    plate_1_structural();
} else if (PLATE == 2) {
    plate_2_motion_and_tools();
} else if (PLATE == 3) {
    plate_3_electronics_case();
} else {
    color([0.94, 0.42, 0.12]) {
        translate([0,   0, 0]) plate_1_structural();
        translate([285, 0, 0]) plate_2_motion_and_tools();
        translate([570, 0, 0]) plate_3_electronics_case();
    }
    translate([0,   0, 0]) bed_outline_a1();
    translate([285, 0, 0]) bed_outline_a1();
    translate([570, 0, 0]) bed_outline_a1();
}
