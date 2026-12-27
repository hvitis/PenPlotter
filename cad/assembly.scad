// =============================================================================
// assembly.scad — Full 3D Proof-of-Concept Assembly (A3 Core & A2 v2 Expansion)
// Modes:
//   CONFIG_MODE = "A3"    (600 x 500 mm rails -> 440 x 320 mm travel)
//   CONFIG_MODE = "A2_V2" (600 x 800 mm rails -> 440 x 620 mm + 4-pen dock)
// =============================================================================
include <params.scad>;
use <vitamins.scad>;
use <parts/corner_motor_mount.scad>;
use <parts/corner_idler_tower.scad>;
use <parts/y_carriage.scad>;
use <parts/x_carriage.scad>;
use <parts/z_slider_kinematic.scad>;
use <parts/servo_lift_cam.scad>;
use <parts/toolhead_pen_vertical.scad>;
use <parts/toolhead_pen_angled.scad>;
use <parts/paper_corner_guide.scad>;
use <parts/electronics_case.scad>;
use <parts/v2_pen_dock_slot.scad>;

CONFIG_MODE    = "A3";   // "A3" or "A2_V2"
PEN_ANGLE_MODE = 0;      // 0 = 90° vertical collet, 1 = 55° calligraphy adapter
HEAD_X         = 25.0;   // Carriage X offset from center
HEAD_Y         = -10.0;  // Gantry Y offset from center
Z_LIFT         = 0.0;    // 0.0 = pen down (gravity float), 10.0 = pen up
SHOW_CASE_LID  = false;  // Reveal MKS DLC32 PCB inside electronics case

is_a2     = (CONFIG_MODE == "A2_V2");
y_len     = is_a2 ? frame_y_len_a2 : frame_y_len_a3;
front_y   = -(y_len/2 + 10.0); // Front 600mm rail center (-260 for A3, -410 for A2)
rear_y    =  (y_len/2 + 10.0); // Rear  600mm rail center (+260 for A3, +410 for A2)
paper_w   = is_a2 ? a2_paper_w : a3_paper_w;
paper_d   = is_a2 ? a2_paper_d : a3_paper_d;

printed_col   = [0.94, 0.42, 0.12]; // Bambu Lab PETG Basic Orange
printed_dark  = [0.22, 0.24, 0.28];
belt_a_col    = [0.18, 0.68, 0.96];
belt_b_col    = [0.68, 0.40, 0.96];

module belt_segment(p1, p2, z_c, col) {
    len = norm([p2[0] - p1[0], p2[1] - p1[1]]);
    ang = atan2(p2[1] - p1[1], p2[0] - p1[0]);
    color(col)
    translate([(p1[0] + p2[0])/2, (p1[1] + p2[1])/2, z_c])
        rotate([0, 0, ang])
            cube([len, belt_t, belt_w], center = true);
}

// 1. Surface Grid & ISO Paper Sheet (A3 420x297 or A2 420x594)
color([0.14, 0.16, 0.20])
    translate([0, 32, -1.5]) cube([800, y_len + 280, 3.0], center = true);

translate([0, is_a2 ? 32 : 12, 0]) {
    iso_paper_sheet(paper_w, paper_d);
    // 4x printed surface paper registration corner guides
    for (sx = [-1, 1], sy = [-1, 1]) {
        color(printed_col)
        translate([sx * paper_w/2, sy * paper_d/2, 0])
            rotate([0, 0, (sx == 1 && sy == -1) ? 90 :
                          (sx == 1 && sy ==  1) ? 180 :
                          (sx == -1 && sy == 1) ? 270 : 0])
                paper_corner_guide();
    }
}

// 2. Unchanging 2020 V-Slot Frame Extrusions (Z_center = 24 mm -> 14 mm under-rail slot!)
translate([-rail_x_offset, 0, rail_z]) vslot_2020_y(y_len);
translate([ rail_x_offset, 0, rail_z]) vslot_2020_y(y_len);
translate([0, front_y, rail_z]) vslot_2020_x(frame_x_len);
translate([0, rear_y,  rail_z]) vslot_2020_x(frame_x_len);

