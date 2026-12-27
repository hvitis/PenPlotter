# Bill of Materials (Poland — 230–240V AC Grid)

All prices reflect typical **2026 Polish retail pricing** (next-day shipping via **V-Slot Polska**, **Botland**, **EBMiA**, and **Allegro**). Ordering stepper/controller bundles directly via Allegro or AliExpress-PL typically lowers the core electronics cost by `~100–150 PLN`.

Machine-readable CSV copy: [bom.csv](bom.csv)

---

## Summary Totals

| Build Stage | Lifecycle Tag | Estimated Cost (PLN) | Notes |
| --- | --- | ---: | --- |
| **Unchanging Bought Core Hardware** | `CORE_UNCHANGING` | **617.50 PLN** | 100% reused in A2 & multi-pen v2 upgrades |
| **3D-Printed Parts (Real 3MF Slice ~653 g PETG)** | `PRINTED_BAMBU_A1` | **35.75 PLN** | Buy a 1 kg PETG spool (~55.00 PLN) |
| **Total v1 A3 POC (Material Cost)** | — | **653.25 PLN** | Out-of-pocket w/ full 1 kg spool: **672.50 PLN** |
| **Optional v2 A2 + 4-Pen Dock Upgrade** | `OPTIONAL_V2_UPGRADE` | **70.80 PLN** | Only swaps 2× Y-rails (500 → 800 mm) + dock magnets |

> [!TIP]
> The initial v1 BOM already includes **`8 m` of continuous GT2 belt**, which is long enough to build the **A3 (`600 × 500 mm`)** frame now **and** still cover the **A2 (`600 × 800 mm`)** frame later without re-buying belt!

---

## 1. Unchanging Core Hardware (`CORE_UNCHANGING` — 617.50 PLN)

| ID | Category | Item | Exact Specification | Qty | Unit PLN | Total PLN | Polish Search Query |
| --- | --- | --- | --- | ---: | ---: | ---: | --- |
| `HW-01` | Frame | 2020 V-Slot Extrusion (X / Bridge) | `600 mm` cut, silver anodized | 3 pcs | 19.00 | 57.00 | `profil aluminiowy 2020 V-Slot 600mm` |
| `HW-02` | Frame | 2020 V-Slot Extrusion (Y A3) | `500 mm` cut, silver anodized | 2 pcs | 16.00 | 32.00 | `profil aluminiowy 2020 V-Slot 500mm` |
| `HW-03` | Motion | POM Delrin V-Wheel Kit | `23.9 mm` OD + `2× 625ZZ` + shim | 9 pcs | 6.50 | 58.50 | `kółko V-Slot POM 625ZZ OpenBuilds` |
| `HW-04` | Motion | Eccentric Spacer M5 | `6 mm` height, `5 mm` bore, `7.14 mm` OD | 3 pcs | 4.00 | 12.00 | `tuleja mimośrodowa 6mm V-Slot M5` |
| `HW-05` | Motion | Aluminum Spacer M5 | `6 mm` height, `5 mm` ID | 6 pcs | 2.00 | 12.00 | `tuleja dystansowa aluminiowa 6mm M5 V-Slot` |
| `HW-06` | Belt Drive | GT2 6 mm Timing Belt | Fiberglass core, `8 m` roll | 8 m | 4.50 | 36.00 | `pasek GT2 6mm zbrojony włóknem szklanym` |
| `HW-07` | Belt Drive | GT2 20T Drive Pulley | `5 mm` bore, `6 mm` belt | 2 pcs | 7.00 | 14.00 | `koło zębate GT2 20T 5mm pasek 6mm` |
| `HW-08` | Belt Drive | GT2 Smooth Idler Pulley | `5 mm` bore, `6 mm` belt | 6 pcs | 5.50 | 33.00 | `rolka gładka GT2 5mm pasek 6mm` |
| `HW-09` | Belt Drive | GT2 20T Toothed Idler Pulley | `5 mm` bore, `6 mm` belt | 4 pcs | 6.50 | 26.00 | `rolka zębata GT2 20T 5mm pasek 6mm` |
| `HW-10` | Actuators | NEMA 17 Stepper (`17HS4401`) | `1.5 A`, `42×42×40 mm`, `24 mm` shaft + cable | 2 pcs | 36.00 | 72.00 | `silnik krokowy NEMA 17 17HS4401` |
| `HW-11` | Electronics | MKS DLC32 v2.1 Board | ESP32 GRBL/FluidNC, USB + Wi-Fi | 1 pcs | 79.00 | 79.00 | `MKS DLC32 v2.1 ESP32 GRBL` |
| `HW-12` | Electronics | TMC2209 v2.0 Stepper Driver | SilentStepStick + heatsink | 2 pcs | 16.00 | 32.00 | `sterownik silnika krokowego TMC2209` |
| `HW-13` | Z-Axis | MG90S Metal-Gear Micro Servo | `180°`, `2.2 kg·cm`, `5 V` PWM | 1 pcs | 15.00 | 15.00 | `serwo MG90S metalowe tryby` |
| `HW-14` | Z-Axis | Hardened Steel Shaft | `6 × 80 mm` (`h6/g6`) | 2 pcs | 5.50 | 11.00 | `wałek liniowy hartowany 6mm 80mm` |
| `HW-15` | Z-Axis | LM6UU Linear Ball Bearing | `6 × 12 × 19 mm` | 2 pcs | 4.50 | 9.00 | `łożysko liniowe LM6UU 6x12x19` |
| `HW-16` | Electronics | KW11 Microswitch (NC) | Miniature lever + 2-pin lead | 2 pcs | 3.00 | 6.00 | `mikrowyłącznik krańcowy KW11 dźwignia` |
| `HW-17` | Power (PL) | 12V 5A (60W) CE AC/DC Adapter | `230–240V AC` CEE 7/16 → `5.5×2.1 mm` | 1 pcs | 39.00 | 39.00 | `zasilacz impulsowy 12V 5A 60W wtyk 5.5/2.1` |
| `HW-18` | Fasteners | M5 Screws & 2020 T-Nuts Kit | `M5×10/16/25/35 mm` + hammer T-nuts | 1 kit | 26.00 | 26.00 | `nakrętki młoteczkowe M5 2020 zestaw śrub` |
| `HW-19` | Fasteners | M3 & M2.5 Assortment Kit | `DIN 912` bolts + `DIN 934` hex nuts | 1 kit | 18.00 | 18.00 | `zestaw śrub M3 M2.5 nakrętki DIN 912` |
| `HW-20` | Toolhead | Neodymium Disc Magnets | `6 × 3 mm`, `N35/N52` | 20 pcs | 0.90 | 18.00 | `magnes neodymowy 6x3mm N52` |
| `HW-21` | Misc | Servo Extension + Endstop Leads + Feet & Zip-Ties | `1× 100 cm` 3-pin JR/Dupont ext (`130 cm` A2) + `2× 100 cm` 2-pin JST-XH + `20×3 mm` pads + zip-ties | 1 kit | 12.00 | 12.00 | `przedłużacz serwa JR 100cm przewód JST-XH 2pin nóżki gumowe` |

