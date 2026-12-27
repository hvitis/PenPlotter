// =============================================================================
// cantilever_rear_pulley_cap.scad — Rear Tail Twin-Idler Return Cap for Y-Arm
// Exports: axidraw_arm_rear_cap.stl
// Bolts cleanly to the rear end of the 640 mm 2040 upright Y-arm (Z=88..128)
// and drops down to carry 2x 20T GT2 toothed return idlers at Z = 60.0 mm
// (centers X=+/-11.635 -> tangent outer runs at exact X=+/-18.0 mm!).
// Prints flat on rear plate (Z=0), zero supports!
// =============================================================================
include <../params.scad>;

RENDER_STANDALONE = true;

// Local PRINT frame:
//   Z_print = 0 is the FRONT mating face touching the rear end of the 2040 Y-arm!
//   +Z_print grows REARWARD (+Y_world).
//   Y_print maps to +Z_world relative to Z_world = 72.0 mm:
//     -> 2040 arm center Z_world = 108.0 => Y_print = +36.0
//     -> Belt plane      Z_world =  60.0 => Y_print = -12.0
// In assembly: translate([HEAD_X, arm_rear_y, 72.0]) rotate([90, 0, 180]) -> wait:
//   rotate([90, 0, 180]) maps (x, y_p, z_p) -> (-x, +z_p, y_p)! Symmetric in X, so exact!
module axidraw_arm_rear_cap() {
    y_arm_c  = arm_z_center - 72.0;       // +36.0
    y_belt   = belt_z - 72.0;             // -12.0
    idler_x  = belt_arm_x - belt_pitch_r; // 11.635 mm (23.27mm center-to-center -> 5.27mm flange gap!)

    difference() {
        union() {
            // 1. Main vertical mounting plate against rear end of 2040 arm (Z_print = 0..10.0)
            linear_extrude(height = 10.0)
            hull() {
                translate([-14,  52]) circle(r = 5, $fn = 20);
                translate([ 14,  52]) circle(r = 5, $fn = 20);
                translate([ 22, -22]) circle(r = 5, $fn = 20);
                translate([-22, -22]) circle(r = 5, $fn = 20);
            }

            // 2. Twin upper & lower clevis shelves straddling the two 20T toothed idlers!
            // Upper shelf sits at Y_print = -3.0 (world Z = 69, clears idler top at Z=64!)
            // Lower shelf sits at Y_print = -21.0 (world Z = 51, clears idler bottom at Z=56!)
            // Double-shear M5 bolts prevent any idler tilt under high belt tension!
            for (yy = [y_belt + 9.0, y_belt - 9.0]) {
                translate([0, yy, 14.0])
                    cube([44.0, 8.0, 28.0], center = true);
            }
        }

        // --- 1. 2x M5 end-tapped holes into rear core of 2040 upright arm (Y_p = +26 & +46) ---
        for (yy = [y_arm_c - 10.0, y_arm_c + 10.0]) {
            translate([0, yy, -eps])
                cylinder(d = m5_clear, h = 12.0 + eps);
            translate([0, yy, 5.4])
                cylinder(d = m5_cbore_d, h = 5.0 + eps);
        }

        // --- 2. 2x Vertical M5 Idler Axle Bores + Captive Bottom Hex Nut Traps ---
        // World vertical axis = Y_print axis; idlers sit at X=+/-11.635, Z_print=18.0!
        for (sx = [-idler_x, idler_x]) {
            translate([sx, y_belt, 18.0])
                rotate([90, 0, 0])
                    cylinder(d = m5_clear, h = 32.0, center = true);
            // Captive hex nut trap on bottom face of lower shelf (Y_print = -25..-20.5)
            translate([sx, y_belt - 11.2, 18.0])
                rotate([90, 0, 0])
                    cylinder(d = m5_nut_af / cos(30), h = m5_nut_h + 0.6, center = true, $fn = 6);
        }

        // --- 3. Rear servo-umbilical zip-tie strain relief hole at top of cap ---
        translate([0, 50.0, -eps])
            cube([10.0, 4.0, 14.0 + eps], center = true);
    }
}

if (RENDER_STANDALONE) {
    axidraw_arm_rear_cap();
}
