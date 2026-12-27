// =============================================================================
// A2-AxiDraw CoreXY Cantilever — Master Engineering Parameters & Tolerances
// =============================================================================
// "Ramię wspornikowe CoreXY w stylu AxiDraw" for ISO A2 Landscape (594 x 420 mm).
// Target printer: Bambu Lab A1 (256 x 256 x 256 mm), 0 supports, PETG Basic.
// Shared Core Hardware with v1: 2x NEMA 17, MKS DLC32 v2.1, 2x TMC2209, MG90S,
// 2x 6x80mm shafts + LM6UU, 6x3mm magnets, CE 12V 5A brick, kinematic toolheads.
// Cantilever Motion Core: 4040 V-Slot (900mm) + MGN12H (800mm) X-Base,
//                         2040 V-Slot upright (640mm) + MGN12H (600mm) Y-Arm.
// =============================================================================

$fn = 48;
eps = 0.04;

// --- Bambu Lab A1 Build Volume Guard ---
a1_bed_x = 256.0;
a1_bed_y = 256.0;
a1_bed_z = 256.0;

// --- ISO A2 Landscape Format & Usable Travel ---
a2_paper_w    = 594.0; // X width (landscape)
a2_paper_d    = 420.0; // Y depth (cantilever reach)
travel_x_max  = 610.0; // X usable travel (594 + 16 mm margin)
travel_y_max  = 440.0; // Y usable travel (420 + 20 mm margin)
paper_cy      = -38.0; // Paper Y center -> paper spans Y = [-248 .. +172]

// --- Stationary Rear X-Base Beam (4040 V-Slot, 900 mm) ---
v20           = 20.0;
v40           = 40.0;
v20_clear     = 20.28;
v40_clear     = 40.32;
beam_x_len    = 900.0; // Spans X = [-450 .. +450]
beam_y        = 290.0; // 4040 Y centerline (Y = 270..310, 98mm behind A2 paper!)
beam_z_bot    = 6.0;   // 6mm pedestal base + anti-slip rubber feet
beam_z_center = beam_z_bot + v40/2; // Z = 26.0 mm
beam_z_top    = beam_z_bot + v40;   // Z = 46.0 mm

// --- MGN12H Linear Rails & Carriages ---
mgn12_rail_w  = 12.0;
mgn12_rail_h  = 8.0;
mgn12h_w      = 27.0;
mgn12h_l      = 45.4;
mgn12h_h      = 10.0;
mgn12h_stack  = 13.0; // Total height from rail bottom to block top
mgn12h_hole   = 20.0; // 20 x 20 mm M3 bolt pattern on MGN12H block

x_rail_len    = 800.0; // MGN12 X-rail on Top-Front 4040 V-slot
x_rail_y      = beam_y - 10.0; // Y = 280.0 mm (Top-Front V-slot of 4040!)
x_block_top_z = beam_z_top + mgn12h_stack; // Z = 59.0 mm
x_block_span  = 104.0; // 2x MGN12H X-blocks at X_local = +/-52.0 (58.6mm belt gap!)

// --- Single-Plane Zero-Crossing AxiDraw CoreXY Belt System ---
belt_w        = 6.0;
belt_t        = 1.38;
belt_pitch_d  = 12.73; // 20T GT2 pitch diameter
belt_pitch_r  = belt_pitch_d / 2.0; // 6.365 mm
belt_z        = 60.0;  // Single horizontal plane (Z = 57..63 -> 3.0mm above MGN12 X-rail Z=54!)

motor_x       = 432.0; // Motor A (-432) & Motor B (+432)
motor_y       = 333.0; // 2.0mm clear behind 4040 rear face (Y=310)!
motor_flange_z = 46.0; // Shaft (24mm) rises Z=46..70 -> 20T pulley centered at Z=60.0!