// 3. Rear Corner Motor Mounts + Stationary NEMA 17 Stepper Motors + GT2 20T Pulleys
for (s = [-1, 1]) {
    color(printed_col)
    translate([s * rail_x_offset, rear_y, 0])
        corner_motor_mount(s);

    // NEMA 17 mounted at (-/+258, rear_y - 15) flange at Z = 48
    translate([s * belt_pulley_x, rear_y - 15, 48.0])
        nema17_motor();

    // Belt A pulley (left, Z=62) / Belt B pulley (right, Z=70)
    translate([s * belt_pulley_x, rear_y - 15, s == -1 ? belt_z_a : belt_z_b])
        gt2_pulley_20t();
}

// 4. Front Corner Idler Towers + Stacked Dual-Plane GT2 Idlers
for (s = [-1, 1]) {
    color(printed_col)
    translate([s * rail_x_offset, front_y, 0])
        corner_idler_tower(s);

    translate([s * belt_pulley_x, front_y + 15, belt_z_a]) gt2_idler_pulley();
    translate([s * belt_pulley_x, front_y + 15, belt_z_b]) gt2_idler_pulley();
}

// 5. Rear-Mounted MKS DLC32 v2.1 Electronics Enclosure + 240V->12V 5A Power Brick
translate([-95, rear_y + 62, 0]) {
    color(printed_dark) electronics_case_base();
    translate([0, 0, 9.0]) mks_dlc32_board();
    if (SHOW_CASE_LID) {
        color(printed_dark)
        translate([0, 0, 37.0]) rotate([180, 0, 0]) electronics_case_lid();
    }
}
translate([-345, rear_y - 75, 0]) acdc_brick_12v5a();

// 6. Moving Y-Carriages (3-wheel V-Slot) + 600mm Moving X-Bridge
for (s = [-1, 1]) {
    color(printed_col)
    translate([s * rail_x_offset, HEAD_Y, 30.0])
        y_carriage(s);

    // 3x POM V-wheels riding horizontally in Y-rail slots at Z = 24 mm
    for (yy = [-y_wheel_span_y/2, y_wheel_span_y/2]) {
        translate([s * (rail_x_offset + vwheel_offset), HEAD_Y + yy, rail_z])
            pom_vwheel();
    }
    translate([s * (rail_x_offset - vwheel_offset), HEAD_Y, rail_z])
        pom_vwheel();

    // Stacked turning CoreXY GT2 idlers (Plane A & B)
    for (yy = [-belt_front_dy, belt_front_dy]) {
        translate([s * belt_idler_x, HEAD_Y + yy, belt_z_a]) gt2_idler_pulley();
        translate([s * belt_idler_x, HEAD_Y + yy, belt_z_b]) gt2_idler_pulley();
    }
}
translate([0, HEAD_Y, x_bridge_z]) vslot_2020_x(frame_x_len);

// 7. Stacked Orthogonal CoreXY GT2 Belt Routing (Strictly 0°/90°, Zero Crossing!)
// Belt A (Lower Z=62, Blue) — Motor A Rear-Left
belt_segment([-belt_pulley_x - 6.4, rear_y - 15],  [-belt_pulley_x - 6.4, front_y + 15], belt_z_a, belt_a_col);
belt_segment([-belt_idler_x,        front_y + 15], [-belt_idler_x,        HEAD_Y - belt_front_dy], belt_z_a, belt_a_col);
belt_segment([-belt_idler_x,        HEAD_Y - belt_front_dy], [HEAD_X - 24, HEAD_Y - belt_front_dy], belt_z_a, belt_a_col);
belt_segment([ HEAD_X + 24,         HEAD_Y - belt_front_dy], [belt_idler_x, HEAD_Y - belt_front_dy], belt_z_a, belt_a_col);
belt_segment([ belt_idler_x,        HEAD_Y - belt_front_dy], [belt_idler_x, rear_y - 15], belt_z_a, belt_a_col);
belt_segment([ belt_idler_x,        rear_y - 15],  [-belt_pulley_x,       rear_y - 8.6], belt_z_a, belt_a_col);

// Belt B (Upper Z=70, Violet) — Motor B Rear-Right (Exact Mirror)
belt_segment([ belt_pulley_x + 6.4, rear_y - 15],  [ belt_pulley_x + 6.4, front_y + 15], belt_z_b, belt_b_col);
belt_segment([ belt_idler_x,        front_y + 15], [ belt_idler_x,        HEAD_Y - belt_front_dy], belt_z_b, belt_b_col);
belt_segment([ belt_idler_x,        HEAD_Y - belt_front_dy], [HEAD_X + 24, HEAD_Y - belt_front_dy], belt_z_b, belt_b_col);
belt_segment([ HEAD_X - 24,         HEAD_Y - belt_front_dy], [-belt_idler_x, HEAD_Y - belt_front_dy], belt_z_b, belt_b_col);
belt_segment([-belt_idler_x,        HEAD_Y - belt_front_dy], [-belt_idler_x, rear_y - 15], belt_z_b, belt_b_col);
belt_segment([-belt_idler_x,        rear_y - 15],  [ belt_pulley_x,       rear_y - 8.6], belt_z_b, belt_b_col);

