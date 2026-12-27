// =============================================================================
// A1-Plot CoreXY — Master Engineering Parameters & Tolerances
// =============================================================================
// All dimensions in millimeters (mm). Target printer: Bambu Lab A1 (256^3 mm).
// Immutable Core Hardware Boundary: 2020 V-Slot + POM V-Wheels + NEMA 17 +
// MKS DLC32 v2.1 (FluidNC GRBL) + MG90S Servo + 2x 6mm Steel Shafts / LM6UU.
// =============================================================================

$fn = 48;
eps = 0.04; // Boolean overlap/extension epsilon for guaranteed 2-manifold meshes

// --- Bambu Lab A1 Build Volume Guard ---
a1_bed_x = 256.0;
a1_bed_y = 256.0;
a1_bed_z = 256.0;
a1_safe_margin = 6.0;

// --- Frame Geometry (A3 Landscape Core -> A2 Portrait Expansion) ---
// A3 Landscape (420 x 297 mm) and A2 Portrait (420 x 594 mm) share 420 mm width!
frame_x_len     = 600.0; // 3x 600mm 2020 V-Slot (Front tie, Rear tie, Moving X-bridge)
frame_y_len_a3  = 500.0; // 2x 500mm 2020 V-Slot (v1 A3 frame -> 440 x 320 mm travel)
frame_y_len_a2  = 800.0; // 2x 800mm 2020 V-Slot (v2 A2 frame -> 440 x 620 mm travel)

rail_x_offset   = 280.0; // Left/Right Y-rail centerline X = +/-280 mm (outer edge = +/-290)
rail_z          = 24.0;  // Frame 2020 centerline Z = 24 mm -> bottom at Z=14 mm (14mm paper slot!)
x_bridge_z      = 46.0;  // Moving X-bridge 2020 centerline Z = 46 mm (bottom=36, top=56)

// Paper dimensions (ISO)
a3_paper_w = 420.0;
a3_paper_d = 297.0;
a2_paper_w = 420.0;
a2_paper_d = 594.0;

// --- 2020 V-Slot Extrusion & Fastener Tolerances (PETG/PLA+) ---
v20         = 20.0;
v20_clear   = 20.28; // Slip fit pocket width for 2020 extrusion
slot_w      = 6.1;   // V-Slot T-channel mouth width
slot_tab_w  = 5.85;  // Printed anti-rotation tab width inside 2020 slot
slot_tab_h  = 1.6;

m5_clear    = 5.25;
m5_cbore_d  = 9.5;
m5_nut_af   = 8.15;
m5_nut_h    = 4.2;

m3_clear    = 3.25;
m3_tap      = 2.95;
m3_cbore_d  = 6.1;
m3_nut_af   = 5.65;  // Captive M3 hex nut across-flats (no soldering iron required)
m3_nut_h    = 2.65;

m25_clear   = 2.75;
m25_nut_af  = 5.15;
m25_nut_h   = 2.1;

// --- POM V-Wheel Kinematics (OpenBuilds standard Delrin V-Wheel + 625ZZ) ---
vwheel_od       = 23.9;
vwheel_w        = 10.2;
vwheel_offset   = 19.95; // Distance from 2020 rail center to V-wheel axle center
fixed_wheel_d   = 5.12;  // M5 bolt bore
eccentric_od_d  = 7.20;  // Standard 5mm-bore eccentric spacer OD (~7.14mm) + clearance
y_wheel_span_y  = 54.0;  // Outer wheel center-to-center spacing along Y-rail
x_wheel_span_x  = 46.0;  // Top wheel center-to-center spacing along X-bridge

// --- Stacked Orthogonal CoreXY Belt System (Zero Crossing, Above X-Bridge!) ---
belt_w          = 6.0;   // Standard GT2 6mm fiberglass-reinforced timing belt
belt_t          = 1.38;
belt_pitch_d    = 12.73; // 20T GT2 pulley pitch diameter (20 * 2 / pi)
belt_z_a        = 62.0;  // Belt A centerline (Z = 59..65 mm, 3.0mm above X-bridge top Z=56)
belt_z_b        = 70.0;  // Belt B centerline (Z = 67..73 mm, 2.0mm clear gap above Belt A!)
belt_pulley_x   = 258.0; // Rear motor A/B pulley center X = +/-258 mm
belt_idler_x    = 251.6; // Inner return belt line X = +/-251.6 mm (tangent of 20T pulley)
belt_front_dy   = 19.0;  // X-carriage belt centerline forward/offset Y from gantry_y

// --- NEMA 17 Stepper (17HS4401) ---
nema_w          = 42.3;
nema_len        = 40.0;
nema_bolt_span  = 31.0;
nema_boss_d     = 23.2;  // 22mm pilot boss + clearance
nema_shaft_d    = 5.0;
nema_shaft_len  = 24.0;

// --- Endstop Microswitch (KW11 / Makerbot V-15 style PCB-less miniature lever) ---
sw_l            = 19.9;
sw_w            = 6.5;
sw_h            = 10.2;
sw_hole_span    = 9.5;
sw_hole_d       = 2.65;

// --- Z-Axis Linear Guide (Fixed 6mm Shafts in X-Carriage + Moving LM6UU Slider) ---
z_shaft_d       = 6.06;  // Tight clamp bore for 6mm hardened steel rod
z_shaft_len     = 80.0;
z_shaft_span    = 22.0;  // Center-to-center spacing between twin 6mm shafts
lm6uu_od        = 12.18; // Press/clamp fit for LM6UU (12mm OD x 19mm L)
lm6uu_len       = 19.2;
z_stroke_max    = 14.0;

// --- MG90S Metal-Gear Micro Servo ---
mg90s_l         = 23.2;
mg90s_w         = 12.6;
mg90s_h         = 22.7;
mg90s_ear_span  = 28.0;
mg90s_ear_l     = 32.8;
mg90s_horn_d    = 4.95;  // Spline recess OD for stock MG90S horn hub

// --- Kinematic Magnetic V-Dovetail Toolhead Interface ---
dt_w_base       = 22.0;  // Narrow root width of male dovetail
dt_w_top        = 28.0;  // Wide flared width of male dovetail (60-deg flanks)
dt_depth        = 5.0;   // Dovetail engagement depth
dt_h            = 26.0;  // Vertical length of dovetail plate
dt_tol          = 0.22;  // Slip/snap printing clearance
mag_d           = 6.18;  // 6x3 mm N35/N52 neodymium disc magnet pocket diameter
mag_h           = 3.15;  // Pocket depth
mag_span_x      = 12.0;
pen_tip_drop    = 14.0;  // Standard pen tip stick-out below kinematic collar datum

// --- Pen Collet Limits ---
pen_d_min       = 6.0;   // Bic / Sakura Pigma Micron / Staedtler Fineliner
pen_d_max       = 20.0;  // Thick Posca / Sharpie Magnum / Brush markers

// --- Electronics Enclosure: MKS DLC32 v2.1 ---
dlc_pcb_l       = 110.0;
dlc_pcb_w       = 90.0;
dlc_pcb_t       = 1.6;
dlc_hole_x      = 102.0; // MKS DLC32 v2.1 mounting hole X span
dlc_hole_y      = 82.0;  // MKS DLC32 v2.1 mounting hole Y span
dlc_standoff_h  = 6.0;

// --- Usable Travel Envelope ---
travel_x_max    = 440.0;
travel_y_a3_max = 320.0;
travel_y_a2_max = 620.0;
