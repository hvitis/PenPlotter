// =============================================================================
// pedestal_motor_mount.scad — Heavy Anti-Tip Pedestal + Stationary NEMA 17 Bay
// Exports: axidraw_pedestal_left.stl  (SIDE=-1, Motor A + X-Min switch ear)
//          axidraw_pedestal_right.stl (SIDE=+1, Motor B)
// Clamps onto ends of 900 mm 4040 V-Slot X-beam (X = +/-450, Y = 290, Z = 6..46).
// Forward stabilizer toe (70 mm ahead of beam) prevents A2 cantilever tipping!
// Prints upright flat on desk base Z=0, zero supports!
// =============================================================================
include <../params.scad>;

SIDE = -1; // -1 = Left (Motor A @ X=-432), +1 = Right (Motor B @ X=+432)
RENDER_STANDALONE = true;

// Local coordinate frame in assembly (for SIDE=-1, placed at X=-450, Y=beam_y, Z=0):
// X = 0 is outer end of 4040 beam; +X goes INBOARD toward center of plotter!
// Y = 0 is 4040 centerline (290); -Y goes FORWARD toward paper; +Y goes REARWARD to motor!
// Motor shaft center is at local X = +18.0 (world -432), local Y = +43.0 (world 333)!
module axidraw_pedestal(side = -1) {
    mirror([side == 1 ? 1 : 0, 0, 0])
    difference() {
        union() {
            // 1. Wide low-profile anti-tip desk foot slab (Z = 0..12.0)
            // Forward toe to Y=-70 (world Y=220, 48mm clear of A2 paper!), rear heel to Y=+80
            linear_extrude(height = 12.0)
            hull() {
                translate([-6, -64]) circle(r = 6, $fn = 24);
                translate([44, -64]) circle(r = 6, $fn = 24);
                translate([48,  74]) circle(r = 6, $fn = 24);
                translate([-6,  74]) circle(r = 6, $fn = 24);
            }

            // 2. Main structural 4040 socket & rear NEMA 17 housing block (Z = 11.9..52.0)
            // Top of motor flange deck sits at Z = 52.0 (flange under-face Z = 46.0 -> 6mm solid roof!)
            translate([0, 0, 11.9])
            linear_extrude(height = 40.1)
            hull() {
                translate([-6, -24]) circle(r = 5, $fn = 20);
                translate([44, -24]) circle(r = 5, $fn = 20);
                translate([46,  66]) circle(r = 5, $fn = 20);
                translate([-6,  66]) circle(r = 5, $fn = 20);
            }

            // 3. Stiffening triangular gusset web running from front toe up to 4040 saddle
            translate([19, -42, 11.9])
            rotate([0, 90, 0])
            linear_extrude(height = 38.0, center = true)
                polygon(points = [[-36, 0], [0, 0], [0, -28]]);

            // 4. Inboard KW11 X-Min homing switch ear (only active on Left, symmetric reinforcement)
            translate([44, -28, 34.0])
                cube([16.0, 10.0, 18.0], center = true);
        }

        // --- 1. Anti-slip rubber foot pad recesses on underside (Z = 0..2.0) ---
        translate([19, -46, -eps])
            cube([38, 28, 2.0 + eps], center = true);
        translate([19,  56, -eps])
            cube([38, 28, 2.0 + eps], center = true);

        // --- 2. 4040 V-Slot end-socket pocket (X = 0..56, Y = -20.16..+20.16, Z = 6..46.32) ---
        // Leaves 6mm closed outer end-cap wall at X = -11..-0.01 (stops beam cleanly!)
        // Open on +X inboard side & top open above Z=46 for MGN12 rail clearance!
        translate([28, 0, beam_z_center])
            cube([56 + eps, v40_clear, v40_clear], center = true);
        // Open top clearance above 4040 so MGN12 X-rail slides cleanly onto Top-Front V-slot
        translate([34, -10, 48.0])
            cube([44 + eps, 22.0, 12.0], center = true);

        // 4x M5 clamping bolt holes (2 front horizontal + 2 bottom/top) into 4040 T-slots
        for (xx = [14, 34]) {
            for (zz = [16, 36]) {
                translate([xx, -28, zz])
                    rotate([90, 0, 0])
                        cylinder(d = m5_clear, h = 24.0 + eps, center = true);
            }
            // Top-Rear V-slot M5 bolts (Y = +10)
            translate([xx, 10, 44.0])
                cylinder(d = m5_clear, h = 20.0 + eps, center = true);
            translate([xx, 10, 48.0])
                cylinder(d = m5_cbore_d, h = 5.0 + eps);
        }

        // --- 3. NEMA 17 Motor Cavity (center local X=+18, Y=+43, flange under-face Z=46.0!) ---
        // Motor body (42.3 x 42.3 x 40mm) drops in cleanly from Z=0..46.0 (2mm clear of 4040 at Y=+20!)
        translate([18.0, 43.0, -eps])
        hull() {
            for (dx = [-21.5, 21.5], dy = [-21.5, 21.5])
                translate([dx, dy]) cylinder(r = 1.6, h = 46.0 + eps, $fn = 16);
        }
        // Inboard motor wire exit channel leading into rear 4040 cable trough
        translate([42.0, 43.0, 18.0])
            cube([18.0, 16.0, 16.0], center = true);

        // NEMA 17 22mm pilot boss hole through top roof (Z = 45..53)
        translate([18.0, 43.0, 44.0])
            cylinder(d = nema_boss_d, h = 12.0 + eps);

        // 4x NEMA 17 M3 mounting slots (31 x 31 mm, +/-2.5mm X-tensioning slots!)
        for (dx = [-nema_bolt_span/2, nema_bolt_span/2],
             dy = [-nema_bolt_span/2, nema_bolt_span/2]) {
            translate([18.0 + dx, 43.0 + dy, 45.0])
            hull() {
                translate([-2.5, 0]) cylinder(d = m3_clear, h = 10.0 + eps);
                translate([ 2.5, 0]) cylinder(d = m3_clear, h = 10.0 + eps);
            }
        }

        // --- 4. Rear Desk C-Clamp / Ballast Mounting Slots (rear heel Y = +73) ---
        for (xx = [6, 34]) {
            translate([xx, 73.0, -eps])
                cylinder(d = m5_clear, h = 14.0 + eps);
        }

        // --- 5. KW11 X-Min Endstop Mounting Holes (9.5mm span) ---
        for (dz = [-sw_hole_span/2, sw_hole_span/2]) {
            translate([44, -28, 34.0 + dz])
                rotate([90, 0, 0])
                    cylinder(d = sw_hole_d, h = 16.0 + eps, center = true);
        }
    }
}

if (RENDER_STANDALONE) {
    axidraw_pedestal(SIDE);
}
