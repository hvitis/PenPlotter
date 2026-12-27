// =============================================================================
// v2_pen_dock_slot.scad — Proof-of-Concept Passive Magnetic Multi-Pen Dock Slot
//                          + Standardized Pen Collar Puck (for M6 Switching)
// Exports: v2_pen_dock_slot_poc.stl (PART_MODE="dock")
//          v2_pen_collar_puck.stl   (PART_MODE="puck")
// Bolts straight onto the elevated front 600mm 2020 V-Slot rail in v2!
// Prints flat on Z=0, zero supports!
// =============================================================================
include <../params.scad>;

PART_MODE = "dock"; // "dock" or "puck"
RENDER_STANDALONE = true;

// Bolts to the inside face of the front 2020 tie-bar using 1x M5 T-nut screw
module v2_pen_dock_slot() {
    difference() {
        union() {
            // Back rail mount flange (38 x 8 x 22 mm)
            translate([-19, 0, 0])
                cube([38.0, 9.0, 22.0]);

            // U-shaped cantilevered park fork projecting +Y into front 23mm dock strip
            translate([0, 20.0, 7.0])
            linear_extrude(height = 14.0, center = true)
            hull() {
                translate([-19, -12]) circle(r = 2.0, $fn = 16);
                translate([ 19, -12]) circle(r = 2.0, $fn = 16);
                translate([ 17,  14]) circle(r = 3.0, $fn = 20);
                translate([-17,  14]) circle(r = 3.0, $fn = 20);
            }
        }

        // Front U-slot accepting 21mm waist of v2_pen_collar_puck
        translate([0, 24.5, 7.0])
            cube([21.6, 22.0, 16.0 + eps], center = true);
        // Wide flared lead-in funnel so kinematic pick aligns passively
        translate([0, 34.0, 7.0])
            rotate([0, 0, 45])
                cube([22.0, 22.0, 16.0 + eps], center = true);

        // Dual 6x3 mm holding magnet pockets inside fork arms
        for (sx = [-13.5, 13.5]) {
            translate([sx, 22.0, 14.0 - mag_h/2 + eps])
                cylinder(d = mag_d, h = mag_h + eps, center = true, $fn = 24);
        }

        // M5 T-nut bolt hole clamping straight into front 2020 V-Slot extrusion
        translate([0, 4.5, 13.0])
            rotate([90, 0, 0])
                cylinder(d = m5_clear, h = 14.0 + eps, center = true);
        translate([0, 9.0, 13.0])
            rotate([90, 0, 0])
                cylinder(d = m5_cbore_d, h = 4.0 + eps, center = true);
    }
}

// Standardized collar puck slides onto any 6-14 mm pen barrel so all docked pens
// share identical pickup geometry and 14.0 mm tip datum via pen_height_jig.stl!
module v2_pen_collar_puck() {
    difference() {
        union() {
            // Lower flange resting on top of dock fork arms
            cylinder(d = 30.0, h = 6.0, $fn = 40);
            // Narrowed waist sliding cleanly into 21.6 mm dock U-slot
            translate([0, 0, 6.0 - eps])
                cylinder(d = 21.0, h = 6.0 + 2*eps, $fn = 40);
            // 45-degree support-free flare cone up to upper kinematic shoulder flange
            translate([0, 0, 12.0 - eps])
                cylinder(d1 = 21.0, d2 = 30.0, h = 4.5 + 2*eps, $fn = 40);
            // Upper kinematic shoulder flange
            translate([0, 0, 16.5 - eps])
                cylinder(d = 30.0, h = 3.5, $fn = 40);
        }

        // Center bore accepting up to 14 mm pen barrel
        translate([0, 0, -eps])
            cylinder(d = 14.4, h = 22.0 + eps, $fn = 36);

        // M3 set-screw clamping pen inside collar + captive M3 hex nut pocket
        translate([11.0, 0, 3.0])
            rotate([0, 90, 0])
                cylinder(d = m3_clear, h = 16.0, center = true);
        translate([10.5, 0, 3.0])
            rotate([0, 90, 0])
                cylinder(d = m3_nut_af / cos(30), h = m3_nut_h + 0.8, center = true, $fn = 6);

        // Dual 6x3 mm magnet pockets aligning with dock slot magnets
        for (sx = [-11.5, 11.5]) {
            translate([sx, 0, mag_h/2 - eps])
                cylinder(d = mag_d, h = mag_h + eps, center = true, $fn = 24);
        }
    }
}

if (RENDER_STANDALONE) {
    if (PART_MODE == "puck") {
        v2_pen_collar_puck();
    } else {
        v2_pen_dock_slot();
    }
}
