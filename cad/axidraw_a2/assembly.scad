// =============================================================================
// assembly.scad — Full 3D Proof-of-Concept Assembly: A2-AxiDraw CoreXY Cantilever
// "Ramię wspornikowe CoreXY w stylu AxiDraw" for ISO A2 Landscape (594 x 420 mm)
// =============================================================================
include <params.scad>;
use <vitamins.scad>;
use <parts/pedestal_motor_mount.scad>;
use <parts/center_support_foot.scad>;
use <parts/central_x_carriage.scad>;
use <parts/cantilever_z_head.scad>;
use <parts/cantilever_rear_pulley_cap.scad>;
use <parts/rail_cable_clip.scad>;
// Shared unchanged v1 Z-slider, cam, magnetic toolheads, paper guides & DLC32 case!
use <../parts/z_slider_kinematic.scad>;
use <../parts/servo_lift_cam.scad>;
use <../parts/toolhead_pen_vertical.scad>;
use <../parts/toolhead_pen_angled.scad>;
use <../parts/paper_corner_guide.scad>;
use <../parts/electronics_case.scad>;

PEN_ANGLE_MODE = 0;      // 0 = 90° vertical collet, 1 = 55° calligraphy adapter
HEAD_X         = 45.0;   // Carriage X offset from center ([-305 .. +305])
HEAD_Y_EXT     = 220.0;  // Cantilever forward Y extension ([0 .. 440], 220 = center of A2!)
Z_LIFT         = 0.0;    // 0.0 = pen down (gravity float), 10.0 = pen up
SHOW_CASE_LID  = false;  // Reveal MKS DLC32 PCB inside electronics case

arm_front_y = arm_front_y_home - HEAD_Y_EXT;
arm_rear_y  = arm_front_y + arm_len;
arm_mid_y   = (arm_front_y + arm_rear_y) / 2.0;

printed_col  = [0.15, 0.39, 0.92]; // Blueprint Cobalt PETG
printed_acc  = [0.94, 0.42, 0.12]; // High-contrast Orange shared Z-slider / cam accents
printed_dark = [0.22, 0.24, 0.28];
belt_col     = [0.12, 0.62, 0.96];

module belt_segment(p1, p2, z_c, col) {
    len = norm([p2[0] - p1[0], p2[1] - p1[1]]);
    ang = atan2(p2[1] - p1[1], p2[0] - p1[0]);
    color(col)
    translate([(p1[0] + p2[0])/2, (p1[1] + p2[1])/2, z_c])
        rotate([0, 0, ang])
            cube([len, belt_t, belt_w], center = true);
}

// 1. Open Desk Surface & Unobstructed 3-Sided ISO A2 Landscape Sheet (594 x 420 mm)
color([0.14, 0.16, 0.20])
    translate([0, 140, -1.5]) cube([1120, 960, 3.0], center = true);

translate([0, paper_cy, 0]) {
    iso_paper_sheet(a2_paper_w, a2_paper_d);
    for (sx = [-1, 1], sy = [-1, 1]) {
        color(printed_col)
        translate([sx * a2_paper_w/2, sy * a2_paper_d/2, 0])
            rotate([0, 0, (sx == 1 && sy == -1) ? 90 :
                          (sx == 1 && sy ==  1) ? 180 :
                          (sx == -1 && sy == 1) ? 270 : 0])
                paper_corner_guide();
    }
}

// 2. Stationary Rear 4040 V-Slot X-Beam (900 mm) + MGN12 X-Rail (800 mm)
translate([0, beam_y, beam_z_center]) vslot_4040_x(beam_x_len);
translate([0, x_rail_y, beam_z_top])  mgn12_rail_x(x_rail_len);

// 3. Left & Right Anti-Tip Motor Pedestals + Center Support Foot + Stationary NEMA 17s
for (s = [-1, 1]) {
    color(printed_col)
    translate([s * beam_x_len / 2, beam_y, 0])
        axidraw_pedestal(s);

    // Stationary NEMA 17 inside rear pedestal bay (flange Z = 46 -> shaft rises Z=46..70)
    translate([s * motor_x, motor_y, motor_flange_z])
        nema17_motor();

    // 20T GT2 Drive Pulley centered on single CoreXY belt plane Z = 60.0 mm
    translate([s * motor_x, motor_y, belt_z])
        gt2_pulley_20t();
}
color(printed_col)
translate([0, beam_y, 0])
    axidraw_center_foot();

// Snap-in V-slot cable clips along rear 4040 beam
for (cx = [-240, 240]) {
    color(printed_dark)
    translate([cx, beam_y + 20, 26])
        rotate([-90, 0, 0]) axidraw_cable_clip();
}

// 4. Rear-Mounted MKS DLC32 v2.1 Electronics Case (Shared v1 STL!) + Sealed 12V 5A Brick
translate([-190, beam_y + 74, 0]) {
    color(printed_dark) electronics_case_base();
    translate([0, 0, 9.0]) mks_dlc32_board();
    if (SHOW_CASE_LID) {
        color(printed_dark)
        translate([0, 0, 37.0]) rotate([180, 0, 0]) electronics_case_lid();
    }
}
translate([-355, beam_y + 100, 0]) acdc_brick_12v5a();

// 5. Central X-Carriage + Twin MGN12H X-Blocks + Twin MGN12H Y-Blocks + 4x Smooth Idlers
for (sx = [-x_block_span/2, x_block_span/2]) {
    translate([HEAD_X + sx, x_rail_y, beam_z_top]) mgn12h_block_x();
}
color(printed_col)
translate([HEAD_X, 300.0, x_car_deck_top_z])
    rotate([180, 0, 0])
        axidraw_x_carriage();