---

## 2. Bambu Lab A1 Printable Filament (`PRINTED_BAMBU_A1` — 35.75 PLN consumed)

| ID | Material | Specification | Qty | Unit PLN | Total PLN | Note |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `PR-01` | PETG Basic `1.75 mm` | Orange/Blue/Any stiff PETG (PLA+ OK) | 0.65 kg | 55.00 | 35.75 | `320.9 g + 332.4 g = 653.4 g` real BambuStudio CLI slice across **2 tight A1 `.3mf` plates** |

---

## 3. Optional v2 Expansion (`OPTIONAL_V2_UPGRADE` — 70.80 PLN)

| ID | Category | Item | Specification | Qty | Unit PLN | Total PLN |
| --- | --- | --- | --- | ---: | ---: | ---: |
| `UP-01` | A2 Expansion | 2020 V-Slot Extrusion (Y A2) | `800 mm` cut (swaps out `HW-02`) | 2 pcs | 25.00 | 50.00 |
| `UP-02` | Multi-Pen | Extra Neodymium Magnets | `6 × 3 mm` for 4-pen rack + 4 pucks | 12 pcs | 0.90 | 10.80 |
| `UP-03` | Multi-Pen | Extra M5 T-Nuts & M3 Screws | Clamp 3 extra dock slots to front rail | 1 kit | 10.00 | 10.00 |

---

## Polish Ordering Tips

- **V-Slot Polska (`v-slot.pl`)**: Order `3 × 600 mm` + `2 × 500 mm` **anodized silver 2020 V-Slot** in a single order and write *"Proszę o cięcie prostopadłe pod kątem 90° z dokładnością ±0.2 mm"* in the order comment so frame squaring is effortless.
- **Fastener Check**: Make sure your `M5` assortment includes at least `4 × M5×35 mm` bolts (or `M5×40 mm` for the stacked dual-plane idler bolts), `8 × M5×25 mm` (V-wheel axles through carriage plates + `6 mm` spacers), and `18 × M5×10 mm` (corner rail clamping + electronics case + front dock).
- **Power Brick Safety**: Confirm the seller specifies **CE mark**, **center-positive (`+` inside)** `5.5 × 2.1 mm` plug, and **`230–240V AC 50 Hz`** Polish/EU plug. Avoid bare open-frame LED metal power supplies that require exposed 230V screw-terminal wiring.
