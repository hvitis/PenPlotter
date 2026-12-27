// =============================================================================
// pen_height_jig.scad — Benchtop 14.0 mm Pen-Tip Height Registration Datum Stand
// Exports: pen_height_jig.stl
// Sets every pen tip to an exact 14.0 mm stick-out below the kinematic collar
// datum in 5 seconds — essential for repeatable v2 multi-pen M6 swapping!
// Prints flat on Z=0, zero supports!
// =============================================================================
include <../params.scad>;

RENDER_STANDALONE = true;

module pen_height_jig() {
    difference() {
        union() {
            // Stable benchtop base plate (64 x 54 x 6 mm)
            linear_extrude(height = 6.0)
            hull() {
                translate([-26, -21]) circle(r = 6, $fn = 24);
                translate([ 26, -21]) circle(r = 6, $fn = 24);
                translate([ 26,  21]) circle(r = 6, $fn = 24);
                translate([-26,  21]) circle(r = 6, $fn = 24);
            }

            // Twin datum pillars rising to Z = pen_tip_drop (14.0 mm) above tip target at Z=0!
            // Actually tip rests in a 2.0 mm dimple at Z=2.0 -> datum ledge sits at Z = 2.0 + 14.0 = 16.0 mm
            translate([-22, -16, 5.9]) cube([14, 32, 10.1]);
            translate([  8, -16, 5.9]) cube([14, 32, 10.1]);
            // Rear cross-brace reinforcing both pillars
            translate([-22,  10, 5.9]) cube([44, 12, 10.1]);
        }

        // Centered pen-tip target dimple at Z = 2.0 mm (flat datum pad inside 2mm recess)
        translate([0, -2, 2.0])
            cylinder(d1 = 3.0, d2 = 12.0, h = 4.2 + eps, $fn = 32);

        // Centered U-cradle gap for pen barrel clearance (width = 22.0 mm)
        translate([-11, -18, 5.0])
            cube([22.0, 30.0, 14.0 + eps]);

        // Engraved calibration crosshairs on base around tip pad
        for (a = [0, 90]) {
            translate([0, -2, 5.6])
                rotate([0, 0, a])
                    cube([24.0, 0.9, 1.2 + eps], center = true);
        }

        // Side V-puck centering pocket notch at Z=14.0..16.0
        translate([0, -2, 14.0])
            cylinder(d = 26.0, h = 2.2 + eps, $fn = 32);
    }
}

if (RENDER_STANDALONE) {
    pen_height_jig();
}
