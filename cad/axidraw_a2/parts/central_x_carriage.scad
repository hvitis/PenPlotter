// =============================================================================
// central_x_carriage.scad — Twin-MGN12H Central CoreXY Cantilever Saddle
// Exports: axidraw_x_carriage.stl
// Connects 2x MGN12H X-blocks (X=+/-52, Y=280, Z=59) to 2x MGN12H Y-blocks
// (X=0, Y=260 & Y=340, Z=75), bridging 4.0mm clear OVER the single-plane
// CoreXY belt corridor (Z=57..63) and carrying 4x GT2 smooth turning idlers!
// PRINT ORIENTATION: Top flat deck rests on Z=0 -> ZERO SUPPORTS on Bambu A1!
// =============================================================================
include <../params.scad>;

RENDER_STANDALONE = true;

// Local PRINT frame:
//   Z_print = 0 is the TOP deck surface (world Z = x_car_deck_top_z = 75.0)!
//   +Z_print grows DOWNWARD in world coordinates (world_z = 75.0 - z_print)!
//   X_print = X_local (0 at Y-arm centerline).
//   Y_print = Y_world - 300.0 (centered: Y_world = 300.0 -> Y_print = 0).
//     -> X-rail blocks @ Y_world = 280.0 => Y_print = -20.0, X_print = +/-52.0
//     -> Y-blocks      @ Y_world = 260, 340 => Y_print = -40.0, +40.0, X_print = 0
//     -> Front idlers  @ Y_world = 320.27 => Y_print = +20.27, X_print = +/-24.365
//     -> Rear idlers   @ Y_world = 345.73 => Y_print = +45.73, X_print = +/-24.365
// In assembly: translate([HEAD_X, 300.0, x_car_deck_top_z]) rotate([180, 0, 0]) -> wait:
// rotating 180 around X flips Y! So mirror Y or assemble with:
//   translate([HEAD_X, 300.0, x_car_deck_top_z]) scale([1, 1, -1]) — NO, keep clean rotation!
// Instead, define Y_print = -(Y_world - 300.0) so rotate([180, 0, 0]) maps:
//   (x, y_print, z_print) -> (x, -y_print, -z_print) -> world (HEAD_X + x, 300 - y_print, 75 - z_print)!
// Check! If y_print = 300 - Y_world:
//   Y_world = 280 -> y_print = +20.0
//   Y_world = 260 -> y_print = +40.0
//   Y_world = 340 -> y_print = -40.0
//   Y_world = 320.27 -> y_print = -20.27
//   Y_world = 345.73 -> y_print = -45.73
// Clean 180-deg X rotation in assembly, zero mirroring!
module axidraw_x_carriage() {
    y_xblock   = 300.0 - x_rail_y;          // +20.0
    y_yblk_f   = 300.0 - y_block_front_y;   // +40.0
    y_yblk_r   = 300.0 - y_block_rear_y;    // -40.0
    y_idl_f    = 300.0 - car_idler_front_y; // -20.27
    y_idl_r    = 300.0 - car_idler_rear_y;  // -45.73

    deck_t     = x_car_deck_t;              // 8.0 mm (Z_print = 0..8 -> world Z = 75..67)
    leg_h      = x_car_deck_top_z - x_block_top_z; // 16.0 mm (Z_print = 0..16 -> world Z = 75..59)
    // Idler top face touches boss at world Z = belt_z + 4.0 = 64.0 -> Z_print = 75 - 64 = 11.0 mm!
    idler_boss_h = x_car_deck_top_z - (belt_z + 4.0); // 11.0 mm

