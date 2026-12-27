// =============================================================================
// y_carriage.scad — Left / Right 3-Wheel V-Slot Y-Carriage + X-Bridge Clamp
// Exports: y_carriage_left.stl (SIDE=-1), y_carriage_right.stl (SIDE=1)
// Prints flat on Z=0 with zero supports!
// =============================================================================
include <../params.scad>;

SIDE = -1; // -1 = Left Y-Carriage, +1 = Right Y-Carriage
RENDER_STANDALONE = true;

// Built in PRINT orientation (plate bottom flat at Z=0, wheel bores along Z,
// X-bridge saddle walls rising up from Z=10). Assembly maps plate Z=30..40!
module y_carriage(side = -1) {
    mirror([side == 1 ? 1 : 0, 0, 0])
    difference() {
        union() {
            // Main structural carriage plate (Z = 0..10.0)
            // X=0 corresponds to Y-rail centerline (+/-280)
            // Outer wheels at X=-vwheel_offset (-19.95), Y=+/-27
            // Inner eccentric wheel at X=+vwheel_offset (+19.95), Y=0
            // Turning CoreXY idlers at X=+28.4 (world +/-251.6), Y=+/-19
            linear_extrude(height = 10.0)
            hull() {
                translate([-22, -32]) circle(r = 8, $fn = 24);
                translate([-22,  32]) circle(r = 8, $fn = 24);
                translate([ 30,  27]) circle(r = 9, $fn = 24);
                translate([ 30, -27]) circle(r = 9, $fn = 24);
            }

            // Rigid 2020 X-bridge clamp saddle (X = -10..+32, Y = -16..+16, Z = 9.9..28.0)
            translate([11, 0, 19.0 - eps])
                cube([42, 32, 18.2], center = true);

            // Stacked turning-idler mounting boss (X=+28.4, Y=-19 and Y=+19)
            // Rises to Z=38.0 -> carries Belt A (Z=62 world -> Z=32 local) & Belt B (Z=70 world -> Z=40 local)
            for (yy = [-belt_front_dy, belt_front_dy]) {
                translate([28.4, yy, 9.9])
                    cylinder(d = 16.0, h = 16.0, $fn = 28);
            }

            // Small bottom V-Slot alignment skirt ridge on inner edge
            translate([12, 0, 4.0])
                cube([10, 48, 8.0], center = true);
        }

        // --- 1. 3x POM V-Wheel Bores (2 outer fixed M5 + 1 inner eccentric spacer) ---
        for (yy = [-y_wheel_span_y/2, y_wheel_span_y/2]) {
            translate([-vwheel_offset, yy, -eps])
                cylinder(d = fixed_wheel_d, h = 12.0 + eps);
            translate([-vwheel_offset, yy, 6.0])
                cylinder(d = m5_cbore_d, h = 4.5 + eps);
        }
        // Inner eccentric wheel bore (7.2mm OD eccentric spacer)
        translate([vwheel_offset, 0, -eps])
            cylinder(d = eccentric_od_d, h = 30.0 + eps);

        // --- 2. 2020 X-Bridge Clamp Slot (open toward +X inboard & outer end -X) ---
        // In assembly, X-bridge runs along X centered at Z_world=46 -> Z_local=16 (bottom 6, top 26)
        translate([11, 0, 16.0 + 10.0])
            cube([44 + eps, v20_clear, v20_clear], center = true);

        // 2x M5 vertical clamp holes through bridge saddle + underside clearance
        for (xx = [2, 20]) {
            translate([xx, 0, -eps])
                cylinder(d = m5_clear, h = 32.0 + eps);
            translate([xx, 0, -eps])
                cylinder(d = m5_cbore_d, h = 5.0 + eps);
        }
        // 2x M5 horizontal side clamp holes into X-bridge front/rear T-slots
        for (xx = [2, 20]) {
            translate([xx, 0, 20.0])
                rotate([90, 0, 0])
                    cylinder(d = m5_clear, h = 38.0 + eps, center = true);
        }

        // --- 3. Turning CoreXY GT2 Idler M5 Bore & Nut Trap (at X=+28.4, Y=+/-19) ---
        for (yy = [-belt_front_dy, belt_front_dy]) {
            translate([28.4, yy, -eps])
                cylinder(d = m5_clear, h = 28.0 + eps);
            translate([28.4, yy, -eps])
                cylinder(d = m5_nut_af / cos(30), h = m5_nut_h + 0.6, $fn = 6);
        }
    }
}

if (RENDER_STANDALONE) {
    y_carriage(SIDE);
}
