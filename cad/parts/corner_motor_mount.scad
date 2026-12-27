// =============================================================================
// corner_motor_mount.scad — Rear Left (Motor A) / Rear Right (Motor B) Mount
// Exports: corner_motor_left.stl (SIDE=-1), corner_motor_right.stl (SIDE=1)
// Print flat on base (Z=0), zero supports, PETG/PLA+, 4 walls, 25% gyroid.
// =============================================================================
include <../params.scad>;

SIDE = -1; // -1 = Rear-Left (Motor A), +1 = Rear-Right (Motor B)
RENDER_STANDALONE = true;

// Local frame origin when called from assembly:
// X=0 at Y-rail center (+/-280), Y=0 at rear X tie-bar center (+260), Z=0 on desk.
module corner_motor_mount(side = -1) {
    mirror([side == 1 ? 1 : 0, 0, 0])
    difference() {
        union() {
            // Solid outer desk foot + rail support block (Z = 0..38)
            // Covers Y-rail X=[-10..+10], Y=[-48..-10] and Rear X-bar X=[-10..+48], Y=[-10..+10]
            linear_extrude(height = 38.0)
            hull() {
                translate([-14, -44]) circle(r = 6, $fn = 24);
                translate([ 14, -44]) circle(r = 6, $fn = 24);
                translate([ 50, -14]) circle(r = 6, $fn = 24);
                translate([ 50,  16]) circle(r = 6, $fn = 24);
                translate([-14,  16]) circle(r = 6, $fn = 24);
            }

            // Raised NEMA 17 top flange deck (Z = 37.9..54.0, slight overlap)
            // Motor center relative to (rail_x, rear_y) is X=+22, Y=-15 -> X=-258, Y=+245!
            translate([22, -15, 38.0 - eps])
            linear_extrude(height = 16.0 + eps)
            hull() {
                for (dx = [-21, 21], dy = [-21, 21])
                    translate([dx, dy]) circle(r = 4.5, $fn = 20);
            }

            // Gusset ribs stiffening vertical load path from foot to motor deck
            translate([-2, -15, 14.0])
                cube([12, 46, 26], center = true);

            // Endstop microswitch mounting ear on inboard face (Y = -36, X = +4)
            translate([4, -46, 30])
                cube([24, 10, 16], center = true);
        }

        // --- 1. Recessed 2mm anti-slip rubber foot pad pocket on Z=0 ---
        translate([16, -12, -eps])
            cube([44, 40, 2.0 + eps], center = false);

        // --- 2. Y-Rail 2020 V-Slot pocket (Z_center = 24 -> Z=13.86..34.14, open at Y=-50) ---
        translate([0, -34, rail_z])
            cube([v20_clear, 48 + eps, v20_clear], center = true);
        // Through access pocket below Y-rail edge kept closed at corners, open slot in front
        // M5 bolt holes on top & outer side for Y-rail T-nuts
        for (yy = [-40, -24]) {
            translate([0, yy, rail_z])
                cylinder(d = m5_clear, h = 42, center = true);
            translate([0, yy, 54.0 - 4.0])
                cylinder(d = m5_cbore_d, h = 4.5 + eps);
            translate([-22, yy, rail_z])
                rotate([0, 90, 0])
                    cylinder(d = m5_clear, h = 30, center = true);
        }

        // --- 3. Rear X-Tie-Bar 2020 V-Slot pocket (X=-20..+60, Z=14..34) ---
        translate([20, 0, rail_z])
            cube([84 + eps, v20_clear, v20_clear], center = true);
        for (xx = [24, 44]) {
            translate([xx, 0, rail_z])
                cylinder(d = m5_clear, h = 66, center = true);
            translate([xx, 0, 54.0 - 4.0])
                cylinder(d = m5_cbore_d, h = 4.5 + eps);
            translate([xx, 16, rail_z])
                rotate([90, 0, 0])
                    cylinder(d = m5_clear, h = 28, center = true);
        }

        // --- 4. NEMA 17 body cavity beneath flange (Z = -eps..47.0 so motor sits inside at Z=14..54!) ---
        // Motor flange mounts on TOP at Z=54 or UNDERNEATH flange at Z=47 -> shaft rises cleanly to Z=71..78!
        // Let's mount motor cleanly against UNDERSIDE of flange Z=48.0 -> shaft tip at Z=72.0 (Wait: belt B at 70!)
        translate([22, -15, -eps])
        hull() {
            for (dx = [-21.6, 21.6], dy = [-21.6, 21.6])
                translate([dx, dy]) cylinder(r = 1.5, h = 47.0 + eps, $fn = 16);
        }

        // NEMA 17 pilot boss clearance hole (23.2 mm) through flange Z=46..54+eps
        translate([22, -15, 45.0])
            cylinder(d = nema_boss_d, h = 12.0 + eps);

        // 4x NEMA 17 M3 mounting slots (31 x 31 mm pattern, +/-2mm adjustment slot along Y for belt tension)
        for (dx = [-nema_bolt_span/2, nema_bolt_span/2],
             dy = [-nema_bolt_span/2, nema_bolt_span/2]) {
            translate([22 + dx, -15 + dy, 46.0])
            hull() {
                translate([0, -2.0]) cylinder(d = m3_clear, h = 10.0 + eps);
                translate([0,  2.0]) cylinder(d = m3_clear, h = 10.0 + eps);
            }
        }

        // --- 5. Microswitch mounting holes (KW11 lever switch, 9.5mm span) ---
        for (dx = [-sw_hole_span/2, sw_hole_span/2]) {
            translate([4 + dx, -46, 30])
                rotate([90, 0, 0])
                    cylinder(d = sw_hole_d, h = 16 + eps, center = true);
        }

        // --- 6. Rear cross-belt clearance channel above Y-rail (for Belt A/B returning across rear) ---
        translate([22, 16, 46.0])
            cube([44, 16, 12], center = true);
    }
}

if (RENDER_STANDALONE) {
    corner_motor_mount(SIDE);
}