// 4x Smooth GT2 turning idlers mounted under Central X-Carriage at Z = 60.0 mm
for (sx = [-car_idler_x, car_idler_x], yy = [car_idler_front_y, car_idler_rear_y]) {
    translate([HEAD_X + sx, yy, belt_z]) gt2_idler_pulley();
}

// 2x Inverted MGN12H Y-Blocks bolted on top of Central X-Carriage deck (Z = 75..88)
for (yy = [y_block_front_y, y_block_rear_y]) {
    translate([HEAD_X, yy, x_car_deck_top_z]) mgn12h_block_y_inverted();
}

// 6. Sliding 640 mm 2040 Upright Cantilever Y-Arm + 600 mm MGN12 Y-Rail + Rear Return Cap
translate([HEAD_X, arm_mid_y, y_rail_top_z - mgn12_rail_h]) mgn12_rail_y(y_rail_len);
translate([HEAD_X, arm_mid_y, arm_z_center])                vslot_2040_y_upright(arm_len);

color(printed_col)
translate([HEAD_X, arm_rear_y, 72.0])
    rotate([90, 0, 180])
        axidraw_arm_rear_cap();

// Twin 20T toothed return idlers on rear tail cap (X = +/-11.635 -> outer runs at +/-18.0)
for (sx = [-(belt_arm_x - belt_pitch_r), (belt_arm_x - belt_pitch_r)]) {
    translate([HEAD_X + sx, arm_rear_y + 18.0, belt_z]) gt2_idler_pulley();
}

// 7. Single-Plane Zero-Crossing AxiDraw CoreXY Belt Routing (Z = 60.0 mm, exact constant length!)
// L1: Front-Left Anchor -> Carriage Idler 1 (Left-Front)
belt_segment([HEAD_X - belt_arm_x, arm_front_y - 4], [HEAD_X - belt_arm_x, car_idler_front_y], belt_z, belt_col);
// L2: Carriage Idler 1 -> Motor A (-432, front tangent)
belt_segment([HEAD_X - car_idler_x, belt_x_front_y], [-motor_x, belt_x_front_y], belt_z, belt_col);
// L3: Motor A (-432, rear tangent) -> Carriage Idler 3 (Left-Rear)
belt_segment([-motor_x, belt_x_rear_y], [HEAD_X - car_idler_x, belt_x_rear_y], belt_z, belt_col);
// L4: Carriage Idler 3 -> Rear Tail Left Idler
belt_segment([HEAD_X - belt_arm_x, car_idler_rear_y], [HEAD_X - belt_arm_x, arm_rear_y + 18.0], belt_z, belt_col);
// Rear cross link across twin tail idlers
belt_segment([HEAD_X - (belt_arm_x - belt_pitch_r), arm_rear_y + 18.0 + belt_pitch_r],
             [HEAD_X + (belt_arm_x - belt_pitch_r), arm_rear_y + 18.0 + belt_pitch_r], belt_z, belt_col);
// L5: Rear Tail Right Idler -> Carriage Idler 4 (Right-Rear)
belt_segment([HEAD_X + belt_arm_x, arm_rear_y + 18.0], [HEAD_X + belt_arm_x, car_idler_rear_y], belt_z, belt_col);
// L6: Carriage Idler 4 -> Motor B (+432, rear tangent)
belt_segment([HEAD_X + car_idler_x, belt_x_rear_y], [motor_x, belt_x_rear_y], belt_z, belt_col);
// L7: Motor B (+432, front tangent) -> Carriage Idler 2 (Right-Front)
belt_segment([motor_x, belt_x_front_y], [HEAD_X + car_idler_x, belt_x_front_y], belt_z, belt_col);
// L8: Carriage Idler 2 -> Front-Right Anchor
belt_segment([HEAD_X + belt_arm_x, car_idler_front_y], [HEAD_X + belt_arm_x, arm_front_y - 4], belt_z, belt_col);

// 8. Cantilever Nose Z-Head + Shared v1 Twin 6mm Shafts, MG90S Servo, LM6UU Slider & Toolhead!
translate([HEAD_X, arm_front_y, 72.0]) {
    color(printed_col)
    rotate([90, 0, 0])
        axidraw_z_head();

    // Shared twin 6x80 mm hardened steel shafts (center Z_world = 50 -> span Z=10..90 mm!)
    for (sx = [-z_shaft_span/2, z_shaft_span/2]) {
        translate([sx, -20.5, -22.0]) shaft_6mm(z_shaft_len);
    }

    // Shared MG90S servo & yellow involute lift cam
    translate([26.5, -23.5, -26.0])
        rotate([0, -90, 0])
            mg90s_servo();
    color([0.96, 0.78, 0.14])
    translate([20.0, -23.5, -32.0])
        rotate([0, -90, 0])
            rotate([0, 0, Z_LIFT * 14.0])
                servo_lift_cam();

    // Shared moving LM6UU Z-Slider (base at Z_world = 28.0 + Z_LIFT -> exact v1 match!)
    translate([0, -20.5, -44.0 + Z_LIFT]) {
        color(printed_acc)
            rotate([0, 0, 180])
                z_slider_kinematic();
        for (sx = [-z_shaft_span/2, z_shaft_span/2]) {
            translate([sx, 0, 17.0]) lm6uu_bearing();
        }

        // Shared Magnetic 60° Kinematic Toolheads (90° Vertical Collet vs 55° Calligraphy!)
        translate([0, -17.6, 1.0])
        rotate([0, 0, 180]) {
            if (PEN_ANGLE_MODE == 0) {
                color(printed_col) toolhead_pen_vertical();
                color([0.96, 0.78, 0.14])
                    translate([0, 41.5, 14.0]) rotate([-90, 0, 0]) pen_clamp_thumbwheel();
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
