// =============================================================================
// center_support_foot.scad — Mid-Span Anti-Sag & Anti-Tip Support Foot
// Exports: axidraw_center_foot.stl
// Bolts underneath the middle (X=0) of the 900 mm 4040 V-Slot rear X-beam:
//  - Cuts unsupported rear-beam span in half (900mm -> 450mm -> 8x stiffer!)
//  - Adds a 3rd forward anti-tip stabilizer toe & rear wire-guide trough.
// Prints flat on Z=0, zero supports!
// =============================================================================
include <../params.scad>;

RENDER_STANDALONE = true;

// Local origin in assembly: X = 0, Y = beam_y (290), Z = 0 (desk).
module axidraw_center_foot() {
    difference() {
        union() {
            // Wide anti-tip stabilizer foot pad (44 x 138 x 10 mm, forward toe Y=-67, rear heel Y=+71)
            linear_extrude(height = 10.0)
            hull() {
                translate([-16, -61]) circle(r = 6, $fn = 24);
                translate([ 16, -61]) circle(r = 6, $fn = 24);
                translate([ 16,  65]) circle(r = 6, $fn = 24);
                translate([-16,  65]) circle(r = 6, $fn = 24);
            }

            // Saddle cradle hugging front & rear faces of 4040 beam (Z = 6..38)
            translate([0, 0, 19.0])
                cube([40.0, 56.0, 38.0], center = true);

            // Front gusset rib stiffening toe against forward cantilever pitch
            translate([0, -40, 10.0 - eps])
            rotate([0, 90, 0])
            linear_extrude(height = 20.0, center = true)
                polygon(points = [[-22, 0], [0, 0], [0, -24]]);

            // Rear wire-channel retaining saddle behind 4040 (Y = +30..+52)
            translate([0, 44.0, 16.0])
                cube([32.0, 14.0, 16.0], center = true);
        }

        // 1. 4040 V-Slot through channel (bottom at Z = 6.0, open top so rail sits clean!)
        translate([0, 0, beam_z_center])
            cube([50.0 + eps, v40_clear, v40_clear], center = true);

        // 2. Anti-slip rubber foot recesses underneath (Z = 0..2.0)
        for (yy = [-42, 46]) {
            translate([0, yy, -eps])
                cube([28.0, 24.0, 2.0 + eps], center = true);
        }

        // 3. M5 T-nut mounting bores (2 bottom vertical into 4040 bottom slots + 2 front horizontal)
        for (sy = [-10, 10]) {
            translate([0, sy, -eps])
                cylinder(d = m5_clear, h = 14.0 + eps);
            translate([0, sy, -eps])
                cylinder(d = m5_cbore_d, h = 3.5 + eps);
        }
        for (sx = [-14, 14]) {
            translate([sx, -24, 18.0])
                rotate([90, 0, 0])
                    cylinder(d = m5_clear, h = 22.0 + eps, center = true);
        }

        // 4. Open top wire trough behind 4040 (Y = +44, Z = 14..30) for Motor A/B & X-Min leads
        translate([0, 44.0, 22.0])
            cube([44.0, 8.0, 16.0], center = true);

        // 5. Rear ballast / desk-clamp hole
        translate([0, 66.0, -eps])
            cylinder(d = m5_clear, h = 14.0 + eps);
    }
}

if (RENDER_STANDALONE) {
    axidraw_center_foot();
}