    difference() {
        union() {
            // 1. Main flat upper bridge deck (Z_print = 0..8.0, zero overhang!)
            // Wide 148 mm X span over X-blocks, 118 mm Y depth covering both Y-blocks & all 4 idlers
            linear_extrude(height = deck_t)
            hull() {
                translate([-68,  34]) circle(r = 6, $fn = 24);
                translate([ 68,  34]) circle(r = 6, $fn = 24);
                translate([ 68,   6]) circle(r = 6, $fn = 24);
                translate([ 34, -56]) circle(r = 6, $fn = 24);
                translate([-34, -56]) circle(r = 6, $fn = 24);
                translate([-68,   6]) circle(r = 6, $fn = 24);
            }
            // Forward Y-block nose tongue (extends cleanly to y_print = +64 -> world Y = 236)
            linear_extrude(height = deck_t)
            hull() {
                translate([-24,  58]) circle(r = 6, $fn = 24);
                translate([ 24,  58]) circle(r = 6, $fn = 24);
                translate([ 34,  22]) circle(r = 6, $fn = 24);
                translate([-34,  22]) circle(r = 6, $fn = 24);
            }

            // 2. Twin outboard X-block mounting feet (X = +/-52, Y_print = +20, Z_print = 0..16.0)
            // Leaves a wide 56 mm clear corridor in center (X = -28..+28) for Belt L1 & L8!
            for (sx = [-x_block_span/2, x_block_span/2]) {
                translate([sx, y_xblock, leg_h/2])
                    cube([44.0, 32.0, leg_h], center = true);
            }

            // 3. 4x GT2 smooth turning idler standoff bosses (Z_print = 0..11.0 -> world Z = 75..64)
            for (sx = [-car_idler_x, car_idler_x], yy = [y_idl_f, y_idl_r]) {
                translate([sx, yy, 0])
                    cylinder(d = 12.5, h = idler_boss_h, $fn = 24);
            }

            // 4. Longitudinal stiffness spine ribs along outside of belt corridor (X = +/-34)
            for (sx = [-34, 34]) {
                translate([sx, -16, 6.0])
                    cube([6.0, 62.0, 12.0], center = true);
            }

            // 5. KW11 Y-Min homing switch ear (X = -26, Y_print = +52)
            translate([-28, 52, 6.0])
                cube([14.0, 12.0, 12.0], center = true);
        }

        // --- 1. 8x M3 mounting holes for 2x MGN12H X-blocks (20x20 mm pattern at X=+/-52, Y=+20) ---
        for (sx = [-x_block_span/2, x_block_span/2]) {
            for (dx = [-mgn12h_hole/2, mgn12h_hole/2], dy = [-mgn12h_hole/2, mgn12h_hole/2]) {
                translate([sx + dx, y_xblock + dy, -eps])
                    cylinder(d = m3_clear, h = leg_h + 2*eps);
                // Counterbore on deck top (Z_print = 0..4) so screw heads stay flush under Y-arm!
                translate([sx + dx, y_xblock + dy, -eps])
                    cylinder(d = m3_cbore_d, h = 4.2 + eps);
            }
        }

        // --- 2. 8x M3 mounting holes for 2x MGN12H Y-blocks (20x20 mm pattern at X=0, Y=+40 & -40) ---
        for (yy = [y_yblk_f, y_yblk_r]) {
            for (dx = [-mgn12h_hole/2, mgn12h_hole/2], dy = [-mgn12h_hole/2, mgn12h_hole/2]) {
                translate([dx, yy + dy, -eps])
                    cylinder(d = m3_clear, h = deck_t + 2*eps);
                // Counterbore from underside (Z_print = 4.5..8.5)
                translate([dx, yy + dy, deck_t - 3.6])
                    cylinder(d = m3_cbore_d, h = 4.2 + eps);
            }
        }

        // --- 3. 4x M5 Turning Idler Bores + Flush Hex Nut Traps on top face (Z_print = 0..4.2) ---
        for (sx = [-car_idler_x, car_idler_x], yy = [y_idl_f, y_idl_r]) {
            translate([sx, yy, -eps])
                cylinder(d = m5_clear, h = idler_boss_h + 2*eps);
            translate([sx, yy, -eps])
                cylinder(d = m5_nut_af / cos(30), h = m5_nut_h + 0.3, $fn = 6);
        }

        // --- 4. KW11 Y-Min microswitch holes (9.5 mm span) ---
        for (dy = [-sw_hole_span/2, sw_hole_span/2]) {
            translate([-28, 52 + dy, -eps])
                cylinder(d = sw_hole_d, h = 14.0 + eps);
        }

        // --- 5. Overhead servo umbilical zip-tie pass-through slots on left flank ---
        for (yy = [-4, 10]) {
            translate([-46, yy, -eps])
                cube([4.0, 6.0, deck_t + 2*eps], center = true);
        }
    }
}

if (RENDER_STANDALONE) {
    axidraw_x_carriage();
}
