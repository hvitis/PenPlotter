# A2-AxiDraw CoreXY Cantilever — Engineering & Build Manual

**"Ramię wspornikowe CoreXY w stylu AxiDraw · Format A2 (`594 × 420 mm`)"**

![A2-AxiDraw CoreXY Cantilever Assembly](images/axidraw_a2/axidraw_a2_iso.png)

---

## 1. Why Build the A2-AxiDraw Cantilever Version?

Compared to the closed 4-rail rectangular gantry ([`README.md`](../README.md)), the **A2-AxiDraw CoreXY Cantilever** puts **100% of its frame behind the drawing surface**, leaving the front, left, and right edges of your **ISO A2 Landscape (`594 × 420 mm`)** sheet completely unobstructed:

- **Plot on oversized items**: huge posters, open sketchbooks, watercolor blocks, envelopes, canvas panels, and wood plaques — nothing collides with side or front frame rails!
- **True Zero-Crossing Single-Plane CoreXY Cantilever Belt (`Z = 60.0 mm`)**: Both stationary NEMA 17 motors sit behind the rear `900 mm` `4040 V-Slot` beam. One continuous `3.1 m` GT2 6 mm belt wraps Motor A, 4× smooth turning idlers on the Central X-Carriage, 2× toothed 20T return idlers at the rear tail of the Y-arm, and Motor B — mathematically obeying exact CoreXY (`ΔA = ΔX + ΔY`, `ΔB = -ΔX + ΔY`) with **symmetric left/right pull on the Y-arm** and **zero belt crossing**.
- **Twin `MGN12H` Linear Rail Rigidity for A2 Overhang**:
  - **X-Axis**: `900 mm` `4040 V-Slot` torsion box + `800 mm` `MGN12` rail + `2× MGN12H` blocks spaced `104 mm` apart + mid-span anti-sag Center Foot (`450 mm` max unsupported span).
  - **Y-Cantilever Arm**: `640 mm` `2040 V-Slot` oriented **vertically (`20 × 40 mm`)** + `600 mm` `MGN12` steel rail bolted along its bottom slot riding on `2× MGN12H` blocks spaced `80 mm` apart.
  - **Verified A2 Cantilever Stiffness**: At full `470 mm` overhang (`1.6 N` pen head), composite tip deflection is **`0.0107 mm`** (`< 0.030 mm` total including self-weight) and dynamic pen-touch deflection is **`0.0022 mm`**.
  - **Free-Standing Anti-Tip Stability**: Forward stabilizer toes on all 3 rear feet yield **`1.58×` tipping safety factor** at full `Y = 440 mm` A2 extension without clamps (plus integrated M5 rear desk-clamp/ballast slots).
- **100% Shared Electronics & Z-Toolhead Core**: Reuses the exact same `MKS DLC32 v2.1`, `2× TMC2209`, `2× NEMA 17`, `MG90S`, twin `6×80 mm` shafts + `LM6UU`, `z_slider_kinematic.stl`, `servo_lift_cam.stl`, `90°` & `55°/45°` magnetic pen collets, `14 mm` height jig, and CE `240V → 12V 5A` Polish power brick as v1!

| Top View — Single-Plane CoreXY | Central Twin-MGN12H Carriage | Cantilever Nose Z-Head & 55° Holder |
| :---: | :---: | :---: |
| ![Top View](images/axidraw_a2/axidraw_a2_top_corexy.png) | ![Carriage Detail](images/axidraw_a2/axidraw_a2_carriage_detail.png) | ![Z-Head](images/axidraw_a2/axidraw_a2_z_head.png) |

---

## 2. Bambu Lab A1 Printing (`0` Supports, `3` Balanced `.3mf` Plates)

Open [`A2_AxiDraw_CoreXY_Complete_A1_PETG.3mf`](../cad/axidraw_a2/bambu_a1/A2_AxiDraw_CoreXY_Complete_A1_PETG.3mf) directly in **Bambu Studio** (or standalone `Plate_1_A1_PETG.3mf`, `Plate_2_A1_PETG.3mf`, `Plate_3_A1_PETG.3mf`):

