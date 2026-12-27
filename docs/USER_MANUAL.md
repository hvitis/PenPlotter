# A1-Plot CoreXY — Complete Build & Operator's Manual

> **Proof-of-Concept Revision 1.0** — Precision DIY 2-Axis CoreXY + Decoupled Gravity-Float Z-Lifter Surface Pen Plotter designed specifically for the **Bambu Lab A1 (`256 × 256 × 256 mm`)**, **230–240V Polish Grid**, and **GRBL / FluidNC** G-code.

![A1-Plot CoreXY A3 Proof-of-Concept Assembly](images/poc_assembly_a3_iso.png)

---

## Table of Contents

1. [Architecture, Immutable Core Boundary & Safety](#1-architecture-immutable-core-boundary--safety)
2. [Sourcing Guide (Poland)](#2-sourcing-guide-poland)
3. [Printing on Bambu Lab A1 (2 Tightly Packed `.3mf` Plates)](#3-printing-on-bambu-lab-a1-2-tightly-packed-3mf-plates)
4. [Step-by-Step Mechanical Assembly](#4-step-by-step-mechanical-assembly)
5. [Electronics Wiring & TMC2209 Calibration](#5-electronics-wiring--tmc2209-calibration)
6. [Flashing FluidNC GRBL & First Homing Test](#6-flashing-fluidnc-grbl--first-homing-test)
7. [Plotting Software Pipeline & Pen Datum Jig](#7-plotting-software-pipeline--pen-datum-jig)
8. [Calibration & Troubleshooting Matrix](#8-calibration-troubleshooting-matrix)
9. [v2 Upgrade Handbook (Angled Pens, Multi-Pen M6 Dock & A2 Expansion)](#9-v2-upgrade-handbook-angled-pens-multi-pen-m6-dock--a2-expansion)

---

## 1. Architecture, Immutable Core Boundary & Safety

This design enforces a strict separation between **unchanging bought hardware** and **rapidly iteratable 3D-printed modules**:

- **Unchanging Bought Core (`CORE_UNCHANGING` — ~617.50 PLN retail)**
  - Frame: `3 × 600 mm` + `2 × 500 mm` **2020 V-Slot** aluminum extrusions (`14 mm` clear paper pass-through slot under the elevated front tie-bar so oversized posters slide flat underneath!).
  - Motion: `9 × POM V-wheels` (`625ZZ` bearings + `3 ×` eccentric spacers), `2 × NEMA 17 17HS4401`, stacked orthogonal dual-plane **CoreXY** (`Belt A` at `Z = 62 mm`, `Belt B` at `Z = 70 mm` — `2.0 mm` vertical air gap, zero crossings, `3.0 mm` above the `600 mm` X-bridge!).
  - Z-Lifter: Stationary **MG90S metal-gear micro servo** + twin fixed `6 × 80 mm` hardened steel shafts + `2 × LM6UU` bearings.
  - Controller & Power: **MKS DLC32 v2.1 (ESP32 FluidNC GRBL)** + `2 × TMC2209` (leaving the **3rd `Z` driver socket empty** for future v3 rotary/turret expansion), powered by a sealed CE **230–240V AC → 12V 5A DC brick**.
- **Iteratable 3D-Printed Parts (`PRINTED_BAMBU_A1` — `653.4 g` real BambuStudio slice)**
  - You can freely refine and reprint the **involute Z-lift cam** (`servo_lift_cam.stl`), **kinematic V-dovetail pen holders**, **angled calligraphy cradles**, **passive magnetic pen dock slots**, or **electronics lid** without replacing a single bought screw, pulley, extrusion, or board.

![Top Orthographic View — Orthogonal Stacked CoreXY Belts](images/poc_assembly_top_corexy.png)

> [!CAUTION]
> **240V AC Polish Grid Safety**
> Never build with an open-frame metal LED supply exposing `230–240V AC` screw terminals. Use **only** a sealed CE-certified `100–240V AC 50 Hz (CEE 7/16 Europlug) → 12V DC 5A (60W)` desktop adapter (`5.5 × 2.1 mm`, **center-positive**). All wiring you construct operates at safe Extra-Low Voltage (`≤ 12V DC`). Always unplug the `12V` barrel connector before inserting/removing `TMC2209` drivers or motor cables.

---

## 2. Sourcing Guide (Poland)

Open the itemized shopping list in [BOM_Poland.md](../bom/BOM_Poland.md) or import [bom.csv](../bom/bom.csv) into a spreadsheet.

- **Aluminum Cut Order (`V-Slot Polska`)**: Order `3 × 600 mm` + `2 × 500 mm` silver anodized **2020 V-Slot** cuts together and add the comment: *"Proszę o cięcie prostopadłe pod kątem 90° z dokładnością ±0.2 mm."*
- **Belt Pre-Sizing Tip**: Buy the specified **`8 m` continuous GT2 6 mm fiberglass belt roll** right away — it covers both the v1 **A3 (`600 × 500 mm`)** build and a future **A2 (`600 × 800 mm`)** upgrade without buying belt twice.
- **Tools Needed**: Hex keys (`M2.5 / M3 / M5` + `2 mm` for pulley grub screws), `10 mm` open wrench (for eccentric spacers), digital vernier calipers, multimeter (Vref & coil pairs), sharp utility knife / flush cutters, blue threadlocker (`Loctite 243` optional on pulley grub screws).

---

## 3. Printing on Bambu Lab A1 (2 Tightly Packed `.3mf` Plates)

Every STL in [`cad/stl/`](../cad/stl/) is pre-oriented flat on `Z = 0`, verified **watertight 2-manifold**, and tightly packed using MaxRects 2D packing (`4.0 mm` spacing, 90° Z-rotations allowed) onto **2 zero-support Bambu Studio `.3mf` plates**.

![Bambu Lab A1 Pre-Arranged 256 x 256 mm Build Plates](images/bambu_a1_print_plates.png)

### Recommended Bambu Studio Settings

| Parameter | Recommended Value | Why |
| --- | --- | --- |
| **Filament** | **Bambu PETG Basic** (recommended) or stiff PLA+ | PETG resists motor heat (~45 °C) and screw creep on clamp collars |
| **Nozzle / Layer Height** | `0.4 mm` nozzle / **`0.20 mm` Strength** | Crisp M3/M5 bore roundness with stock A1 speeds (`inner 300 / infill 270 mm/s`) |
| **Wall Loops / Infill** | **`4` wall loops**, **`25%` Gyroid** infill | Maximum rigidity around V-wheel eccentric bores & rail clamps |
| **Top / Bottom Shells** | `5` top / `4` bottom layers | Flat bearing seats on carriage plates |
| **Supports / Brim** | **OFF** (`None`) / **Auto-brim** off (outer brim optional on `servo_lift_cam`) | Every overhang is ≤ 45° or bridged clevis |
| **Build Plate** | Textured PEI (`70 °C` PETG / `60 °C` PLA+) | Excellent first-layer adhesion, zero warping |
| **Hole Compensation** | `X-Y hole compensation = +0.05 mm` (only if your PETG prints tight) | Test `LM6UU` and `6 mm` magnet fit on one small part first |

### Plate-by-Plate Summary (`653.4 g` PETG, `21` instances — fits in one 1 kg spool)

- **Complete 2-Plate Project**: [`A1_Plot_CoreXY_Complete_A1_PETG.3mf`](../cad/bambu_a1/A1_Plot_CoreXY_Complete_A1_PETG.3mf) (`426.8 KB`, embeds bed preview PNGs & Bambu A1 PETG Strength profile)
- **Plate 1 — [`Plate_1_A1_PETG.3mf`](../cad/bambu_a1/Plate_1_A1_PETG.3mf)** (`9` parts, `72.3%` area, **`320.95 g`**, **`19h 22m 0s`**, ref STL [`plate_1_tight.stl`](../cad/stl/plate_1_tight.stl)):
  `electronics_case_base.stl`, `electronics_case_lid.stl`, `y_carriage_left.stl`, `y_carriage_right.stl`, `corner_idler_left.stl`, `toolhead_pen_angled_45_60.stl`, `v2_pen_collar_puck.stl`, `servo_lift_cam.stl`, `pen_clamp_thumbwheel.stl`
- **Plate 2 — [`Plate_2_A1_PETG.3mf`](../cad/bambu_a1/Plate_2_A1_PETG.3mf)** (`12` parts, `55.8%` area, **`332.41 g`**, **`20h 18m 48s`**, ref STL [`plate_2_tight.stl`](../cad/stl/plate_2_tight.stl)):
  `corner_motor_left.stl`, `corner_motor_right.stl`, `corner_idler_right.stl`, `x_carriage.stl`, `pen_height_jig.stl`, `4 × paper_corner_guide.stl`, `z_slider_kinematic.stl`, `v2_pen_dock_slot_poc.stl`, `toolhead_pen_vertical.stl`

> All 18 individual part STLs live inside [`cad/stl/`](../cad/stl/) if you ever want to tweak and reprint a single iteratable part such as `servo_lift_cam.stl`. Use `python3 cad/pack_bambu_3mf.py` to repack and re-verify with the BambuStudio CLI.

---

## 4. Step-by-Step Mechanical Assembly

### Step 4.1 — Square the 2020 V-Slot Perimeter Frame
1. Stick the self-adhesive `20 × 3 mm` anti-slip rubber pads into the `2 mm` recessed pockets underneath all four corner mounts (`corner_motor_*` and `corner_idler_*`).
2. Pre-load `M5` hammer T-nuts and loosely slide the **two `500 mm` Y-rails** and **two `600 mm` Front/Rear tie-bars** into the four corner sockets (`Z_center = 24 mm`, leaving a **`14.0 mm` clear paper slot** under the front `600 mm` bar!).
3. Place the frame on a flat table. Measure both inner diagonals corner-to-corner with a tape measure or metal rule. Nudge the rails gently until **`|D1 − D2| < 0.5 mm`**, then tighten all corner `M5` bolts evenly.
4. Mount the **two `KW11` homing microswitches** onto the rear-left (`X-Min`) and corner (`Y-Min`) bosses using `M2.5` screws (wire `COM` and `NC` terminals).

### Step 4.2 — Assemble Y-Carriages, 600 mm X-Bridge & Eccentric Preload
1. On both `y_carriage_left` and `y_carriage_right`:
   - Install `2 ×` outer **POM V-wheels** with `M5×25 mm` bolts + `6 mm` solid aluminum spacers.
   - Install `1 ×` inner **POM V-wheel** with `M5×25 mm` bolt + `6 mm` **eccentric spacer** (`7.14 mm` hex OD seated inside the `7.20 mm` eccentric bore).
   - Install the stacked turning `GT2` idlers on the inner posts (`M5×35/40 mm` + captive `M5` hex nut). Use toothed `20T` idlers where belt teeth contact the roller and smooth idlers where the flat back contacts the roller.
2. Slide each Y-carriage onto its `500 mm` Y-rail **from the open end before tightening the final corner**, then clamp the `600 mm` **moving X-bridge** into both carriage saddles (`Z_center = 46 mm`, `2.0 mm` above Y-rail tops).
3. Rotate each eccentric spacer slowly with a `10 mm` wrench until the carriage glides smoothly with **zero side-to-side wobble** and **minimal drag** (you should barely be able to spin a wheel in place with two fingers).

### Step 4.3 — Install NEMA 17 Motors, Pulleys & Dual-Plane CoreXY Belts
1. Press-fit the **two `NEMA 17` motors** into `corner_motor_left` (Motor A) and `corner_motor_right` (Motor B) using `4 × M3×8 mm` bolts each.
2. Slide `GT2 20T` drive pulleys onto the shafts (tighten **one grub screw squarely onto the D-flat**!):
   - **Left Motor A pulley**: centered at **`Z = 62.0 mm`** (lower belt plane).
   - **Right Motor B pulley**: centered at **`Z = 70.0 mm`** (upper belt plane, `2.0 mm` clear gap above Belt A!).
3. Install stacked dual-plane idlers in both front idler towers (`M5×40 mm` + captive nut).
4. Route **Belt A (Blue — `Z = 62 mm`)** and **Belt B (Violet — `Z = 70 mm`)** following the top-view diagram above:
   - Loop from Left Motor A outer tangent → Left Front Idler → Left Y-carriage front turning idler → across X-bridge to **X-carriage left clamp** → continue from **X-carriage right clamp** → Right Y-carriage front turning idler → back to Right Rear Idler → across rear rail to Motor A inner tangent.
   - Mirror identically for **Belt B** starting at Right Motor B (`Z = 70 mm`).
5. **Equalize Belt Tension (Critical for CoreXY Squareness!)**: Tension both belts using the `M3` belt tensioner screws on `x_carriage`. Pluck the longest open span beside each Y-rail with your finger and match both sides to the **same musical pitch (`~80–90 Hz`)** using any free smartphone guitar-tuner app.

### Step 4.4 — Assemble the X-Carriage, Fixed 6 mm Shafts & Gravity-Float Z-Slide

![Toolhead Close-Up — Fixed 6 mm Shafts, MG90S Involute Cam & Kinematic V-Prism Collet](images/poc_toolhead_z_lifter.png)

1. Attach `3 × POM V-wheels` to `x_carriage.stl` (2 top fixed, 1 bottom eccentric) and slide onto the `600 mm` X-bridge.
2. Press `2 × LM6UU` linear bearings into `z_slider_kinematic.stl` (secure with a thin zip-tie in the side relief groove if desired).
3. Slide both `6 × 80 mm` hardened steel shafts through the top clamp, through the `LM6UU` bearings on `z_slider_kinematic`, and into the bottom clamp on `x_carriage`. Verify the slider falls freely under its own weight with zero binding before tightening the `M3` pinch-clamp screws.
4. Glue **`2 × 6×3 mm` neodymium magnets** into the female dovetail pockets of `z_slider_kinematic` (check polarity carefully!) and matching opposite-polarity magnets into `toolhead_pen_vertical` and `toolhead_pen_angled_45_60`.
5. Mount the **MG90S servo** into the `+X` pocket using `M2.5` screws. **Wait to screw on `servo_lift_cam.stl` until Step 6** so the servo is centered electrically first!

### Step 4.5 — Mount the Electronics Case
1. Drop `MKS DLC32 v2.1` onto the `4 ×` standoffs (`102 × 82 mm` M3 pattern) inside `electronics_case_base.stl`.
2. Bolt the case to the **rear `600 mm` 2020 rail** via its two rear ears (`M5×10 mm` + hammer T-nuts). Leave the ventilated lid off until `Vref` and homing are tested.

---

## 5. Electronics Wiring & TMC2209 Calibration

Full-resolution schematic: [`electronics/wiring_schematic.svg`](../electronics/wiring_schematic.svg) · Complete pin & jumper table: [`electronics/pinout_reference.md`](../electronics/pinout_reference.md)

![A1-Plot CoreXY Electrical Wiring Schematic](../electronics/wiring_schematic.svg)

1. Set **`MS1 = ON, MS2 = ON, MS3 = OFF`** jumpers under both `X` and `Y` driver sockets (`1/16` microstepping → **`80.000 steps/mm`**).
2. Insert **`2 × TMC2209`** modules (stick heatsinks on top; verify `EN` pin matches board silkscreen!). Leave the **`Z` driver socket empty** (reserved for v3!).
3. Plug in the **`12V 5A` AC/DC brick** (motors unplugged) and adjust both `TMC2209` trim pots to **`Vref = 0.85 V DC`** (`~0.95 A RMS`, cool desktop torque).
4. **Unplug `12V`**, then connect Motor A → `J-X`, Motor B → `J-Y`, X-limit → `X-` (`GPIO36`), Y-limit → `Y-` (`GPIO35`), and MG90S servo → `Probe/Servo` (`Orange = GPIO22`, `Red = +5V`, `Brown = GND`).

---

## 6. Flashing FluidNC GRBL & First Homing Test

1. Connect the `MKS DLC32 v2.1` to your PC/Mac via USB cable (use Chrome/Edge).
2. Open the official browser flasher at **`https://install.fluidnc.com`**, select **ESP32 → FluidNC v3.x (Wi-Fi)**, and click **Install**.
3. Open the FluidNC WebUI (via Serial terminal or its Wi-Fi AP `FluidNC` / password `12345678`) and upload [`firmware/fluidnc_config_a3.yaml`](../firmware/fluidnc_config_a3.yaml) as **`config.yaml`**. Restart the board (`$Bye` or power cycle).
4. **Zero the MG90S Servo Cam**:
   - Send `G0 Z0` in the console. The servo moves to its `1000 µs` pen-down pulse.
   - Slide `servo_lift_cam.stl` onto the spline horn so the **flat low deadband lobe sits ~`2.0 mm` clear beneath the Z-slider follower pin**. Fasten with the center `M2.5` horn screw.
   - Now send `G0 Z10`: the cam smoothly lifts the Z-slider **`+10–12 mm`** off the paper!
5. **Verify CoreXY Direction Matrix (Before `$H`!)**: Jog `+X 10` and `+Y 10` by hand in the center:
   - Diagonal instead of straight X/Y? **Swap Motor A and Motor B connectors** (or flip one motor `direction_pin` `:high` ↔ `:low`).
   - Moves opposite direction? Flip **both** Motor A and Motor B `direction_pin` polarity, or swap `J-X` / `J-Y`.
6. Run [`firmware/gcode_tests/01_homing_and_z_servo_sweep.gcode`](../firmware/gcode_tests/01_homing_and_z_servo_sweep.gcode) **with NO pen inserted** to verify homing, soft limits (`440 × 320 mm`), and Z-cam lift.

---

## 7. Plotting Software Pipeline & Pen Datum Jig

### Setting Consistent Pen Height (5 Seconds)
Place [`pen_height_jig.stl`](../cad/stl/pen_height_jig.stl) flat on the desk, snap your pen collar / vertical collet over the `14.0 mm` datum shoulders, push the pen tip gently down into the center target dimple, and tighten the `M3` thumbwheel. Every pen now starts at an **identical `14.0 mm` stick-out**!

### Converting Any SVG Artwork to GRBL G-Code (`vpype-gcode`)
1. Prepare vector paths in **Inkscape** (`420 × 297 mm` A3 canvas, convert strokes/text via *Object to Path*).
2. Optimize path travel order & export GRBL G-code using `vpype` + `vpype-gcode`:
   ```bash
   vpype read artwork.svg \
     linemerge --tolerance 0.1mm \
     linesort \
     reloop \
     gwrite --profile fluidnc_plotter output.gcode
   ```
   Use pen-up **`G0 Z10.000`** and pen-down **`G1 Z0.000 F1500`** (`F2400–3600` XY draw feed).
3. Stream `output.gcode` via **Universal Gcode Sender (UGS)**, **LightBurn** (GRBL profile), or directly upload to the **FluidNC WebUI** SD card.

---

## 8. Calibration & Troubleshooting Matrix

Start with [`02_calibration_square_100mm.gcode`](../firmware/gcode_tests/02_calibration_square_100mm.gcode) (measure outer square = `100.00 mm`, diagonals = `141.42 mm`, circle = `50.00 mm`), then [`03_precision_repeatability_target.gcode`](../firmware/gcode_tests/03_precision_repeatability_target.gcode) (double-traced concentric circles & `0.5 mm` hatch), and finally [`04_poc_a3_showcase_plot.gcode`](../firmware/gcode_tests/04_poc_a3_showcase_plot.gcode).

| Symptom | Root Cause | Fix |
| --- | --- | --- |
| **Square plots as parallelogram (unequal diagonals)** | Unequal Belt A vs Belt B tension, or frame out of square | Re-pluck belts to equal Hz pitch; check frame corner diagonals (`< 0.5 mm`) |
| **Circles look slightly oval / flat edges** | Loose eccentric V-wheel or loose `GT2 20T` pulley grub screw | Tighten eccentric nut until zero wobble; re-seat grub screw on motor D-flat |
| **Double-traced circle doesn't overlap exactly** | Belt slack or `Z`-slider play in `LM6UU` | Tension belts slightly; add zip-tie around `LM6UU` pinch slit |
| **Pen nib skips/bounces on fast pen-down drops** | Servo drop too fast or cam hits follower pin | Lower Z plunge feed to `F1200`; re-index `servo_lift_cam` for `2 mm` gravity deadband |
| **Steppers get hot (> 60 °C) or skip steps** | `TMC2209 Vref` too high or too low | Re-measure `Vref` = **`0.85 V DC`** (`~0.95 A RMS`) |
| **Oversized line width on thick markers** | Pen pressed too hard by heavy elastic band | Remove elastic preload band; pure gravity float gives crispest strokes |

---

## 9. v2 Upgrade Handbook (Angled Pens, Multi-Pen M6 Dock & A2 Expansion)

![v2 Expansion Preview — A2 (420 x 594 mm) + Passive 4-Pen Magnetic Dock + 55° Calligraphy Toolhead](images/poc_v2_a2_multipen_upgrade.png)

**Zero core motors, electronics, pulleys, wheels, X-bridge, or corner brackets are replaced for any v2 upgrade!**

### A. Different Pen Diameters (`6–20 mm`) & Angles (`45° / 55° / 90°`)
- **Vertical V-Prism (`toolhead_pen_vertical.stl`)**: The 90° V-groove automatically centers any cylindrical pen from a `6 mm` fineliner up to a `20 mm` Posca marker along `X = 0.000`. Use [`pen_clamp_thumbwheel.stl`](../cad/stl/pen_clamp_thumbwheel.stl) for tool-free swaps.
- **Angled Calligraphy / Brush Adapter (`toolhead_pen_angled_45_60.stl`)**: Snaps directly onto the same magnetic V-dovetail. Rotate the marker using the engraved **15° azimuth detent ticks** around the collar to align flat chisel nibs or brush tips.

### B. Passive Multi-Pen Automatic Color Switching (`M6` Dock)
1. Print `3 ×` additional [`v2_pen_dock_slot_poc.stl`](../cad/stl/v2_pen_dock_slot_poc.stl) and `3 ×` [`v2_pen_collar_puck.stl`](../cad/stl/v2_pen_collar_puck.stl) (you already printed Slot #1 on Plate 2!).
2. Glue `6 × 3 mm` neodymium magnets into each dock fork and collar puck, bolt them along the **elevated front `600 mm` 2020 rail** (`70 mm` spacing, e.g., `X = 115, 185, 255, 325 mm`).
3. Calibrate every pen barrel to **`14.0 mm` stick-out** using `pen_height_jig.stl`.
4. Use the pre-written `macro0..macro3` templates inside [`fluidnc_config_a3.yaml`](../firmware/fluidnc_config_a3.yaml) to park the current pen and pick the next pen using pure XY/Z moves (zero extra servos or motors!).

### C. Expanding from A3 (`420 × 297 mm`) to A2 (`420 × 594 mm`)
Because A3 Landscape and A2 Portrait share the exact **`420 mm`** width:
1. Order `2 × 800 mm` `2020 V-Slot` cuts (`UP-01`, **~50 PLN** total).
2. Unbolt the four corner blocks from the two `500 mm` Y-rails and swap in the `800 mm` rails. Re-square diagonals.
3. Re-lace your existing **`8 m` GT2 belt** (already sized long enough for A2 in the v1 BOM!).
4. Upload [`firmware/fluidnc_config_a2_upgrade.yaml`](../firmware/fluidnc_config_a2_upgrade.yaml) (`y.max_travel_mm: 620.0`). Done!
