// =============================================================================
// A2-AxiDraw CoreXY Cantilever — Vitamin Visualization Models
// =============================================================================
include <params.scad>;

// 2D cross-section of a single 20x20 V-Slot cell
module vslot_cell_2d() {
    difference() {
        offset(r = 1.1) offset(r = -1.1) square([v20, v20], center = true);
        circle(d = 4.2, $fn = 14);
        for (a = [0, 90, 180, 270]) {
            rotate([0, 0, a]) {
                translate([8.2, 0]) square([4.4, 6.2], center = true);
                translate([6.2, 0]) square([3.6, 11.2], center = true);
            }
        }
    }
}

// 4040 V-Slot extrusion along X axis (40mm Y x 40mm Z)
module vslot_4040_x(len = 900, col = [0.68, 0.72, 0.77]) {
    color(col)
    rotate([0, 90, 0])
    linear_extrude(height = len, center = true)
    union() {
        for (sx = [-10, 10], sy = [-10, 10])
            translate([sx, sy]) vslot_cell_2d();
        square([24, 24], center = true);
    }
}

// 2040 V-Slot upright along Y axis (20mm X wide x 40mm Z tall)
module vslot_2040_y_upright(len = 640, col = [0.74, 0.78, 0.83]) {
    color(col)
    rotate([90, 0, 0])
    linear_extrude(height = len, center = true)
    union() {
        translate([0, -10]) vslot_cell_2d();
        translate([0,  10]) vslot_cell_2d();
        square([14, 16], center = true);
    }
}

// MGN12 Steel Linear Rail along X axis (bottom at Z=0, top at Z=8)
module mgn12_rail_x(len = 800) {
    color([0.52, 0.56, 0.62])
    translate([0, 0, mgn12_rail_h / 2])
        cube([len, mgn12_rail_w, mgn12_rail_h], center = true);
}

// MGN12 Steel Linear Rail along Y axis (bottom at Z=0, top at Z=8)
module mgn12_rail_y(len = 600) {
    rotate([0, 0, 90]) mgn12_rail_x(len);
}

// MGN12H Linear Carriage Block sliding along X (rail bottom at Z=0, block top at Z=13)
module mgn12h_block_x() {
    color([0.16, 0.44, 0.24])
        translate([0, 0, 3.0 + mgn12h_h / 2])
            cube([mgn12h_l - 8.0, mgn12h_w, mgn12h_h], center = true);
    color([0.14, 0.16, 0.19])
    for (sx = [-(mgn12h_l/2 - 2.0), (mgn12h_l/2 - 2.0)]) {
        translate([sx, 0, 3.0 + mgn12h_h / 2])
            cube([4.0, mgn12h_w - 1.0, mgn12h_h - 0.6], center = true);
    }
}

// MGN12H Linear Carriage Block sliding along Y (rail bottom at Z=0, block top at Z=13)
// When used INVERTED (block bolted on X-carriage deck Z=0..10, rail riding on top Z=5..13):
module mgn12h_block_y_inverted() {
    color([0.16, 0.44, 0.24])
        translate([0, 0, mgn12h_h / 2])
            cube([mgn12h_w, mgn12h_l - 8.0, mgn12h_h], center = true);
    color([0.14, 0.16, 0.19])
    for (sy = [-(mgn12h_l/2 - 2.0), (mgn12h_l/2 - 2.0)]) {
        translate([0, sy, mgn12h_h / 2])
            cube([mgn12h_w - 1.0, 4.0, mgn12h_h - 0.6], center = true);
    }
}

// Reuse core hardware vitamins from v1 (NEMA 17, pulleys, MG90S, shafts, LM6UU, DLC32, pen, paper)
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

module mks_dlc32_board() {
    color([0.10, 0.46, 0.24])
        translate([0, 0, dlc_pcb_t/2]) cube([dlc_pcb_l, dlc_pcb_w, dlc_pcb_t], center = true);
    color([0.15, 0.16, 0.18]) {
        translate([-28, 12, dlc_pcb_t + 6]) cube([15, 20, 12], center = true);
        translate([-4,  12, dlc_pcb_t + 6]) cube([15, 20, 12], center = true);
    }
    color([0.75, 0.78, 0.82])
        translate([20, 12, dlc_pcb_t + 2]) cube([15, 20, 4], center = true);
    color([0.72, 0.74, 0.78])
        translate([-30, -24, dlc_pcb_t + 2.5]) cube([18, 25, 4.5], center = true);
    color([0.12, 0.12, 0.14])
        translate([48, -28, dlc_pcb_t + 5.5]) cube([14, 9.5, 11], center = true);
    color([0.80, 0.82, 0.85])
        translate([48, -10, dlc_pcb_t + 3.5]) cube([11, 10, 6.5], center = true);
}

module acdc_brick_12v5a() {
    color([0.14, 0.15, 0.17])
        translate([0, 0, 16]) cube([48, 112, 32], center = true);
    color([0.20, 0.78, 0.35])
        translate([0, -40, 32.1]) cylinder(d = 4.0, h = 0.6, $fn = 16);
}

module iso_paper_sheet(w = 594, d = 420) {
    color([0.97, 0.98, 0.99])
        translate([0, 0, 0.25]) cube([w, d, 0.3], center = true);
}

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
