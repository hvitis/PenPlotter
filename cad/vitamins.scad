// =============================================================================
// A1-Plot CoreXY — Vitamin (Non-Printed Hardware) Visualization Models
// =============================================================================
include <params.scad>;

// 2020 V-Slot extrusion centered along X axis (length len)
module vslot_2020_x(len = 600, col = [0.68, 0.72, 0.76]) {
    color(col)
    rotate([0, 90, 0])
    linear_extrude(height = len, center = true)
    difference() {
        offset(r = 1.2) offset(r = -1.2) square([v20, v20], center = true);
        circle(d = 4.2, $fn = 16);
        for (a = [0, 90, 180, 270]) {
            rotate([0, 0, a]) {
                translate([8.2, 0]) square([4.4, 6.2], center = true);
                translate([6.2, 0]) square([3.6, 11.2], center = true);
            }
        }
    }
}

module vslot_2020_y(len = 500, col = [0.68, 0.72, 0.76]) {
    rotate([0, 0, 90]) vslot_2020_x(len, col);
}

// NEMA 17 stepper motor centered on shaft axis; flange top at Z = 0, body goes down to -nema_len
module nema17_motor() {
    union() {
        color([0.16, 0.17, 0.19])
            translate([0, 0, -nema_len/2])
                cube([42.0, 42.0, nema_len - 8.0], center = true);
        color([0.78, 0.80, 0.82]) {
            translate([0, 0, -4.0]) cube([42.0, 42.0, 8.0], center = true);
            translate([0, 0, -nema_len + 3.0]) cube([42.0, 42.0, 6.0], center = true);
            cylinder(d = 22.0, h = 2.0, $fn = 32);
            cylinder(d = nema_shaft_d, h = nema_shaft_len, $fn = 24);
        }
    }
}

module pom_vwheel() {
    color([0.12, 0.13, 0.15])
    difference() {
        union() {
            translate([0, 0, -vwheel_w/2]) cylinder(d1 = 19.2, d2 = vwheel_od, h = vwheel_w/2, $fn = 32);
            cylinder(d1 = vwheel_od, d2 = 19.2, h = vwheel_w/2, $fn = 32);
        }
        cylinder(d = 5.2, h = vwheel_w + 2, center = true, $fn = 20);
    }
    color([0.78, 0.80, 0.82])
    difference() {
        cylinder(d = 11.5, h = vwheel_w + 0.4, center = true, $fn = 24);
        cylinder(d = 5.1, h = vwheel_w + 2, center = true, $fn = 20);
    }
}

module gt2_pulley_20t() {
    color([0.82, 0.84, 0.87])
    union() {
        translate([0, 0, -7.0]) cylinder(d = 16.0, h = 4.0, $fn = 28);
        translate([0, 0, -3.0]) cylinder(d = 12.2, h = 6.5, $fn = 28);
        translate([0, 0, 3.5])  cylinder(d = 16.0, h = 1.2, $fn = 28);
    }
}

module gt2_idler_pulley() {
    color([0.80, 0.82, 0.85])
    union() {
        translate([0, 0, -4.0]) cylinder(d = 18.0, h = 1.0, $fn = 28);
        translate([0, 0, -3.0]) cylinder(d = 12.1, h = 6.0, $fn = 28);
        translate([0, 0, 3.0])  cylinder(d = 18.0, h = 1.0, $fn = 28);
    }
}

module shaft_6mm(len = 80) {
    color([0.85, 0.87, 0.90])
        cylinder(d = 6.0, h = len, center = true, $fn = 24);
}

module lm6uu_bearing() {
    color([0.72, 0.75, 0.79])
    difference() {
        cylinder(d = 12.0, h = 19.0, center = true, $fn = 28);
        cylinder(d = 6.1, h = 21.0, center = true, $fn = 20);
    }
}

// MG90S micro servo; horn shaft centered at (0,0), top of body at Z = 0
module mg90s_servo() {
    color([0.12, 0.45, 0.86]) {
        translate([0, -5.8, -11.3]) cube([mg90s_w - 0.4, mg90s_l - 0.4, mg90s_h], center = true);
        translate([0, -5.8, -5.5])  cube([mg90s_w - 0.4, mg90s_ear_l, 2.5], center = true);
    }
    color([0.85, 0.87, 0.90]) {
        cylinder(d = 11.8, h = 4.2, $fn = 24);
        cylinder(d = 4.9, h = 7.2, $fn = 20);
    }
}

// MKS DLC32 v2.1 PCB model centered on board XY, bottom at Z = 0
module mks_dlc32_board() {
    color([0.10, 0.46, 0.24])
        translate([0, 0, dlc_pcb_t/2]) cube([dlc_pcb_l, dlc_pcb_w, dlc_pcb_t], center = true);
    // TMC2209 drivers (X, Y) + empty Z socket
    color([0.15, 0.16, 0.18]) {
        translate([-28, 12, dlc_pcb_t + 6]) cube([15, 20, 12], center = true);
        translate([-4,  12, dlc_pcb_t + 6]) cube([15, 20, 12], center = true);
    }
    color([0.75, 0.78, 0.82])
        translate([20, 12, dlc_pcb_t + 2]) cube([15, 20, 4], center = true); // Spare Z socket
    // ESP32 module
    color([0.72, 0.74, 0.78])
        translate([-30, -24, dlc_pcb_t + 2.5]) cube([18, 25, 4.5], center = true);
    // DC barrel jack & USB port
    color([0.12, 0.12, 0.14])
        translate([48, -28, dlc_pcb_t + 5.5]) cube([14, 9.5, 11], center = true);
    color([0.80, 0.82, 0.85])
        translate([48, -10, dlc_pcb_t + 3.5]) cube([11, 10, 6.5], center = true);
}

// Sealed 240V AC -> 12V 5A DC Desktop Adapter Brick
module acdc_brick_12v5a() {
    color([0.14, 0.15, 0.17])
        translate([0, 0, 16]) cube([48, 112, 32], center = true);
    color([0.20, 0.78, 0.35])
        translate([0, -40, 32.1]) cylinder(d = 4.0, h = 0.6, $fn = 16);
}

// ISO paper sheet resting on Z = 0.1
module iso_paper_sheet(w = 420, d = 297) {
    color([0.97, 0.98, 0.99])
        translate([0, 0, 0.25]) cube([w, d, 0.3], center = true);
}

// Plotter pen with tip at (0,0,0) pointing up +Z
module plotter_pen(d = 10.5, len = 132, cap_col = [0.18, 0.45, 0.92]) {
    color([0.85, 0.87, 0.90])
        cylinder(d1 = 0.9, d2 = 4.2, h = 6.0, $fn = 20);
    color([0.15, 0.16, 0.19])
        translate([0, 0, 6.0]) cylinder(d1 = 4.2, d2 = d, h = 11.0, $fn = 24);
    color([0.18, 0.19, 0.22])
        translate([0, 0, 17.0]) cylinder(d = d, h = len - 42.0, $fn = 24);
    color(cap_col)
        translate([0, 0, len - 25.0]) cylinder(d = d + 0.8, h = 25.0, $fn = 24);
}
