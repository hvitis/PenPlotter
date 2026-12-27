// =============================================================================
// print_plates_bambu_a1.scad — Tightly Packed 2-Plate Bambu Lab A1 Layout
// Auto-synced with cad/bambu_a1/plates_manifest.json (21 instances, 0 overlaps)
// Exports: plate_1_tight.stl (PLATE=1), plate_2_tight.stl (PLATE=2)
// =============================================================================
include <params.scad>;
PLATE = 0;

module bed_outline_a1(label_z = -0.6) {
    color([0.92, 0.94, 0.97])
        translate([a1_bed_x/2, a1_bed_y/2, label_z]) cube([a1_bed_x, a1_bed_y, 1.0], center = true);
    color([0.15, 0.39, 0.92])
        translate([a1_bed_x/2, a1_bed_y/2, label_z + 0.08])
        difference() {
            cube([a1_bed_x - 2, a1_bed_y - 2, 1.0], center = true);
            cube([a1_bed_x - 6, a1_bed_y - 6, 1.4], center = true);
        }
}

module plate_1_tight() {
    translate([68.000, 87.000, 0]) rotate([0, 0, 0]) import("stl/electronics_case_base.stl");
    translate([186.000, 78.000, 0]) rotate([0, 0, 90]) import("stl/electronics_case_lid.stl");
    translate([46.000, 173.000, 0]) rotate([0, 0, 90]) import("stl/y_carriage_left.stl");
    translate([130.000, 183.000, 0]) rotate([0, 0, 90]) import("stl/y_carriage_right.stl");
    translate([224.000, 164.000, 0]) rotate([0, 0, 90]) import("stl/corner_idler_left.stl");
    translate([44.636, 231.000, 0]) rotate([0, 0, 90]) import("stl/toolhead_pen_angled_45_60.stl");
    translate([68.640, 231.000, 0]) rotate([0, 0, 0]) import("stl/v2_pen_collar_puck.stl");
    translate([182.127, 232.461, 0]) rotate([0, 0, 90]) import("stl/servo_lift_cam.stl");
    translate([215.130, 226.000, 0]) rotate([0, 0, 0]) import("stl/pen_clamp_thumbwheel.stl");
}

module plate_2_tight() {
    translate([26.000, 67.000, 0]) rotate([0, 0, 0]) import("stl/corner_motor_left.stl");
    translate([142.000, 67.000, 0]) rotate([0, 0, 0]) import("stl/corner_motor_right.stl");
    translate([216.000, 64.000, 0]) rotate([0, 0, 90]) import("stl/corner_idler_right.stl");
    translate([200.000, 118.000, 0]) rotate([0, 0, 0]) import("stl/x_carriage.stl");
    translate([38.000, 120.000, 0]) rotate([0, 0, 0]) import("stl/pen_height_jig.stl");
    translate([83.500, 102.500, 0]) rotate([0, 0, 0]) import("stl/paper_corner_guide.stl");
    translate([83.500, 153.500, 0]) rotate([0, 0, 0]) import("stl/paper_corner_guide.stl");
    translate([134.500, 159.500, 0]) rotate([0, 0, 0]) import("stl/paper_corner_guide.stl");
    translate([185.500, 159.500, 0]) rotate([0, 0, 0]) import("stl/paper_corner_guide.stl");
    translate([142.600, 113.000, 0]) rotate([0, 0, 90]) import("stl/z_slider_kinematic.stl");
    translate([27.000, 151.000, 0]) rotate([0, 0, 0]) import("stl/v2_pen_dock_slot_poc.stl");
    translate([40.500, 209.000, 0]) rotate([0, 0, 90]) import("stl/toolhead_pen_vertical.stl");
}

if (PLATE == 1) { plate_1_tight(); }
else if (PLATE == 2) { plate_2_tight(); }
else {
    color([0.15, 0.39, 0.92]) { plate_1_tight(); translate([280, 0, 0]) plate_2_tight(); }
    bed_outline_a1(); translate([280, 0, 0]) bed_outline_a1();
}
