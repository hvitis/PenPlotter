// =============================================================================
// arduino_cnc_case.scad — Ventilated 4040-Mounted Enclosure for:
//   Arduino Uno R3 + Moduł Shield CNC V3 + 2x TMC2209 + MP1584EN 5V Buck
//   + Female 5.5x2.1 mm DC Barrel-to-Screw Adapter (ARD-04)
// Exports: axidraw_arduino_case_base.stl (PART_MODE="base")
//          axidraw_arduino_case_lid.stl  (PART_MODE="lid")
// Prints flat on Z=0 on Bambu Lab A1 (256x256x256 mm), zero supports!
// =============================================================================
include <../params.scad>;

PART_MODE = "base"; // "base" or "lid"
RENDER_STANDALONE = true;

ard_in_l  = 116.0; // X: Uno R3 (68.6mm) on left + MP1584EN Buck & DC adapter on right
ard_in_w  = 82.0;  // Y: Uno R3 (53.3mm) + generous wire & connector clearance
wall_t    = 3.0;
case_l    = ard_in_l + 2 * wall_t; // 122.0 mm
case_w    = ard_in_w + 2 * wall_t; // 88.0 mm
case_h    = 54.0;  // 51.0 mm clear internal stack height for Uno + CNC Shield v3 + TMC2209 + Duponts

// Official Arduino Uno R3 PCB origin inside case (USB port faces -X wall)
uno_x0 = -ard_in_l / 2 + 2.0; // -56.0
uno_y0 = -53.3 / 2;           // -26.65
uno_standoff_h = 5.0;
uno_holes = [
    [uno_x0 + 14.0, uno_y0 + 2.5],
    [uno_x0 + 15.3, uno_y0 + 50.8],
    [uno_x0 + 66.1, uno_y0 + 7.6],
    [uno_x0 + 66.1, uno_y0 + 35.6]
];

module arduino_cnc_case_base() {
    difference() {
        union() {
            // 1. Main rounded shell (122 x 88 x 54 mm)
            linear_extrude(height = case_h)
            offset(r = 4.0) offset(r = -4.0)
                square([case_l, case_w], center = true);

            // 2. Twin 4040 V-Slot mounting ears on -Y face (M5 T-nuts into rear 4040 beam)
            for (sx = [-40, 40]) {
                translate([sx, -case_w/2 - 9.0, 4.0])
                    cube([22.0, 20.0, 8.0], center = true);
            }
        }

        // Main interior cavity (3.0 mm solid floor)
        translate([0, 0, 3.0])
        linear_extrude(height = case_h)
        offset(r = 2.0) offset(r = -2.0)
            square([ard_in_l, ard_in_w], center = true);

        // M5 mounting holes on 4040 rail ears
        for (sx = [-40, 40]) {
            translate([sx, -case_w/2 - 11.0, -eps])
                cylinder(d = m5_clear, h = 10.0 + eps, $fn = 20);
        }

        // Arduino Uno USB Type-B port cutout on -X wall (Y = uno_y0 + 38.0 = +11.35)
        translate([-case_l/2, uno_y0 + 38.0, 15.5])
            cube([10.0 + eps, 14.5, 13.5], center = true);

        // Optional Uno DC jack clearance on -X wall (Y = uno_y0 + 7.6 = -19.05)
        translate([-case_l/2, uno_y0 + 7.6, 15.0])
            cube([10.0 + eps, 12.0, 13.0], center = true);

        // External 12V 5A DC 5.5x2.1mm Barrel Adapter (ARD-04) portal on +X wall
        translate([case_l/2, -18.0, 15.0])
            cube([10.0 + eps, 15.0, 14.5], center = true);

        // Main harness portal on -Y wall for Motor A/B, 175cm MG90S Servo, X-Min & Y-Min
        translate([0, -case_w/2, 36.0])
            cube([62.0, 10.0 + eps, 16.0], center = true);

        // Passive convection louver vents on +Y rear wall & +X upper wall
        for (i = [-2 : 2]) {
            translate([i * 18.0, case_w/2, 28.0])
                cube([5.0, 10.0 + eps, 24.0], center = true);
        }
        for (yy = [4.0, 16.0, 28.0]) {
            translate([case_l/2, yy, 28.0])
                cube([10.0 + eps, 4.5, 22.0], center = true);
        }

        // Zip-tie retention slots in floor under MP1584EN 5V buck bay (X=+36, Y=+16)
        for (dy = [-12.0, 12.0]) {
            translate([36.0, 16.0 + dy, -eps])
                cube([8.0, 3.2, 6.0], center = true);
        }
        // Zip-tie retention slots in floor under ARD-04 DC barrel adapter saddle (X=+38, Y=-18)
        for (dy = [-10.0, 10.0]) {
            translate([38.0, -18.0 + dy, -eps])
                cube([8.0, 3.2, 6.0], center = true);
        }
    }

