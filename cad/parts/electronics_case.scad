// =============================================================================
// electronics_case.scad — Ventilated MKS DLC32 v2.1 2020-Mounted Enclosure
// Exports: electronics_case_base.stl (PART_MODE="base")
//          electronics_case_lid.stl  (PART_MODE="lid")
// Fits MKS DLC32 v2.1 PCB (110 x 90 mm, 102.0 x 82.0 mm M3 hole pattern).
// Prints flat on Z=0, zero supports!
// =============================================================================
include <../params.scad>;

PART_MODE = "base"; // "base" or "lid"
RENDER_STANDALONE = true;

case_in_l = dlc_pcb_l + 8.0; // 118 mm inner length
case_in_w = dlc_pcb_w + 8.0; // 98 mm inner width
wall_t    = 3.0;
case_l    = case_in_l + 2*wall_t; // 124 mm
case_w    = case_in_w + 2*wall_t; // 104 mm
case_h    = 34.0;

module electronics_case_base() {
    difference() {
        union() {
            // Outer rounded shell (124 x 104 x 34 mm)
            linear_extrude(height = case_h)
            offset(r = 4.0) offset(r = -4.0)
                square([case_l, case_w], center = true);

            // 2x 2020 V-Slot rear mounting ears (bolting flat onto rear 600mm rail via M5 T-nuts!)
            for (sx = [-40, 40]) {
                translate([sx, -case_w/2 - 9.0, 4.0])
                    cube([22.0, 20.0, 8.0], center = true);
            }
        }

        // Main interior cavity (floor thickness 3.0 mm)
        translate([0, 0, 3.0])
        linear_extrude(height = case_h)
        offset(r = 2.0) offset(r = -2.0)
            square([case_in_l, case_in_w], center = true);

        // M5 mounting holes on 2020 rail ears
        for (sx = [-40, 40]) {
            translate([sx, -case_w/2 - 11.0, -eps])
                cylinder(d = m5_clear, h = 10.0 + eps, $fn = 20);
        }

        // DC 12V 5.5x2.1mm Barrel Jack & USB-C/Micro port openings on +X wall
        translate([case_l/2, -26.0, 14.5])
            cube([10.0 + eps, 14.0, 13.0], center = true);
        translate([case_l/2, -8.0, 13.0])
            cube([10.0 + eps, 13.0, 9.0], center = true);

        // Cable routing notch on -Y wall for Motor A, Motor B, MG90S Servo, and X/Y Endstops
        translate([0, -case_w/2, 22.0])
            cube([56.0, 10.0 + eps, 12.0], center = true);

        // Ventilation louvre slots on -X and +Y walls
        for (i = [-2 : 2]) {
            translate([-case_l/2, i * 14.0, 18.0])
                cube([10.0 + eps, 4.0, 16.0], center = true);
            translate([i * 18.0, case_w/2, 18.0])
                cube([5.0, 10.0 + eps, 16.0], center = true);
        }
    }

    // 4x MKS DLC32 v2.1 PCB standoffs (102.0 x 82.0 mm pattern, M3 self-tapping pilot)
    for (sx = [-dlc_hole_x/2, dlc_hole_x/2], sy = [-dlc_hole_y/2, dlc_hole_y/2]) {
        translate([sx, sy, 3.0 - eps])
        difference() {
            cylinder(d = 8.0, h = dlc_standoff_h + eps, $fn = 20);
            translate([0, 0, -eps]) cylinder(d = m3_tap, h = dlc_standoff_h + 2.0, $fn = 16);
        }
    }

    // 4x corner lid-screw bosses integrated flush inside walls
    for (sx = [-case_in_l/2 + 4.5, case_in_l/2 - 4.5],
         sy = [-case_in_w/2 + 4.5, case_in_w/2 - 4.5]) {
        translate([sx, sy, 3.0 - eps])
        difference() {
            cylinder(d = 8.5, h = case_h - 3.0 + eps, $fn = 20);
            translate([0, 0, case_h - 14.0])
                cylinder(d = m3_tap, h = 15.0 + eps, $fn = 16);
        }
    }
}

module electronics_case_lid() {
    lid_t = 3.0;
    difference() {
        union() {
            linear_extrude(height = lid_t)
            offset(r = 4.0) offset(r = -4.0)
                square([case_l, case_w], center = true);

            // Inner alignment lip dropping lightly inside case cavity
            translate([0, 0, lid_t - eps])
            difference() {
                linear_extrude(height = 2.6 + eps)
                offset(r = 2.0) offset(r = -2.0)
                    square([case_in_l - 0.8, case_in_w - 0.8], center = true);
                translate([0, 0, -eps])
                linear_extrude(height = 3.0 + 2*eps)
                offset(r = 1.5) offset(r = -1.5)
                    square([case_in_l - 18.0, case_in_w - 18.0], center = true);
            }
        }

        // 4x corner M3 lid screw holes with countersinks on Z=0
        for (sx = [-case_in_l/2 + 4.5, case_in_l/2 - 4.5],
             sy = [-case_in_w/2 + 4.5, case_in_w/2 - 4.5]) {
            translate([sx, sy, -eps])
                cylinder(d = m3_clear, h = 8.0 + eps, $fn = 20);
            translate([sx, sy, -eps])
                cylinder(d1 = 6.2, d2 = m3_clear, h = 1.8, $fn = 20);
        }

        // Passive cooling grille vents over TMC2209 drivers
        for (i = [-4 : 4]) {
            translate([-12.0 + i * 9.0, 4.0, -eps])
            hull() {
                translate([0, -24]) cylinder(d = 3.6, h = 8.0, $fn = 16);
                translate([0,  24]) cylinder(d = 3.6, h = 8.0, $fn = 16);
            }
        }
    }
}

if (RENDER_STANDALONE) {
    if (PART_MODE == "lid") {
        electronics_case_lid();
    } else {
        electronics_case_base();
    }
}