// 8. X-Carriage + Fixed Dual 6mm Shafts + MG90S Servo + Moving LM6UU Z-Slide + Kinematic Pen
translate([HEAD_X, HEAD_Y - 10.0, x_bridge_z]) {
    // Rotate printed x_carriage from flat print frame (back at Z=0) to upright front of X-bridge
    rotate([90, 0, 0]) {
        color(printed_col) x_carriage();
    }

    // 3x POM V-wheels riding on X-bridge V-slots
    for (sx = [-x_wheel_span_x/2, x_wheel_span_x/2]) {
        translate([sx, 10.0, vwheel_offset]) rotate([90, 0, 0]) pom_vwheel();
    }
    translate([0, 10.0, -vwheel_offset]) rotate([90, 0, 0]) pom_vwheel();

    // Twin vertical 6mm hardened steel linear shafts fixed in x_carriage
    for (sx = [-z_shaft_span/2, z_shaft_span/2]) {
        translate([sx, -20.5, 4.0]) shaft_6mm(z_shaft_len);
    }

    // MG90S Servo mounted stationary on right (+X) side driving involute lift cam
    translate([26.5, -21.0, 2.0])
        rotate([0, -90, 0])
            mg90s_servo();
    color([0.96, 0.78, 0.14])
    translate([20.0, -21.0, -4.0])
        rotate([0, -90, 0])
            rotate([0, 0, Z_LIFT * 14.0])
                servo_lift_cam();

    // Moving Z-Slider (with 2x LM6UU bearings) moving vertically by Z_LIFT
    translate([0, -20.5, -18.0 + Z_LIFT]) {
        color([0.88, 0.34, 0.08])
            rotate([0, 0, 180])
                z_slider_kinematic();
        for (sx = [-z_shaft_span/2, z_shaft_span/2]) {
            translate([sx, 0, 17.0]) lm6uu_bearing();
        }

        // Swappable Kinematic Pen Toolhead (90° Vertical Collet vs 55° Calligraphy Adapter)
        translate([0, -17.6, 1.0])
        rotate([0, 0, 180]) {
            if (PEN_ANGLE_MODE == 0) {
                color(printed_col) toolhead_pen_vertical();
                color([0.96, 0.78, 0.14])
                    translate([0, 41.5, 14.0]) rotate([-90, 0, 0]) pen_clamp_thumbwheel();
                // Plotter pen centered in V-prism, tip touching Z=0.4 paper at Z_LIFT=0!
                translate([0, 15.5, -27.5])
                    plotter_pen(10.5, 134, [0.16, 0.44, 0.94]);
            } else {
                color(printed_col) toolhead_pen_angled();
                translate([0, 20.0, 18.0])
                    rotate([-35, 0, 0])
                        translate([0, 0, -48.0])
                            plotter_pen(11.5, 136, [0.88, 0.25, 0.56]);
            }
        }
    }
}

// 9. Front 2020 Rail Passive Magnetic Multi-Pen Dock
if (is_a2) {
    // v2 Preview: 4-color passive M6 dock bank along elevated front 2020 rail
    dock_colors = [
        [0.05, 0.70, 0.85],
        [0.92, 0.28, 0.60],
        [0.94, 0.72, 0.08],
        [0.08, 0.74, 0.46]
    ];
    for (i = [0 : 3]) {
        dx = -105 + i * 70;
        translate([dx, front_y + 10.0, 13.0]) {
            color(printed_col) v2_pen_dock_slot();
            color([0.95, 0.58, 0.22])
                translate([0, 24.5, 14.0]) v2_pen_collar_puck();
            translate([0, 24.5, -1.0])
                plotter_pen(10.0, 128, dock_colors[i]);
        }
    }
} else {
    // v1 A3 POC: 1x proof-of-concept passive dock module validating upgrade geometry
    translate([175, front_y + 10.0, 13.0]) {
        color(printed_col) v2_pen_dock_slot();
        color([0.95, 0.58, 0.22])
            translate([0, 24.5, 14.0]) v2_pen_collar_puck();
    }
}
