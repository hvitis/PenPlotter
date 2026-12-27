// =============================================================================
// print_plates_bambu_a1.scad — Auto-synced 2-Plate Bambu Lab A1 Layout (AxiDraw A2)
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
    translate([80.000, 78.000, -0.000]) rotate([0, 0, 0]) import("stl/axidraw_x_carriage.stl");
    translate([170.000, 86.000, -0.000]) rotate([0, 0, 0]) import("stl/axidraw_pedestal_left.stl");
    translate([86.000, 224.000, -0.000]) rotate([0, 0, 90]) import("stl/axidraw_pedestal_right.stl");
    translate([217.000, 197.000, -0.000]) rotate([0, 0, 90]) import("stl/axidraw_arm_rear_cap.stl");
    translate([176.700, 236.000, -0.000]) rotate([0, 0, 90]) import("stl/axidraw_cable_clip.stl");
    translate([206.400, 236.000, -0.000]) rotate([0, 0, 90]) import("stl/axidraw_cable_clip.stl");
    translate([236.100, 236.000, -0.000]) rotate([0, 0, 90]) import("stl/axidraw_cable_clip.stl");
    translate([236.000, 25.000, -0.000]) rotate([0, 0, 0]) import("stl/axidraw_cable_clip.stl");
    translate([16.000, 156.000, -0.000]) rotate([0, 0, 0]) import("../stl/pen_clamp_thumbwheel.stl");
}

module plate_2_tight() {
    translate([68.000, 87.000, -0.000]) rotate([0, 0, 0]) import("../stl/electronics_case_base.stl");
    translate([186.000, 78.000, -0.000]) rotate([0, 0, 90]) import("../stl/electronics_case_lid.stl");
    translate([64.000, 179.000, -0.000]) rotate([0, 0, 90]) import("stl/axidraw_z_head.stl");
    translate([145.000, 176.000, -0.000]) rotate([0, 0, 90]) import("../stl/pen_height_jig.stl");
    translate([185.500, 153.500, -0.000]) rotate([0, 0, 0]) import("../stl/paper_corner_guide.stl");
    translate([185.500, 204.500, -0.000]) rotate([0, 0, 0]) import("../stl/paper_corner_guide.stl");
    translate([138.000, 224.500, -0.000]) rotate([0, 0, 0]) import("../stl/z_slider_kinematic.stl");
    translate([14.127, 235.461, -0.000]) rotate([0, 0, 90]) import("../stl/servo_lift_cam.stl");
}

module plate_3_tight() {
    translate([28.000, 83.000, -0.000]) rotate([0, 0, 0]) import("stl/axidraw_center_foot.stl");
    translate([15.500, 167.500, -0.000]) rotate([0, 0, 0]) import("../stl/paper_corner_guide.stl");
    translate([63.500, 25.500, -0.000]) rotate([0, 0, 0]) import("../stl/paper_corner_guide.stl");
    translate([40.500, 226.000, -0.000]) rotate([0, 0, 90]) import("../stl/toolhead_pen_vertical.stl");
    translate([88.136, 224.000, -0.000]) rotate([0, 0, 90]) import("../stl/toolhead_pen_angled_45_60.stl");
}

if (PLATE == 1) { plate_1_tight(); }
else if (PLATE == 2) { plate_2_tight(); }
else if (PLATE == 3) { plate_3_tight(); }
else {
    color([0.15, 0.39, 0.92]) { plate_1_tight(); translate([280, 0, 0]) plate_2_tight(); translate([560, 0, 0]) plate_3_tight(); }
    bed_outline_a1(); translate([280, 0, 0]) bed_outline_a1(); translate([560, 0, 0]) bed_outline_a1();
}
