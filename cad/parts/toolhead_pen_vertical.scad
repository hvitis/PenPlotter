// =============================================================================
// toolhead_pen_vertical.scad — Universal 90° Self-Centering V-Prism Pen Collet
//                               + Knurled M3 Thumbwheel
// Accepts 6 mm (fineliner) to 20 mm (thick Posca/brush marker) diameters!
// Exports: toolhead_pen_vertical.stl (PART_MODE="collet")
//          pen_clamp_thumbwheel.stl  (PART_MODE="thumbwheel")
// Prints flat on Z=0, zero supports!
// =============================================================================
include <../params.scad>;

PART_MODE = "collet"; // "collet" or "thumbwheel"
RENDER_STANDALONE = true;

// Shared male 60-degree kinematic dovetail tongue module
// Back face at Y=0, dovetail projects toward -Y to depth=dt_depth; Z=0..dt_h-1.5
module male_dovetail_tongue() {
    difference() {
        union() {
            // Dovetail wedge
            translate([0, 0, 0])
            linear_extrude(height = dt_h - 1.5)
            polygon(points = [
                [-dt_w_base/2,  eps],
                [ dt_w_base/2,  eps],
                [ dt_w_top/2,  -dt_depth],
                [-dt_w_top/2,  -dt_depth]
            ]);
        }
        // Dual 6x3 mm magnet pockets mating with z_slider_kinematic
        for (sx = [-mag_span_x/2, mag_span_x/2]) {
            translate([sx, -dt_depth + mag_h/2 - eps, 11.0])
                rotate([90, 0, 0])
                    cylinder(d = mag_d, h = mag_h + eps, center = true, $fn = 24);
        }
    }
}

module toolhead_pen_vertical() {
    difference() {
        union() {
            // Solid U-frame body (X=-17..+17, Y=0..33.5, Z=0..28) enclosing 6-20mm pen cavity
            linear_extrude(height = 28.0)
            hull() {
                translate([-15,  2]) circle(r = 2, $fn = 16);
                translate([ 15,  2]) circle(r = 2, $fn = 16);
                translate([ 14, 31.5]) circle(r = 3, $fn = 20);
                translate([-14, 31.5]) circle(r = 3, $fn = 20);
            }
            // Male kinematic dovetail on rear face (Y=0..-5)
            male_dovetail_tongue();
        }

        // 1. 90-degree V-prism inner bore vertex at Y = 4.5 mm (X=0 always!)
        translate([0, 4.5 + 9.8 * sqrt(2), 14.0])
            rotate([0, 0, 45])
                cube([19.6, 19.6, 30.0 + 2*eps], center = true);

        // 2. Round clearance envelope so 20mm thick Posca markers drop straight down
        //    leaving a solid >= 5.5 mm front M3 clamp bridge (Y = 28.9..34.5)!
        translate([0, 18.2, 14.0])
            cylinder(d = 20.6, h = 30.0 + 2*eps, center = true, $fn = 36);

        // 3. M3 clamp screw bore + inner captive hex nut trap inside solid front wall
        translate([0, 31.5, 14.0])
            rotate([90, 0, 0])
                cylinder(d = m3_clear, h = 14.0 + eps, center = true);
        translate([0, 30.2, 14.0])
            rotate([90, 0, 0])
                cylinder(d = m3_nut_af / cos(30), h = m3_nut_h + 0.6, center = true, $fn = 6);

        // 4. Side weight-reduction chamfers (keeps sturdy side walls around pen!)
        for (sx = [-18.0, 18.0]) {
            translate([sx, 16.0, 14.0])
                rotate([0, 0, 45])
                    cube([4.4, 4.4, 30.0], center = true);
        }

        // 5. Crisp 45-deg edge chamfers along top rim for easy pen insertion
        translate([0, 17.0, 28.0])
            cylinder(d1 = 18.5, d2 = 24.0, h = 2.6 + eps, center = true, $fn = 36);
    }
}

module pen_clamp_thumbwheel() {
    wheel_d = 18.0;
    wheel_h = 8.0;
    difference() {
        union() {
            cylinder(d = wheel_d, h = wheel_h, $fn = 48);
            // Tactile knurl ribs around circumference
            for (i = [0 : 11]) {
                rotate([0, 0, i * 30])
                    translate([wheel_d/2 - 0.3, 0, wheel_h/2])
                        cylinder(d = 2.6, h = wheel_h, center = true, $fn = 12);
            }
            // Small raised boss contacting pen collet wall
            translate([0, 0, wheel_h - eps])
                cylinder(d = 8.5, h = 2.0 + eps, $fn = 24);
        }
        // Through M3 shaft bore
        translate([0, 0, -eps])
            cylinder(d = m3_clear, h = wheel_h + 3.0, $fn = 20);
        // Captive M3 hex bolt head pocket on bottom
        translate([0, 0, -eps])
            cylinder(d = m3_nut_af / cos(30), h = 3.2 + eps, $fn = 6);
    }
}

if (RENDER_STANDALONE) {
    if (PART_MODE == "thumbwheel") {
        pen_clamp_thumbwheel();
    } else {
        toolhead_pen_vertical();
    }
}
