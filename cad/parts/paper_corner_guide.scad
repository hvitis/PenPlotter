// =============================================================================
// paper_corner_guide.scad — Low-Profile Surface Paper Registration L-Guide
// Exports: paper_corner_guide.stl (print 4x for A3/A2 paper corner alignment!)
// Total height 3.5 mm clears moving X-bridge & front pass-through slot easily.
// =============================================================================
include <../params.scad>;

RENDER_STANDALONE = true;

module paper_corner_guide() {
    difference() {
        union() {
            // Outer L-shape border resting flat on surface (Z = 0..3.5 mm)
            linear_extrude(height = 3.5)
            hull() {
                translate([-6, -6]) circle(r = 3.5, $fn = 20);
                translate([34, -6]) circle(r = 3.5, $fn = 20);
                translate([34,  4]) circle(r = 2.5, $fn = 16);
                translate([ 4,  4]) circle(r = 2.5, $fn = 16);
                translate([-6,  4]) circle(r = 2.5, $fn = 16);
            }
            linear_extrude(height = 3.5)
            hull() {
                translate([-6, -6]) circle(r = 3.5, $fn = 20);
                translate([ 4, -6]) circle(r = 2.5, $fn = 16);
                translate([ 4, 34]) circle(r = 2.5, $fn = 16);
                translate([-6, 34]) circle(r = 3.5, $fn = 20);
            }
        }

        // Paper registration corner pocket (sheet corner seats cleanly at X=0, Y=0)
        translate([0, 0, 1.2])
            cube([42.0, 42.0, 3.0 + eps]);

        // Dual 6x3 mm magnet / double-sided tape pockets underneath on Z=0
        for (p = [[24, -4], [-4, 24]]) {
            translate([p[0], p[1], -eps])
                cylinder(d = mag_d, h = 2.2 + eps, $fn = 20);
        }

        // Slight lead-in chamfer around inner corner so paper edge slides flat without curling
        translate([0, 0, -eps])
            cylinder(d = 3.2, h = 4.0 + eps, $fn = 16);
    }
}

if (RENDER_STANDALONE) {
    paper_corner_guide();
}
