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
| **Bambu Lab A1 Print Load** | **2 Tight `.3mf` Plates (`653.4 g` PETG, `21` parts, `0` supports)** | +3 dock slots & pucks |
| **Estimated Cost (Poland)** | **653.25 PLN** consumed (`672.50 PLN` w/ 1 kg spool) | **+70.80 PLN** (`2× 800 mm` rails + magnets) |

---

## Repository Layout

```text
.
├── .github/workflows/pages.yml     # Automated GitHub Pages build, verify & deploy workflow
├── .gitignore
├── .nojekyll
├── package.json                    # Convenience npm scripts (build, serve, verify, pack:3mf)
├── serve.sh                        # One-command local build + static preview server
├── README.md
├── index.html                      # White architectural single-page overview (EN | PL)
├── instructions.html               # 12-step interactive carousel w/ slow 3D animations (EN | PL)
├── assets/
│   ├── styles.css                  # White construction/architectural theme + blue accents
│   ├── plotter-data.js             # Generated bilingual (EN/PL) site data bundle
│   ├── step-animations.js          # Hero 3D, .3mf bed preview & slow 3D step animators
│   └── app.js                      # Carousel, PL/EN switcher, calculators & localStorage state
├── scripts/
│   ├── build_site.py               # Builds plotter-data.js & clean _site/ bundle
│   └── serve.py                    # Local HTTP server with .3mf/.stl/.yaml/.gcode MIME types
├── bom/
│   ├── BOM_Poland.md                 # Itemized Polish sourcing guide (V-Slot PL / Botland / Allegro)
│   └── bom.csv                       # Machine-readable BOM with lifecycle tags
├── cad/
│   ├── params.scad                   # Master engineering constants & tolerances
│   ├── vitamins.scad                 # Non-printed hardware visualization models
│   ├── assembly.scad                 # Full A3 & A2_V2 parametric assembly scene
│   ├── print_plates_bambu_a1.scad    # 2 tightly packed 256×256 mm A1 build plates
│   ├── pack_bambu_3mf.py             # MaxRects 2D packer generating Bambu Lab A1 .3mf projects
│   ├── build_cad.sh                  # OpenSCAD Manifold STL + PNG build pipeline
│   ├── bambu_a1/                     # Complete master + Plate 1 & Plate 2 .3mf files + manifest
│   ├── parts/                        # 12 modular OpenSCAD part files (18 STLs)
│   └── stl/                          # 18 watertight STLs + 2 tight plate STLs (20 total)
├── docs/
│   ├── USER_MANUAL.md                # Full illustrated build, wiring, tuning & v2 upgrade guide
│   └── images/                       # Multi-angle OpenSCAD assembly & .3mf plate renders
├── electronics/
│   ├── wiring_schematic.svg          # Color-coded 240V→12V MKS DLC32 wiring schematic
│   └── pinout_reference.md           # Pin map, TMC2209 jumpers & full 23-conductor wire schedule
├── firmware/
│   ├── fluidnc_config_a3.yaml        # Production FluidNC GRBL config (A3 + rc_servo + M6 templates)
│   ├── fluidnc_config_a2_upgrade.yaml# Drop-in A2 expansion config (620 mm Y travel)
│   └── gcode_tests/                  # 4 GRBL verification & calibration plots
└── tests/
    └── verify_poc.py                 # Automated STL, .3mf, kinematics, site & link verifier
```

---

## Quickstart

1. **Read the Manual**: Start with [docs/USER_MANUAL.md](docs/USER_MANUAL.md) for the full build, squaring, wiring, and calibration walkthrough.
2. **Order Parts (Poland)**: Follow [bom/BOM_Poland.md](bom/BOM_Poland.md) (`CORE_UNCHANGING` parts = `617.50 PLN` retail).
3. **Slice & Print on Bambu Lab A1**: Open [`A1_Plot_CoreXY_Complete_A1_PETG.3mf`](cad/bambu_a1/A1_Plot_CoreXY_Complete_A1_PETG.3mf) (both plates pre-packed) — or the standalone [`Plate_1_A1_PETG.3mf`](cad/bambu_a1/Plate_1_A1_PETG.3mf) (`320.95 g`, `19h 22m`) and [`Plate_2_A1_PETG.3mf`](cad/bambu_a1/Plate_2_A1_PETG.3mf) (`332.41 g`, `20h 19m`) — directly in **Bambu Studio** (Bambu PETG Basic, `0.20 mm` Strength, 4 walls, 25% gyroid, 0 supports). Reference STLs: [`plate_1_tight.stl`](cad/stl/plate_1_tight.stl) & [`plate_2_tight.stl`](cad/stl/plate_2_tight.stl).
4. **Rebuild Static Site, CAD & Run Automated POC Verification**:
   ```bash
   python3 scripts/build_site.py
   python3 tests/verify_poc.py
   # Optional CAD rebuild / re-pack:
   bash cad/build_cad.sh
   python3 cad/pack_bambu_3mf.py
   ```
5. **Convert to a Git Repository** (when ready):
   ```bash
   git init && git add . && git commit -m "Initial A1-Plot CoreXY v1 POC release"
   ```

---

## GitHub Pages Static Site (Build & Serve)

This repository includes a clean white architectural/construction static site with blueprint blue accents, **full English & simple Polish (`PL | EN`)**, and zero runtime network dependencies:

- **[index.html](index.html)** — Single-page overview with an interactive 3D drafting preview (`A3↔A2`, `90°↔55°`), OpenSCAD gallery, **interactive 2-plate Bambu Lab A1 `.3mf` bed preview**, searchable/tickable **18-STL** & **25-item Polish BOM** tables, embedded wiring schematic, tabbed FluidNC/G-code viewer, and an expanded **v2 Changes / Unchanged / What's New** breakdown.
- **[instructions.html](instructions.html)** — Interactive 12-page carousel guide with Left/Right arrows (keyboard supported), **slow-motion 3D step plan animations on every step** (including detailed Step 6 carriage/eccentric/X-bridge assembly and realistic **Step 9 in-plotter cable routing** with flexing overhead umbilical), step-by-step action goals explaining how each step connects to the next, wire-by-wire harness inspector (Step 3 & Step 9), live calculators, builder notes, and **`localStorage` persistence**.

### Local Build & Preview
```bash
./serve.sh                  # Builds _site/ and serves http://127.0.0.1:8000/
# or via scripts/npm:
python3 scripts/build_site.py
python3 scripts/serve.py --build --port 8000
npm run serve
```

### Automated GitHub Pages Deploy
Push to a public GitHub repository and set **Settings → Pages → Source: GitHub Actions**. The included [`.github/workflows/pages.yml`](.github/workflows/pages.yml) runs `python3 scripts/build_site.py`, `node --check` on all JS files, `python3 tests/verify_poc.py`, and deploys the clean `./_site` artifact automatically (`.nojekyll` is also included).

---

## Proof-of-Concept Visuals

| Toolhead & Z-Lifter Close-Up | v2 A2 + 4-Pen Dock Preview | Bambu Lab A1 Build Plates |
| :---: | :---: | :---: |
| ![Toolhead](docs/images/poc_toolhead_z_lifter.png) | ![A2 v2 Upgrade](docs/images/poc_v2_a2_multipen_upgrade.png) | ![A1 Plates](docs/images/bambu_a1_print_plates.png) |