    // 4x Official Arduino Uno R3 M3 PCB standoffs
    for (pt = uno_holes) {
        translate([pt[0], pt[1], 3.0 - eps])
        difference() {
            cylinder(d = 7.2, h = uno_standoff_h + eps, $fn = 20);
            translate([0, 0, -eps]) cylinder(d = m3_tap, h = uno_standoff_h + 2.0, $fn = 16);
        }
    }

    // Raised insulating cradle pad for MP1584EN 12V->5V 3A Buck Converter (22 x 17 mm @ X=+36, Y=+16)
    translate([36.0, 16.0, 3.0 - eps])
    difference() {
        cube([26.0, 21.0, 4.0 + eps], center = false);
        translate([2.0, 2.0, 2.0]) cube([22.0, 17.0, 3.0], center = false);
    }

    // Anti-pull retention rails for ARD-04 DC Barrel-to-Screw Adapter (X=+22..+56, Y=-18)
    for (sy = [-9.2, 9.2]) {
        translate([39.0, -18.0 + sy, 3.0 + 4.5 - eps])
            cube([32.0, 3.0, 9.0 + eps], center = true);
    }

    // 4x corner lid-screw bosses integrated flush inside walls
    for (sx = [-ard_in_l/2 + 4.5, ard_in_l/2 - 4.5],
         sy = [-ard_in_w/2 + 4.5, ard_in_w/2 - 4.5]) {
        translate([sx, sy, 3.0 - eps])
        difference() {
            cylinder(d = 8.5, h = case_h - 3.0 + eps, $fn = 20);
            translate([0, 0, case_h - 14.0])
                cylinder(d = m3_tap, h = 15.0 + eps, $fn = 16);
        }
    }
}

module arduino_cnc_case_lid() {
    lid_t = 3.0;
    difference() {
        union() {
            linear_extrude(height = lid_t)
            offset(r = 4.0) offset(r = -4.0)
                square([case_l, case_w], center = true);

            // Inner alignment lip dropping cleanly inside enclosure rim
            translate([0, 0, lid_t - eps])
            difference() {
                linear_extrude(height = 2.6 + eps)
                offset(r = 2.0) offset(r = -2.0)
                    square([ard_in_l - 0.8, ard_in_w - 0.8], center = true);
                translate([0, 0, -eps])
                linear_extrude(height = 3.0 + 2*eps)
                offset(r = 1.5) offset(r = -1.5)
                    square([ard_in_l - 18.0, ard_in_w - 18.0], center = true);
            }
        }

        // 4x corner M3 countersunk lid screw bores
        for (sx = [-ard_in_l/2 + 4.5, ard_in_l/2 - 4.5],
             sy = [-ard_in_w/2 + 4.5, ard_in_w/2 - 4.5]) {
            translate([sx, sy, -eps])
                cylinder(d = m3_clear, h = 8.0 + eps, $fn = 20);
            translate([sx, sy, -eps])
                cylinder(d1 = 6.2, d2 = m3_clear, h = 1.8, $fn = 20);
        }

        // Passive cooling grille centered over CNC Shield v3 TMC2209 heatsinks & MP1584EN buck
        for (i = [-4 : 4]) {
            translate([-4.0 + i * 9.5, 0.0, -eps])
            hull() {
                translate([0, -22]) cylinder(d = 3.6, h = 8.0, $fn = 16);
                translate([0,  22]) cylinder(d = 3.6, h = 8.0, $fn = 16);
            }
        }
    }
}

if (RENDER_STANDALONE) {
    if (PART_MODE == "lid") {
        arduino_cnc_case_lid();
    } else {
        arduino_cnc_case_base();
    }
}