belt_x_front_y = motor_y - belt_pitch_r; // Y = 326.635 mm (L2, L7)
belt_x_rear_y  = motor_y + belt_pitch_r; // Y = 339.365 mm (L3, L6)
belt_arm_x     = 18.0;                   // Y-arm belt runs at X_local = +/-18.0 mm

// 4x Smooth Turning Idlers on Central X-Carriage (orthogonal 90 deg turns, 7.5mm gap!)
car_idler_x       = belt_arm_x + belt_pitch_r;       // +/-24.365 mm
car_idler_front_y = belt_x_front_y - belt_pitch_r;   // Y = 320.27 mm
car_idler_rear_y  = belt_x_rear_y + belt_pitch_r;    // Y = 345.73 mm

// --- Central X-Carriage Bridge & Cantilever Y-Arm (2040 Upright + MGN12H 600mm) ---
x_car_deck_bot_z = 67.0; // 4.0 mm clear air gap ABOVE Belt top (Z=63.0)!
x_car_deck_t     = 8.0;
x_car_deck_top_z = x_car_deck_bot_z + x_car_deck_t; // Z = 75.0 mm

y_block_front_y  = 260.0;
y_block_rear_y   = 340.0; // 80.0 mm center-to-center pitch on Y-rail!
y_rail_len       = 600.0;
y_rail_top_z     = x_car_deck_top_z + mgn12h_stack; // Z = 88.0 mm

arm_len          = 640.0; // 2040 V-Slot upright (20mm X x 40mm Z)
arm_z_bot        = y_rail_top_z;          // Z = 88.0 mm
arm_z_center     = arm_z_bot + v40 / 2.0; // Z = 108.0 mm
arm_z_top        = arm_z_bot + v40;       // Z = 128.0 mm
arm_front_y_home = 210.0; // At Y_machine=0: front end at +210, pen tip at +182!
pen_tip_y_offset = -28.0; // Pen tip sits 28mm forward of Y-arm front face

// --- Shared Hardware Tolerances (matching v1 core ecosystem) ---
m5_clear    = 5.25;
m5_cbore_d  = 9.5;
m5_nut_af   = 8.15;
m5_nut_h    = 4.2;

m3_clear    = 3.25;
m3_tap      = 2.95;
m3_cbore_d  = 6.1;
m3_nut_af   = 5.65;
m3_nut_h    = 2.65;

m25_clear   = 2.75;
m25_nut_af  = 5.15;
m25_nut_h   = 2.1;

// --- NEMA 17 Stepper (17HS4401) ---
nema_w          = 42.3;
nema_len        = 40.0;
nema_bolt_span  = 31.0;
nema_boss_d     = 23.2;
nema_shaft_d    = 5.0;
nema_shaft_len  = 24.0;

// --- Endstop Microswitch (KW11) ---
sw_l            = 19.9;
sw_w            = 6.5;
sw_h            = 10.2;
sw_hole_span    = 9.5;
sw_hole_d       = 2.65;

// --- Shared Z-Axis Linear Guide & Toolhead (100% compatible with v1 STLs!) ---
z_shaft_d       = 6.06;
z_shaft_len     = 80.0;
z_shaft_span    = 22.0;
lm6uu_od        = 12.18;
lm6uu_len       = 19.2;
z_stroke_max    = 14.0;

mg90s_l         = 23.2;
mg90s_w         = 12.6;
mg90s_h         = 22.7;
mg90s_ear_span  = 28.0;
mg90s_ear_l     = 32.8;
mg90s_horn_d    = 4.95;

dt_w_base       = 22.0;
dt_w_top        = 28.0;
dt_depth        = 5.0;
dt_h            = 26.0;
dt_tol          = 0.22;
mag_d           = 6.18;
mag_h           = 3.15;
mag_span_x      = 12.0;

// --- MKS DLC32 v2.1 ---
dlc_pcb_l       = 110.0;
dlc_pcb_w       = 90.0;
dlc_pcb_t       = 1.6;
dlc_hole_x      = 102.0;
dlc_hole_y      = 82.0;
dlc_standoff_h  = 6.0;
