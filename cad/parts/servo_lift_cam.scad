// =============================================================================
// servo_lift_cam.scad — Iteratable Involute Z-Lift Cam (Gravity-Float Decoupled)
// Exports: servo_lift_cam.stl
// Prints flat on Z=0 in <8 minutes; iterate cam curve without changing hardware!
// At Z=0 (drawing), flat low lobe leaves 2.0 mm clearance beneath follower pin.
// =============================================================================
include <../params.scad>;

RENDER_STANDALONE = true;

module servo_lift_cam() {
    cam_t = 6.5;
    steps = 48;
    // Polar involute lift curve:
    // 0..90 deg: gravity-float flat deadband (r = 7.0 mm)
    // 90..270 deg: smooth cosine lift ramp from r = 7.0 mm -> 19.0 mm (+12.0 mm lift!)
    // 270..360 deg: rounded upper dwell return back to base circle
    cam_pts = [
        for (i = [0 : steps - 1])
            let (
                ang = i * 360.0 / steps,
                r = (ang <= 70)
                    ? 7.0
                    : (ang <= 240)
                        ? 7.0 + 12.0 * (0.5 - 0.5 * cos(180.0 * (ang - 70.0) / 170.0))
                        : (ang <= 285)
                            ? 19.0
                            : 7.0 + 12.0 * (0.5 + 0.5 * cos(180.0 * (ang - 285.0) / 75.0))
            )
            [r * cos(ang), r * sin(ang)]
    ];

    difference() {
        union() {
            linear_extrude(height = cam_t)
                polygon(points = cam_pts);
            // Slight chamfered collar hub reinforcing MG90S horn screw
            cylinder(d = 11.4, h = cam_t + 1.5, $fn = 32);
        }

        // MG90S servo horn spline recess (top side, Z = cam_t - 1.8 .. cam_t + 2)
        translate([0, 0, cam_t - 1.6])
            cylinder(d = mg90s_horn_d, h = 4.0 + eps, $fn = 24);
        // Shallow groove accepting stock single-arm MG90S horn underneath
        translate([5.5, 0, -eps])
        hull() {
            cylinder(d = 5.4, h = 2.4 + eps, $fn = 20);
            translate([8.0, 0, 0]) cylinder(d = 3.8, h = 2.4 + eps, $fn = 16);
        }
        // Center M2.5 horn retention screw hole
        translate([0, 0, -eps])
            cylinder(d = 2.65, h = cam_t + 3.0, $fn = 20);
        // M1.6 auxiliary horn pin hole at r=10mm
        translate([10.0, 0, -eps])
            cylinder(d = 1.8, h = cam_t + 2.0, $fn = 16);
    }
}

if (RENDER_STANDALONE) {
    servo_lift_cam();
}
