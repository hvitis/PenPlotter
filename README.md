# A1-Plot CoreXY

Precision DIY **2-Axis CoreXY + Decoupled Gravity-Float Z-Lifter** surface pen plotter designed to print support-free on a **Bambu Lab A1 (`256 × 256 × 256 mm`)**, powered safely from the **230–240V Polish mains grid** via a sealed `12V 5A` AC/DC brick, speaking standard **GRBL 1.1 G-code (FluidNC)**.

Built around an **Immutable Core Hardware / Iteratable Printed Modules** architecture: every bought motor, rail, wheel, pulley, board, and power brick stays 100% unchanged as you iterate 3D-printed cams, angled calligraphy holders, passive multi-pen `M6` docks, or expand from **A3** to **A2**.

![A1-Plot CoreXY Proof-of-Concept Assembly](docs/images/poc_assembly_a3_iso.png)

---

## Three Open-Hardware Versions (CoreXY Gantry · AxiDraw A2 Arm · Wall Polargraph A2)

| Specification | v1 · CoreXY Gantry (A3 → A2) | v2 · AxiDraw-Style CoreXY Cantilever Arm (A2) | v3 · Wall-Mounted Polargraph A2 |
| --- | --- | --- | --- |
| **Architecture** | Closed 4-rail 2020 V-Slot rectangular gantry | **Open 3-sided AxiDraw cantilever arm** (`Ramię wspornikowe CoreXY`) | **Wall-mounted 8° hanging GT2 polargraph** w/ two pens on coaxial `6808 ZZ` pivots, switched by one servo |
| **Usable Plot Travel** | **`440 × 320 mm`** (A3) → **`440 × 620 mm`** (A2 Portrait) | **`610 × 440 mm`** (Full ISO A2 Landscape `594 × 420 mm`) | **`594 × 420 mm` edge-to-edge + `8 mm` bleed** (flush `754×580` surround) |
| **Workspace / Footprint** | `600 × 540 mm` desk (`14 mm` front slot) | **100% open on 3 sides** (`88 mm` under arm) | **Zero desk space** (`1080 × 890 mm` wall panel, everything on the front, `20 mm` top gap) |
| **Linear / Belt Motion** | 2020 V-Slot + `9×` POM V-wheels | Twin `MGN12H` rails (`800 + 600 mm`) | `2× 17HM15-0904S` (0.9°) on GT2 belts + `40×40` PVC weight channels |
| **Accuracy / Anti-Smudge** | **`0.0125 mm/step`** (`80 steps/mm`) | Same (`80 steps/mm`, `0.0125 mm/step`) | **`0.00625 mm/step`** (`160 steps/mm`), belt sag and stretch corrected, calibration from 12 ruler readings, index dock, wet-ink guard |
| **Pen Holder** | MG90S cam + `LM6UU` + `90°/55°` magnetic | 100% shared v1 Z-head | Two zero-play `10 mm` sleeves in a V (`--barrel` for others) + `SG90` rocker + PTFE feet |
| **Controller & Power (PL)** | MKS DLC32 v2.1 + `2× TMC2209` + `12V 5A` | Shared DLC32 or Arduino Uno CNC V3 | Arduino Uno + CNC Shield V3 + `2× TMC2209` + LM2596S `5 V` + `12 V 2.5 A` |
| **Bambu Lab A1 Print Load** | **2 Plates (`653.4 g` PETG, `21` parts)** | **3 Plates (`682.2 g` PETG, `22` parts)** | **2 Plates (`267.5 g` PETG, `17` parts)** |
| **Estimated Cost (Poland)** | **653.25 PLN** A3 (`+70.80 PLN` A2) | **779.30 PLN** (765.40 PLN Arduino) | **507.40 PLN** (estimate) |
| **Interactive Site & Docs** | [index.html](index.html) · [instructions.html](instructions.html) · [USER_MANUAL.md](docs/USER_MANUAL.md) | [axidraw-a2.html](axidraw-a2.html) · [axidraw-a2-instructions.html](axidraw-a2-instructions.html) · [AXIDRAW_A2_MANUAL.md](docs/AXIDRAW_A2_MANUAL.md) | [polargraph-a2.html](polargraph-a2.html) · [3D build guide](assets/polargraph3d/index.html) · [polargraph-a2-instructions.html](polargraph-a2-instructions.html) · [POLARGRAPH_A2_MANUAL.md](docs/POLARGRAPH_A2_MANUAL.md) |

