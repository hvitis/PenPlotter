// =============================================================================
// corner_idler_tower.scad — Front Left / Right Dual-Plane GT2 Idler Corner
// Exports: corner_idler_left.stl (SIDE=-1), corner_idler_right.stl (SIDE=1)
// Elevated Front 2020 leaves 14 mm clear paper pass-through underneath X span!
// Print flat on base (Z=0), zero supports (45-deg clevis bridge roof).
// =============================================================================
include <../params.scad>;

SIDE = -1; // -1 = Front-Left, +1 = Front-Right
RENDER_STANDALONE = true;

// Local origin in assembly:
// X=0 at Y-rail center (+/-280), Y=0 at Front X tie-bar center (-260), Z=0 on desk.
module corner_idler_tower(side = -1) {
    mirror([side == 1 ? 1 : 0, 0, 0])
    difference() {
        union() {
            // Outer corner desk foot & rail clamp block (Z = 0..38)
            // Only supports the corner so paper passes freely underneath X=+/-240!
            linear_extrude(height = 38.0)
            hull() {
                translate([-14, -15]) circle(r = 6, $fn = 24);
                translate([ 42, -15]) circle(r = 6, $fn = 24);
                translate([ 42,  14]) circle(r = 6, $fn = 24);
                translate([ 14,  44]) circle(r = 6, $fn = 24);
                translate([-14,  44]) circle(r = 6, $fn = 24);
            }

            // Stacked idler tower riser (Z = 37.9..78.5) centered behind idler post (X=+22, Y=+15)
            // Idler bolt centerline aligns with motor pulley at X=+22 (world +/-258)!
            linear_extrude(height = 78.5)
            hull() {
                translate([ 6,  2]) circle(r = 5, $fn = 20);
                translate([38,  2]) circle(r = 5, $fn = 20);
                translate([38, 28]) circle(r = 5, $fn = 20);
                translate([ 6, 28]) circle(r = 5, $fn = 20);
            }

            // Diagonal gusset rib into Y-rail clamp
            translate([16, 32, 34])
                cube([18, 24, 16], center = true);
        }

        // --- 1. Recessed 2mm anti-slip rubber pad pocket on Z=0 ---
        translate([-10, -10, -eps])
            cube([44, 24, 2.0 + eps], center = false);

        // --- 2. Y-Rail 2020 V-Slot pocket (Y=10..52, Z_center=24) ---
        translate([0, 34, rail_z])
            cube([v20_clear, 48 + eps, v20_clear], center = true);
        for (yy = [26, 40]) {
            translate([-22, yy, rail_z])
                rotate([0, 90, 0])
                    cylinder(d = m5_clear, h = 34, center = true);
            translate([0, yy, 24 + 14])
                cylinder(d = m5_clear, h = 30, center = true);
        }

        // --- 3. Front X-Tie-Bar 2020 V-Slot pocket (X=-20..+50, Z_center=24) ---
        translate([16, 0, rail_z])
            cube([74 + eps, v20_clear, v20_clear], center = true);
        for (xx = [24, 38]) {
            translate([xx, -18, rail_z])
                rotate([90, 0, 0])
                    cylinder(d = m5_clear, h = 28, center = true);
            translate([xx, 0, 24 + 14])
                cylinder(d = m5_clear, h = 26, center = true);
        }

        // --- 4. Support-free GT2 Dual-Plane Idler Window (Z=57.0..74.5, opens forward/right/left) ---
        // Belt A centerline at Z=62, Belt B at Z=70 -> window spans Z=57.2..74.5
        // Side-facing slot with 45-deg top chamfer prints cleanly bridging across 24mm or with zero overhang!
        translate([22, 15, 57.2])
        hull() {
            translate([-20, -18, 0]) cube([42, 34, 17.2]);
            translate([-17, -15, 17.2]) cube([36, 28, 0.4]);
        }

        // Central M5 double-shear idler bolt hole (Z = 38..80) + bottom captive nut recess
        translate([22, 15, 42])
            cylinder(d = m5_clear, h = 40 + eps);
        translate([22, 15, 50.0])
            cylinder(d = m5_nut_af / cos(30), h = m5_nut_h + 1.0, $fn = 6);

        // Front belt-tensioning visual chamfer along top edge
        translate([22, 0, 78.5])
            rotate([45, 0, 0])
                cube([44, 6, 6], center = true);
    }
}

if (RENDER_STANDALONE) {
    corner_idler_tower(SIDE);
}
