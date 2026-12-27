// =============================================================================
// rail_cable_clip.scad — Snap-In 4040 / 2040 V-Slot Cable Retention Clip
// Exports: axidraw_cable_clip.stl (4x packed on Bambu Lab A1 plates)
// Keeps Motor A/B, X-Min, and Y-arm servo leads neatly locked inside V-slots.
// Prints flat on Z=0, zero supports!
// =============================================================================
include <../params.scad>;

RENDER_STANDALONE = true;

module axidraw_cable_clip() {
    difference() {
        union() {
            // Flat face plate (16 x 18 x 3.2 mm)
            linear_extrude(height = 3.2)
            offset(r = 1.5) offset(r = -1.5)
                square([16.0, 18.0], center = true);

            // V-Slot snap-in T-barb (fits 6.1 mm slot mouth cleanly)
            translate([0, 0, 3.1])
                cube([5.6, 12.0, 4.2], center = true);
            translate([0, 0, 5.4])
                cube([7.6, 12.0, 1.8], center = true);

            // Top C-hook saddle holding 3-wire servo / 4-wire stepper lead cleanly
            translate([0, 0, -eps])
            linear_extrude(height = 9.0)
            difference() {
                translate([0, 10.5]) circle(r = 6.2, $fn = 24);
                translate([0, 10.5]) circle(r = 3.8, $fn = 20);
                translate([4.5, 13.5]) square([6.0, 6.0], center = true);
            }
        }
        // Keep Z=0 strictly flat
        translate([0, 0, -5.0])
            cube([40, 40, 10.0], center = true);
    }
}

if (RENDER_STANDALONE) {
    axidraw_cable_clip();
}
