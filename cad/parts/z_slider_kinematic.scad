// =============================================================================
// z_slider_kinematic.scad — Moving LM6UU Z-Slide + Kinematic Magnetic Dovetail
// Exports: z_slider_kinematic.stl
// Houses 2x LM6UU bearings (sliding on fixed 6mm shafts in x_carriage),
// cam-follower pin lug, elastic preload lug, and female 60° kinematic dovetail.
// Print upright on flat bottom face (Z=0), zero supports!
// =============================================================================
include <../params.scad>;

RENDER_STANDALONE = true;

// Local frame: Z = 0..38 (vertical travel height), LM6UU bores vertical along Z at X=+/-11, Y=0.
// Front face (Y=+8..+15) houses female 60-deg dovetail + dual 6x3mm neodymium magnets!
module z_slider_kinematic() {
    difference() {
        union() {
            // Main slider body enclosing twin LM6UU linear bearings (38 x 18 x 34 mm)
            linear_extrude(height = 34.0)
            hull() {
                translate([-14, -3]) circle(r = 6, $fn = 24);
                translate([ 14, -3]) circle(r = 6, $fn = 24);
                translate([ 16,  8]) circle(r = 3, $fn = 20);
                translate([-16,  8]) circle(r = 3, $fn = 20);
            }

            // Front female dovetail flange block (Y = +10.5..+17.5, Z = 0..28)
            translate([0, 14.0, 14.0])
                cube([38.0, 7.2, 28.0], center = true);

            // Cam-follower horizontal lug projecting +X for MG90S involute lift cam
            translate([23.0, 2.0, 12.0])
                cube([14.0, 10.0, 8.0], center = true);
            // Smooth rounded follower nose
            translate([28.0, 2.0, 12.0])
                rotate([90, 0, 0])
                    cylinder(d = 6.0, h = 10.0, center = true, $fn = 24);

            // Small elastic preload band hook on top center (for optional gentle downward assist)
            translate([0, -9.5, 30.0])
                cylinder(d = 6.0, h = 8.0, center = true, $fn = 20);
        }

        // --- 1. Twin LM6UU vertical bores (12.18 mm OD, 22mm spacing) ---
        for (sx = [-z_shaft_span/2, z_shaft_span/2]) {
            translate([sx, 0, -eps])
                cylinder(d = lm6uu_od, h = 34.0 + 2*eps);
            // Slight pinch slit to allow snug clamping without cracking PETG
            translate([sx, -6.5, -eps])
                cube([1.4, 8.0, 34.0 + 2*eps]);
            // Zip-tie groove around bearing center for effortless retention
            translate([sx, 0, 17.0])
            difference() {
                cylinder(d = 15.6, h = 3.2, center = true);
                cylinder(d = 13.8, h = 3.6, center = true);
            }
        }

        // --- 2. Female 60-degree Kinematic V-Dovetail Slot (open at top Z=28 for drop-in!) ---
        translate([0, 17.6 + eps, 1.0])
        linear_extrude(height = 28.0 + eps)
        polygon(points = [
            [-(dt_w_base/2 + dt_tol),  0.0],
            [ (dt_w_base/2 + dt_tol),  0.0],
            [ (dt_w_top/2  + dt_tol), -(dt_depth + dt_tol)],
            [-(dt_w_top/2  + dt_tol), -(dt_depth + dt_tol)]
        ]);

        // --- 3. Dual 6x3 mm Neodymium Magnet Pockets at rear wall of dovetail ---
        for (sx = [-mag_span_x/2, mag_span_x/2]) {
            translate([sx, 17.6 - dt_depth - dt_tol - mag_h/2 + eps, 12.0])
                rotate([90, 0, 0])
                    cylinder(d = mag_d, h = mag_h + eps, center = true, $fn = 24);
        }

        // --- 4. M3 Locking Thumb-Screw Bore & Captive Hex Nut Trap on left flank ---
        translate([-15.0, 14.5, 20.0])
            rotate([0, 90, 0])
                cylinder(d = m3_clear, h = 16.0, center = true);
        translate([-14.0, 14.5, 20.0])
            rotate([0, 90, 0])
                cylinder(d = m3_nut_af / cos(30), h = m3_nut_h + 0.6, center = true, $fn = 6);

        // --- 5. Keep bottom totally flat at Z=0 ---
        translate([0, 0, -5.0])
            cube([100, 100, 10.0], center = true);
    }
}

if (RENDER_STANDALONE) {
    z_slider_kinematic();
}
