// =============================================================================
// toolhead_pen_angled.scad — Swappable 55° / 45° Calligraphy & Brush Adapter
// Exports: toolhead_pen_angled_45_60.stl
// Features 15°-indexed rotational collar detent marks for chisel/fountain nibs!
// Prints flat on rear dovetail side flange (rotated nicely at Z=0), zero supports!
// =============================================================================
include <../params.scad>;
use <toolhead_pen_vertical.scad>;

RENDER_STANDALONE = true;

// Local assembly frame (same kinematic dovetail origin as vertical collet):
// Back dovetail face at Y=0 (tongue to Y=-5), pen tilts at 55° from horizontal
// (35° off vertical Z) so nib reaches down cleanly toward the nominal XY tip!
module toolhead_pen_angled() {
    difference() {
        union() {
            // Base mounting block mated to male kinematic dovetail
            translate([-15.0, 0, 0])
                cube([30.0, 12.0, 26.0]);
            male_dovetail_tongue();

            // 55-deg angled calligraphy barrel sleeve + secondary 45-deg reference rib
            hull() {
                translate([0, 10.0, 14.0])
                    cube([28.0, 8.0, 24.0], center = true);
                translate([0, 20.0, 18.0])
                    rotate([-35, 0, 0])
                        cylinder(d = 26.0, h = 28.0, center = true, $fn = 36);
            }

            // Secondary flat 45-degree chamfer cheek indicating alternate mounting angle
            translate([0, 14.0, 26.0])
                rotate([-45, 0, 0])
                    cube([18.0, 8.0, 10.0], center = true);
        }

        // --- 1. Main 55°-from-paper (35°-from-Z) universal pen sleeve (accepts up to 17mm pens!) ---
        translate([0, 20.0, 18.0])
            rotate([-35, 0, 0])
                cylinder(d = 17.6, h = 65.0, center = true, $fn = 36);

        // --- 2. M3 pinch clamp screw bore + captive nut on front crest ---
        translate([0, 32.0, 16.0])
            rotate([55, 0, 0])
                cylinder(d = m3_clear, h = 20.0, center = true);
        translate([0, 31.0, 14.8])
            rotate([55, 0, 0])
                cylinder(d = m3_nut_af / cos(30), h = m3_nut_h + 0.8, center = true, $fn = 6);

        // --- 3. 15°-indexed rotational azimuth alignment notches around top collar ---
        for (a = [-60 : 15 : 60]) {
            translate([0, 20.0, 18.0])
                rotate([-35, 0, 0])
                    translate([0, 0, 13.5])
                        rotate([0, 0, a])
                            translate([0, 11.5, 0])
                                cube([1.2, 3.2, 3.0], center = true);
        }

        // --- 4. Keep bottom plane flush at Z = 0 for clean support-free print bed contact ---
        translate([0, 0, -25.0])
            cube([100.0, 100.0, 50.0], center = true);
    }
}

if (RENDER_STANDALONE) {
    toolhead_pen_angled();
}
