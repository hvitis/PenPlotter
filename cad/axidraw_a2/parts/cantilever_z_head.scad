// =============================================================================
// cantilever_z_head.scad — Cantilever Nose Z-Carriage + Dual GT2 Front Clamps
// Exports: axidraw_z_head.stl
// Bolts directly onto the front end of the 2040 upright cantilever Y-arm
// (Z = 88..128 mm) and extends downward to carry the EXACT SAME v1 Z-axis core:
//   - Twin 6x80 mm hardened steel shafts (22 mm span, Z_world = 10..90 mm)
//   - Shared z_slider_kinematic.stl + 2x LM6UU + magnetic 90°/55° pen holders!
//   - Stationary MG90S servo (Z_world = 46 mm) + shared servo_lift_cam.stl!
//   - Integrated Left & Right front GT2 belt clamps + M3 tensioners at Z=60 mm!
// Prints flat on rear plate (Z=0), zero supports!
// =============================================================================
include <../params.scad>;

RENDER_STANDALONE = true;

// Local PRINT frame:
//   Z_print = 0 is the REAR mounting face touching front end of 2040 Y-arm (Y = arm_front_y)!
//   +Z_print grows FORWARD (-Y_world) toward the pen!
//   Y_print maps to +Z_world relative to Z_world = 72.0 mm!
//     -> 2040 Y-arm center Z_world = 108.0 => Y_print = +36.0 (spans +16..+56)
//     -> Belt plane        Z_world =  60.0 => Y_print = -12.0 (clamped in backplate Z_p=0..10!)
//     -> Z-shaft center    Z_world =  50.0 => Y_print = -22.0 (80mm shaft spans Z_world = 10..90!)
//     -> MG90S servo       Z_world =  46.0 => Y_print = -26.0 (seated in front Z_p=11..35, clear of belt!)
// In assembly: translate([HEAD_X, arm_front_y, 72.0]) rotate([90, 0, 0]) axidraw_z_head();
module axidraw_z_head() {
    y_arm_c   = arm_z_center - 72.0; // +36.0
    y_belt    = belt_z - 72.0;       // -12.0 (world Z = 60.0)
    y_shaft_c = 50.0 - 72.0;         // -22.0 (world Z = 50.0 -> 80mm shafts span Z=10..90!)
    y_servo   = 46.0 - 72.0;         // -26.0 (world Z = 46.0 -> matches v1 x_carriage exact!)

    difference() {
        union() {
            // 1. Main rigid vertical backplate (Z_print = 0..11.0, 68 mm wide x 108 mm tall)
            linear_extrude(height = 11.0)
            hull() {
                translate([-24,  52]) circle(r = 6, $fn = 24);
                translate([ 24,  52]) circle(r = 6, $fn = 24);
                translate([ 30, -44]) circle(r = 6, $fn = 24);
                translate([-30, -44]) circle(r = 6, $fn = 24);
            }

            // 2. Twin 6mm vertical shaft clamp blocks (exact v1 geometry: +/-11 mm, Z_p=20.5)
            for (sx = [-z_shaft_span/2, z_shaft_span/2]) {
                translate([sx, y_shaft_c - 18.0, 16.0 - eps])
                    cube([13.0, 14.0, 22.0], center = true);
                translate([sx, y_shaft_c + 18.0, 16.0 - eps])
                    cube([13.0, 14.0, 22.0], center = true);
            }

            // 3. Stationary MG90S servo mount bay on +X side (sits cleanly in front at Z_p=11..35!)
            translate([25.0, y_servo, 23.0 - eps])
                cube([18.0, 34.0, 24.0], center = true);

            // 4. Dual GT2 CoreXY front belt anchor bosses (X=+/-18, Y_print=-12, Z_p=0..11)
            for (sx = [-belt_arm_x, belt_arm_x]) {
                translate([sx, y_belt, 5.5])
                    cube([12.0, 16.0, 11.0], center = true);
            }
        }

        // --- 1. 2x M5 end-tapped mounting holes into 2040 V-Slot upright end cores (Y_p=+26 & +46) ---
        for (yy = [y_arm_c - 10.0, y_arm_c + 10.0]) {
            translate([0, yy, -eps])
                cylinder(d = m5_clear, h = 14.0 + eps);
            translate([0, yy, 6.2])
                cylinder(d = m5_cbore_d, h = 5.2 + eps);
        }
        // 2x flanking M5 holes for optional corner angle gusset
        for (sx = [-16, 16]) {
            translate([sx, y_arm_c + 10.0, -eps])
                cylinder(d = m5_clear, h = 14.0 + eps);
        }

        // --- 2. Twin 6mm hardened steel vertical shaft bores + M3 pinch clamps ---
        for (sx = [-z_shaft_span/2, z_shaft_span/2]) {
            translate([sx, y_shaft_c, 20.5])
                rotate([90, 0, 0])
                    cylinder(d = z_shaft_d, h = 64.0, center = true);
            for (sy = [y_shaft_c - 18.0, y_shaft_c + 18.0]) {
                translate([sx, sy, 23.5])
                    cube([1.6, 16.0 + eps, 8.0], center = true);
                translate([sx + (sx < 0 ? -4 : 4), sy, 23.0])
                    rotate([0, 90, 0])
                        cylinder(d = m3_clear, h = 18.0, center = true);
                translate([sx + (sx < 0 ? -6.5 : 6.5), sy, 23.0])
                    rotate([0, 90, 0])
                        cylinder(d = m3_nut_af / cos(30), h = m3_nut_h + 1.0, center = true, $fn = 6);
            }
        }

        // --- 3. MG90S Servo Pocket & M2.5 Ears (Z_p = 11.5..35.5, totally clear of belt Z_p=0..10!) ---
        translate([26.5, y_servo, 23.5])
            cube([mg90s_w + 0.6, mg90s_l + 0.6, 24.0 + eps], center = true);
        translate([26.5, y_servo - 14.0, 23.5])
            cube([7.0, 12.0, 10.0], center = true);
        for (dy = [-mg90s_ear_span/2, mg90s_ear_span/2]) {
            translate([26.5, y_servo + dy, 23.5])
                cylinder(d = m25_clear, h = 28.0 + eps, center = true);
        }
        translate([16.0, y_servo + 5.8, 23.5])
            rotate([0, 90, 0])
                cylinder(d = 12.5, h = 8.0, center = true);

        // --- 4. Dual GT2 Front Belt Clamp Slots & M3 Tensioner Screws (X=+/-18, world Z=60) ---
        for (sx = [-belt_arm_x, belt_arm_x]) {
            translate([sx, y_belt, 5.5])
                cube([3.0, belt_w + 0.9, 14.0], center = true);
            translate([sx, y_belt, 5.5])
                rotate([0, 90, 0])
                    cylinder(d = m3_clear, h = 16.0 + eps, center = true);
            translate([sx + (sx < 0 ? 4.5 : -4.5), y_belt, 5.5])
                rotate([0, 90, 0])
                    cylinder(d = m3_nut_af / cos(30), h = m3_nut_h + 0.8, center = true, $fn = 6);
        }
    }
}

if (RENDER_STANDALONE) {
    axidraw_z_head();
}
