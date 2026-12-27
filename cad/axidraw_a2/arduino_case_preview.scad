// =============================================================================
// arduino_case_preview.scad — OpenSCAD Visual Proof of Arduino Uno R3 +
//   Moduł Shield CNC V3 + 2x TMC2209 + MP1584EN 5V Buck + DC Barrel Adapter
//   seated inside axidraw_arduino_case_base.stl!
// =============================================================================
include <params.scad>;
use <parts/arduino_cnc_case.scad>;

// Enclosure base
color([0.16, 0.39, 0.90]) arduino_cnc_case_base();

// Arduino Uno R3 PCB (blue, 68.6 x 53.3 mm) at Z = 8.0 mm
translate([-21.7, 0, 8.0]) {
    color([0.08, 0.38, 0.62])
        translate([0, 0, 0.8]) cube([68.6, 53.3, 1.6], center = true);
    // Silver USB Type-B port on -X edge
    color([0.82, 0.84, 0.87])
        translate([-28.5, 11.35, 7.0]) cube([16.0, 12.0, 10.8], center = true);
    // Uno DC barrel jack
    color([0.14, 0.15, 0.17])
        translate([-28.0, -19.0, 6.8]) cube([14.0, 9.0, 10.5], center = true);

    // Stacked Red Moduł Shield CNC V3 (68.6 x 53.3 mm) at Z = +14.0 mm above Uno
    translate([0, 0, 14.0]) {
        color([0.82, 0.16, 0.16])
            translate([0, 0, 0.8]) cube([68.6, 53.3, 1.6], center = true);
        // Blue 12-36V power screw terminal on -X edge
        color([0.10, 0.45, 0.88])
            translate([-27.0, 0, 6.2]) cube([10.0, 12.0, 10.0], center = true);
        // 2x TMC2209 drivers in X & Y slots + blue aluminum heatsinks!
        for (yy = [-15.5, 0.5]) {
            color([0.14, 0.15, 0.18])
                translate([6.0, yy, 5.5]) cube([20.5, 15.2, 4.5], center = true);
            color([0.06, 0.52, 0.88])
                translate([6.0, yy, 12.5]) cube([9.0, 9.0, 9.5], center = true);
        }
        // Empty Z & A driver sockets
        color([0.22, 0.24, 0.27])
            translate([6.0, 16.5, 3.5]) cube([20.5, 15.2, 4.0], center = true);
        // Right-side endstop / Z+ (D11 PWM) pin header bank
        color([0.95, 0.96, 0.98])
            translate([27.0, 4.0, 5.5]) cube([6.0, 32.0, 7.5], center = true);
    }
}

// MP1584EN 12V -> 5V 3A Buck Converter (green PCB, 22 x 17 mm)
translate([49.0, 26.5, 5.5]) {
    color([0.12, 0.54, 0.24]) cube([22.0, 17.0, 1.6], center = true);
    color([0.22, 0.24, 0.26]) translate([-4.0, 0, 3.0]) cube([7.0, 7.0, 4.5], center = true);
    color([0.85, 0.72, 0.18]) translate([5.5, 4.0, 2.5]) cylinder(d = 3.5, h = 2.5, $fn = 16);
}

// ARD-04 Female 5.5x2.1 mm DC Barrel-to-Screw Adapter
translate([40.0, -18.0, 11.5]) {
    color([0.16, 0.17, 0.20]) cube([34.0, 14.0, 13.0], center = true);
    color([0.12, 0.56, 0.24]) translate([-14.0, 0, 1.0]) cube([10.0, 13.0, 11.0], center = true);
}

// Ventilated lid shown floating neatly beside base for visual inspection
translate([0, -104, 0])
    color([0.25, 0.48, 0.94]) arduino_cnc_case_lid();
