// =============================================================================
// x_carriage.scad — 3-Wheel X-Carriage + Dual GT2 Tensioners + 6mm Shaft Clamps
//                    + Stationary MG90S Servo Mount
// Exports: x_carriage.stl
// Print flat on back plate (Z=0), zero supports!
// =============================================================================
include <../params.scad>;

RENDER_STANDALONE = true;

// Print coordinate frame: back plate rests on Z=0, toolhead mounts grow in +Z.
// In assembly: rotated upright against the front face of the X-bridge (Y = gantry_y - 10).
module x_carriage() {
    difference() {
        union() {
            // Main V-wheel carriage plate (70 x 56 x 9.0 mm)
            linear_extrude(height = 9.0)
            hull() {
                translate([-26,  20]) circle(r = 8, $fn = 24);
                translate([ 26,  20]) circle(r = 8, $fn = 24);
                translate([ 14, -22]) circle(r = 8, $fn = 24);
                translate([-14, -22]) circle(r = 8, $fn = 24);
            }

            // Twin vertical 6mm hardened steel shaft clamp towers (fixed shafts, moving LM6UU Z-slider)
            // Shaft span = 22mm (+/-11mm in X), shaft centerline at Z=21.0 above back face
            for (sx = [-z_shaft_span/2, z_shaft_span/2]) {
                // Bottom shaft clamp block
                translate([sx, -18, 15.0 - eps])
                    cube([13.0, 14.0, 22.0], center = true);
                // Top shaft clamp block
                translate([sx,  18, 15.0 - eps])
                    cube([13.0, 14.0, 22.0], center = true);
            }

            // Integrated top/bottom GT2 belt anchor & M3 screw tensioner lugs (both Belt A & Belt B!)
            for (sx = [-26, 26]) {
                translate([sx, 14, 15.0 - eps])
                    cube([14.0, 20.0, 22.0], center = true);
            }

            // Stationary MG90S servo mount ear block on +X side (faces cam toward center)
            translate([25, -4, 18.0 - eps])
                cube([18.0, 34.0, 28.0], center = true);
        }

        // --- 1. 3x POM V-Wheel Bores (2 top fixed M5 + 1 bottom eccentric spacer) ---
        for (sx = [-x_wheel_span_x/2, x_wheel_span_x/2]) {
            translate([sx, vwheel_offset, -eps])
                cylinder(d = fixed_wheel_d, h = 11.0 + eps);
            translate([sx, vwheel_offset, 5.2])
                cylinder(d = m5_cbore_d, h = 4.2 + eps);
        }
        // Bottom eccentric wheel bore (7.2mm OD eccentric spacer)
        translate([0, -vwheel_offset, -eps])
            cylinder(d = eccentric_od_d, h = 12.0 + eps);

        // --- 2. Fixed 6mm Vertical Steel Shaft Bores + M3 Pinch Slits ---
        for (sx = [-z_shaft_span/2, z_shaft_span/2]) {
            translate([sx, 0, 20.5])
                rotate([90, 0, 0])
                    cylinder(d = z_shaft_d, h = 62.0, center = true);
            // Pinch slits on top & bottom clamp bosses
            for (sy = [-18, 18]) {
                translate([sx, sy, 23.5])
                    cube([1.6, 16.0 + eps, 8.0], center = true);
                translate([sx + (sx < 0 ? -4 : 4), sy, 23.0])
                    rotate([0, 90, 0])
                        cylinder(d = m3_clear, h = 18.0, center = true);
                // Captive M3 nut trap
                translate([sx + (sx < 0 ? -6.5 : 6.5), sy, 23.0])
                    rotate([0, 90, 0])
                        cylinder(d = m3_nut_af / cos(30), h = m3_nut_h + 1.0, center = true, $fn = 6);
            }
        }

        // --- 3. Dual-Plane GT2 Belt Clamp & Tensioning Slots (left/right X-side) ---
        for (sx = [-26, 26]) {
            // Lower belt plane (A) channel & upper belt plane (B) channel
            for (bz = [14.0, 22.0]) {
                translate([sx, 14, bz])
                    cube([15.0 + eps, 3.0, belt_w + 0.8], center = true);
            }
            // M3 horizontal tensioner screw bore + captive nut trap
            translate([sx, 14, 18.0])
                rotate([0, 90, 0])
                    cylinder(d = m3_clear, h = 20.0 + eps, center = true);
            translate([sx + (sx < 0 ? 5.5 : -5.5), 14, 18.0])
                rotate([0, 90, 0])
                    cylinder(d = m3_nut_af / cos(30), h = m3_nut_h + 0.8, center = true, $fn = 6);
        }

        // --- 4. MG90S Servo Pocket + M2.5 Mounting Holes (shaft pokes in -X toward cam follower pin!) ---
        translate([26.5, -4, 21.0])
            cube([mg90s_w + 0.6, mg90s_l + 0.6, 26.0], center = true);
        // Wire exit channel at bottom of servo pocket
        translate([26.5, -18, 21.0])
            cube([7.0, 12.0, 10.0], center = true);
        // 2x M2.5 mounting holes for MG90S ears (28mm span)
        for (dy = [-mg90s_ear_span/2, mg90s_ear_span/2]) {
            translate([26.5, -4 + dy, 21.0])
                cylinder(d = m25_clear, h = 28.0 + eps, center = true);
        }
        // Circular clearance for servo output gear boss
        translate([16.0, -4 + 5.8, 21.0])
            rotate([0, 90, 0])
                cylinder(d = 12.5, h = 8.0, center = true);
    }
}

if (RENDER_STANDALONE) {
    x_carriage();
}