- **Printer**: Bambu Lab A1 (`0.4 mm` nozzle, Textured PEI Plate)
- **Filament**: Bambu PETG Basic (`682.2 g` real BambuStudio CLI total → fits comfortably on **1 single 1 kg spool**!)
- **Profile**: `0.20 mm Strength`, `4` wall loops, `25%` Gyroid infill, `5` top / `4` bottom layers, **Supports: OFF**.
- **22 physical instances** (`7` new AxiDraw A2 structural STLs + `9` shared toolhead/Z/case STLs):
  - **Plate 1** (`9` parts, `360.8 g`, `20h 00m`): `axidraw_x_carriage`, `axidraw_pedestal_left/right`, `axidraw_arm_rear_cap`, `4× axidraw_cable_clip`, `pen_clamp_thumbwheel`
  - **Plate 2** (`8` parts, `231.5 g`, `14h 14m`): `electronics_case_base/lid`, `axidraw_z_head`, `pen_height_jig`, `z_slider_kinematic`, `servo_lift_cam`, `2× paper_corner_guide`
  - **Plate 3** (`5` parts, `89.9 g`, `5h 22m`): `axidraw_center_foot`, `toolhead_pen_vertical`, `toolhead_pen_angled_45_60`, `2× paper_corner_guide`

![Bambu Lab A1 3-Plate Layout](images/axidraw_a2/axidraw_a2_bambu_plates.png)

---

## 3. Mechanical Assembly Walkthrough

1. **Rear `4040` Base Beam & `800 mm` `MGN12H` X-Rail**:
   - Press `20×3 mm` rubber feet into the recesses underneath `axidraw_pedestal_left`, `axidraw_pedestal_right`, and `axidraw_center_foot`.
   - Slide `axidraw_center_foot` to the center (`X = 0`) of the `900 mm` `4040 V-Slot` beam and clamp with `M5×10` bolts + hammer T-nuts.
   - Slide Left and Right pedestals onto the ends of the `4040` beam (beam bottoms flush inside end-stops!) and lock all `M5` bolts.
   - Bolt the `800 mm` `MGN12` X-rail (`2× MGN12H` blocks pre-loaded — keep orange shipping keepers until blocks are seated!) cleanly centered (`X = -400..+400`) along the **Top-Front V-slot** (`Y_local = -10 mm`) using `M3×8` screws + M3 V-Slot T-nuts every second hole (`50 mm` spacing).
   - Mount the **stationary `X-Min` KW11 switch** onto the inboard ear of `axidraw_pedestal_left`.

2. **Central Twin-MGN12H X-Carriage (`axidraw_x_carriage.stl`)**:
   - Press `4×` M5 hex nuts into the flush top-side nut traps and mount `4×` **GT2 Smooth Idlers** on the underside standoff bosses (`M5×25` bolts, `Z = 60.0 mm` belt centerline).
   - Mount the **moving `Y-Min` KW11 switch** on the forward left switch ear (`M2.5`).
   - Bolt the two `MGN12H` **Y-blocks** (inverted, flat side against carriage top deck!) at `80 mm` pitch (`8× M3×12` screws from underside).
   - Seat the Central X-Carriage cleanly onto the two `MGN12H` **X-blocks** (`104 mm` pitch) and tighten `8× M3×12` countersunk screws from top. Slide left-to-right across the entire `610 mm` stroke to confirm silky-smooth zero-binding travel.

3. **Sliding `640 mm` `2040` Upright Cantilever Y-Arm**:
   - Bolt the `600 mm` `MGN12` Y-rail centered (`20 mm` inset at both ends) along the **bottom `20 mm` V-slot** of the `640 mm` `2040` upright extrusion (`M3×8` + M3 T-nuts every `50 mm`).
   - Carefully slide the `MGN12` Y-rail into BOTH `MGN12H` Y-blocks on the Central X-Carriage (never pop the balls out of the blocks!).
   - Bolt `axidraw_z_head.stl` onto the front end (`2× M5×16` into tapped `2040` end holes) and `axidraw_arm_rear_cap.stl` (fitted with `2×` **GT2 20T Toothed Idlers** + `M5×35` double-shear bolts) onto the rear end (`2× M5×16`).