---

## Proof-of-Concept Visuals (All Three Versions)

| v1 CoreXY Gantry (A3 → A2) | v2 A2-AxiDraw CoreXY Cantilever Arm | v3 Wall-Mounted Polargraph A2 |
| :---: | :---: | :---: |
| ![v1 Gantry](docs/images/poc_assembly_a3_iso.png) | ![A2-AxiDraw Iso](docs/images/axidraw_a2/axidraw_a2_iso.png) | ![v3 Polargraph A2](docs/images/polargraph_a2/wall.jpg) |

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
├── index.html                      # v1 CoreXY Gantry overview (EN | PL)
├── instructions.html               # v1 12-step interactive carousel w/ slow 3D animations
├── axidraw-a2.html                 # v2 A2-AxiDraw CoreXY Cantilever overview (EN | PL)
├── axidraw-a2-instructions.html    # v2 12-step interactive carousel w/ A2 cantilever 3D anims
├── polargraph-a2.html              # v3 wall plotter overview, build film, parts list (EN | PL)
├── polargraph-a2-instructions.html # v3 10-step build checklist
├── assets/
│   ├── polargraph3d/               # v3 interactive 3D build and cable guide (three.js)
│   ├── styles.css                  # White construction/architectural theme + version switcher
│   ├── plotter-data.js             # Generated bilingual (EN/PL) v1 Gantry site data bundle
│   ├── axidraw-a2-data.js          # Generated bilingual (EN/PL) v2 AxiDraw A2 site data bundle
│   ├── step-animations.js          # Hero 3D, .3mf bed preview & slow 3D step animators (both versions)
│   └── app.js                      # Carousel, PL/EN switcher, calculators & localStorage state
├── scripts/
│   ├── build_site.py               # Builds both JS data bundles & clean _site/ for GitHub Pages
│   ├── axidraw_a2_data.py          # Bilingual A2-AxiDraw cantilever site data module
│   └── serve.py                    # Local HTTP server with .3mf/.stl/.yaml/.gcode MIME types
├── bom/
│   ├── BOM_Poland.md & bom.csv     # v1 CoreXY Gantry Polish BOM (653.25 PLN)
│   └── axidraw_a2/                 # v2 A2-AxiDraw Cantilever Polish BOM (779.30 PLN)
├── cad/
│   ├── params.scad / assembly.scad # v1 CoreXY Gantry CAD + 18 STLs + 2 tight .3mf plates
│   └── axidraw_a2/                 # v2 A2-AxiDraw CAD + 7 new STLs + 3 balanced .3mf plates
├── docs/
│   ├── USER_MANUAL.md              # v1 Gantry build, wiring, tuning & v2 upgrade guide
│   ├── AXIDRAW_A2_MANUAL.md        # v2 A2-AxiDraw Cantilever build, MGN12H & belt guide
│   └── images/                     # OpenSCAD assembly & .3mf plate renders (v1 + axidraw_a2/)
├── electronics/
│   ├── wiring_schematic.svg        # Shared 240V→12V MKS DLC32 wiring schematic
│   ├── pinout_reference.md         # v1 wire schedule & pinout
│   └── axidraw_a2_pinout_reference.md # v2 A2-AxiDraw 175 cm umbilical & pinout
├── firmware/
│   ├── fluidnc_config_a3.yaml & a2 # v1 FluidNC configs + 4 G-code tests
│   └── axidraw_a2/                 # v2 A2-AxiDraw FluidNC config (610×440) + 4 A2 G-code tests
└── tests/
    └── verify_poc.py               # Automated STL, .3mf, cantilever mechanics, G-code & site verifier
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
