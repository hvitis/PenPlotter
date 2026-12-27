# A1-Plot CoreXY

Precision DIY **2-Axis CoreXY + Decoupled Gravity-Float Z-Lifter** surface pen plotter designed to print support-free on a **Bambu Lab A1 (`256 × 256 × 256 mm`)**, powered safely from the **230–240V Polish mains grid** via a sealed `12V 5A` AC/DC brick, speaking standard **GRBL 1.1 G-code (FluidNC)**.

Built around an **Immutable Core Hardware / Iteratable Printed Modules** architecture: every bought motor, rail, wheel, pulley, board, and power brick stays 100% unchanged as you iterate 3D-printed cams, angled calligraphy holders, passive multi-pen `M6` docks, or expand from **A3** to **A2**.

![A1-Plot CoreXY Proof-of-Concept Assembly](docs/images/poc_assembly_a3_iso.png)

---

## Key Specifications

| Specification | v1 Proof-of-Concept (A3) | v2 Upgrade Path (A2) |
| --- | --- | --- |
| **External Footprint** | `600 × 540 mm` (sits flat on surface) | `600 × 840 mm` (swap 2× Y-rails only) |
| **Usable Plot Travel** | **`440 × 320 mm`** (A3 `420×297` + dock strip) | **`440 × 620 mm`** (A2 `420×594` + dock strip) |
| **Under-Frame Paper Slot** | `14.0 mm` clear gap under front `600 mm` bar | `14.0 mm` clear gap under front `600 mm` bar |
| **Step Resolution** | **`0.0125 mm/step`** (`80.000 steps/mm`, `1/16` TMC2209) | Same |
| **Kinematics & Belt Layout** | Stacked orthogonal CoreXY (`Z=62 / Z=70 mm`, `2 mm` gap) | Same (`8 m` belt already in v1 BOM) |
| **Pen Lifter (Z-Axis)** | MG90S metal-gear servo + involute cam + `2 × 6 mm` shafts / `LM6UU` | Same |
| **Toolhead Interface** | Kinematic magnetic 60° V-dovetail (`6–20 mm` pens, `45°/55°/90°`) | + 4-pen passive front-rail `M6` dock |
| **Controller & Firmware** | **MKS DLC32 v2.1 (ESP32)** running **FluidNC (GRBL 1.1)** | Spare `Z` driver socket free for v3 rotary axis |
| **Power Supply (Poland)** | Sealed CE `230–240V AC → 12V 5A (60W)` Europlug brick | Same |
| **Bambu Lab A1 Print Load** | **3 Plates, ~580 g PETG, ~8.5 h, 0 supports** | +3 dock slots & pucks |
| **Estimated Cost (Poland)** | **649.40 PLN** consumed (`672.50 PLN` w/ 1 kg spool) | **+70.80 PLN** (`2× 800 mm` rails + magnets) |

---

## Repository Layout

```text
.
├── .gitignore
├── README.md
├── bom/
│   ├── BOM_Poland.md                 # Itemized Polish sourcing guide (V-Slot PL / Botland / Allegro)
│   └── bom.csv                       # Machine-readable BOM with lifecycle tags
├── cad/
│   ├── params.scad                   # Master engineering constants & tolerances
│   ├── vitamins.scad                 # Non-printed hardware visualization models
│   ├── assembly.scad                 # Full A3 & A2_V2 parametric assembly scene
│   ├── print_plates_bambu_a1.scad    # 3 pre-arranged 256×256 mm A1 build plates
│   ├── build_cad.sh                  # OpenSCAD Manifold STL + PNG build pipeline
│   ├── parts/                        # 12 modular OpenSCAD part files (18 STLs)
│   └── stl/                          # Verified watertight STLs + 3 plate STLs
├── docs/
│   ├── USER_MANUAL.md                # Full illustrated build, wiring, tuning & v2 upgrade guide
│   └── images/                       # Multi-angle OpenSCAD assembly & bed renders
├── electronics/
│   ├── wiring_schematic.svg          # Color-coded 240V→12V MKS DLC32 wiring schematic
│   └── pinout_reference.md           # I2SO/GPIO pin map, TMC2209 jumpers & Vref formula
├── firmware/
│   ├── fluidnc_config_a3.yaml        # Production FluidNC GRBL config (A3 + rc_servo + M6 templates)
│   ├── fluidnc_config_a2_upgrade.yaml# Drop-in A2 expansion config (620 mm Y travel)
│   └── gcode_tests/                  # 4 GRBL verification & calibration plots
└── tests/
    └── verify_poc.py                 # Automated STL manifold, deflection, kinematics & link verifier
```

---

## Quickstart

1. **Read the Manual**: Start with [docs/USER_MANUAL.md](docs/USER_MANUAL.md) for the full build, squaring, wiring, and calibration walkthrough.
2. **Order Parts (Poland)**: Follow [bom/BOM_Poland.md](bom/BOM_Poland.md) (`CORE_UNCHANGING` parts = `617.50 PLN` retail).
3. **Slice & Print on Bambu Lab A1**: Drop [`plate_1_structural.stl`](cad/stl/plate_1_structural.stl), [`plate_2_motion_and_tools.stl`](cad/stl/plate_2_motion_and_tools.stl), and [`plate_3_electronics_case.stl`](cad/stl/plate_3_electronics_case.stl) directly into **Bambu Studio** (PETG, `0.20 mm`, 4 walls, 25% gyroid, 0 supports).
4. **Rebuild CAD & Run Automated POC Verification**:
   ```bash
   bash cad/build_cad.sh
   python3 tests/verify_poc.py
   ```
5. **Convert to a Git Repository** (when ready):
   ```bash
   git init && git add . && git commit -m "Initial A1-Plot CoreXY v1 POC release"
   ```

---

## GitHub Pages Static Site

This repository doubles as a zero-build static website ready for **GitHub Pages**:

- **[index.html](index.html)** — All-in-one overview page with an interactive 3D orbitable CAD preview, OpenSCAD render gallery, specs, searchable/tickable **18-STL** & **25-item Polish BOM** tables, embedded wiring schematic, and tabbed FluidNC/G-code viewer.
- **[instructions.html](instructions.html)** — Interactive 12-page step-by-step carousel guide with Left/Right arrows (keyboard & touch swipe supported), live squaring / belt-Hz / TMC2209 Vref / steps-per-mm calculators, per-step builder notes, and **`localStorage` persistence** shared seamlessly with `index.html`.

To publish on GitHub Pages: push to a public GitHub repo, open **Settings → Pages → Deploy from a branch**, and select **`main` / `(root)`** (the included `.nojekyll` disables Jekyll processing). To preview locally: `python3 -m http.server 8000`.

---

## Proof-of-Concept Visuals

| Toolhead & Z-Lifter Close-Up | v2 A2 + 4-Pen Dock Preview | Bambu Lab A1 Build Plates |
| :---: | :---: | :---: |
| ![Toolhead](docs/images/poc_toolhead_z_lifter.png) | ![A2 v2 Upgrade](docs/images/poc_v2_a2_multipen_upgrade.png) | ![A1 Plates](docs/images/bambu_a1_print_plates.png) |