4. **Single-Plane Zero-Crossing AxiDraw CoreXY Belt Lacing (`Z = 60.0 mm`)**:
   - Bolt Motor A (`Left`) and Motor B (`Right`) upward into the rear pedestal cavities (`M3×8`) with `20T` drive pulleys aligned exactly at **`Z = 60.0 mm`** (lock grub screw on motor D-flat!).
   - Anchor one end of the single continuous `3.1 m` GT2 6 mm belt into the **Front-Left clamp** of `axidraw_z_head` (teeth facing INWARD toward the `2040` arm).
   - Route strictly horizontally on `Z = 60.0 mm`:
     `Front-Left Clamp → Left-Front Smooth Idler → around Motor A 20T Pulley → Left-Rear Smooth Idler → Rear-Left 20T Toothed Tail Idler → Rear-Right 20T Toothed Tail Idler → Right-Rear Smooth Idler → around Motor B 20T Pulley → Right-Front Smooth Idler → Front-Right Clamp`.
   - Pull out slack, lock both M3 front belt clamp tensioners, and use the Motor A/B `±2.5 mm` X-slots to match left & right X-span pluck frequency (`~80–90 Hz`, `Δ ≤ 3 Hz`).

5. **Shared Z-Lifter, Electronics & FluidNC Calibration**:
   - Assemble the shared twin `6×80 mm` shafts, `LM6UU` `z_slider_kinematic`, magnetic `90° / 55°` toolheads, and `MG90S` servo (leave yellow cam off until `G0 Z0`).
   - Follow [axidraw_a2_pinout_reference.md](../electronics/axidraw_a2_pinout_reference.md) to wire MKS DLC32 v2.1, set `Vref = 0.85 V`, and route the **`150 cm` JR servo extension** cleanly inside the top `2040` arm V-slot under `axidraw_cable_clip.stl` clips.
   - Flash FluidNC v3.x, upload [`fluidnc_config_axidraw_a2.yaml`](../firmware/axidraw_a2/fluidnc_config_axidraw_a2.yaml), index `servo_lift_cam` at `G0 Z0` (`2.0 mm` gravity-float deadband), and run the 4 A2 G-code verification plots in `firmware/axidraw_a2/gcode_tests/`!

---

## 4. Alternative Controller: Arduino Uno R3 + Moduł Shield CNC V3 (`64.00 PLN` Kit)

You can toggle directly between **MKS DLC32 v2.1 (Wi-Fi FluidNC)** and **Arduino Uno R3 + Moduł Shield CNC V3 (`Arduino Uno Sterownik 3D`)** on both `axidraw-a2.html` and `axidraw-a2-instructions.html`:

![Arduino Uno + CNC Shield v3 Ventilated Case](images/axidraw_a2/axidraw_a2_arduino_case.png)

- **BOM (`765.40 PLN` consumed — `15 PLN` cheaper than DLC32)**: [BOM_Arduino_CNC_v3_Poland.md](../bom/axidraw_a2/BOM_Arduino_CNC_v3_Poland.md) / [bom_arduino_cnc_v3.csv](../bom/axidraw_a2/bom_arduino_cnc_v3.csv) (replaces `AX-10` with `ARD-01` Uno R3 + `ARD-02` Moduł Shield CNC V3 + `ARD-03` MP1584EN 12V→5V Buck + `ARD-04` DC Barrel Adapter + Dupont leads).
- **Bambu Lab A1 `.3mf` Pack**: [`A2_AxiDraw_Arduino_Complete_A1_PETG.3mf`](../cad/axidraw_a2/bambu_a1/A2_AxiDraw_Arduino_Complete_A1_PETG.3mf) (`699.2 g` PETG across 3 plates) or standalone [`Plate_Arduino_CNC_Case_A1_PETG.3mf`](../cad/axidraw_a2/bambu_a1/Plate_Arduino_CNC_Case_A1_PETG.3mf) (`axidraw_arduino_case_base.stl` + `axidraw_arduino_case_lid.stl`).
- **Wiring & Firmware**: [wiring_schematic_arduino_cnc_v3.svg](../electronics/wiring_schematic_arduino_cnc_v3.svg), [arduino_cnc_v3_pinout_reference.md](../electronics/arduino_cnc_v3_pinout_reference.md), [config_corexy_servo.h](../firmware/axidraw_a2/arduino_cnc_shield_v3/config_corexy_servo.h), and [grbl_settings_axidraw_a2.gcode](../firmware/axidraw_a2/arduino_cnc_shield_v3/grbl_settings_axidraw_a2.gcode).

