# Bill of Materials — A2-AxiDraw CoreXY Cantilever (Poland 230–240V AC)

**"Ramię wspornikowe CoreXY w stylu AxiDraw · Format A2 (`594 × 420 mm`)"**

All prices reflect typical **2026 Polish retail pricing** (**V-Slot Polska**, **Botland**, **EBMiA**, **Allegro**). Notice that **100% of the electronics, NEMA 17 motors, MG90S Z-lifter, linear shafts/LM6UU, magnets, and 12V 5A CE power brick are IDENTICAL to the v1 closed-frame version** (`A1-Plot CoreXY`) — builders can even convert between versions without re-buying a single electronic part!

Machine-readable CSV copy: [bom.csv](bom.csv)

---

## Summary Totals

| Build Stage | Lifecycle Tag | Estimated Cost (PLN) | Notes |
| --- | --- | ---: | --- |
| **Core Hardware (Frame + Twin MGN12H + Shared Electronics)** | `CORE_UNCHANGING` | **741.90 PLN** | Includes `900 mm` `4040`, `640 mm` `2040`, `800 + 600 mm` `MGN12H` rails |
| **3D-Printed Parts (Real 3MF Slice `682.2 g` PETG)** | `PRINTED_BAMBU_A1` | **37.40 PLN** | Fits comfortably on a single 1 kg PETG spool (~55.00 PLN) |
| **Total A2-AxiDraw Cantilever (Material Cost)** | — | **779.30 PLN** | Out-of-pocket w/ full 1 kg spool: **796.90 PLN** |
| **Optional High-Speed Desk Clamps & Extra Magnets** | `OPTIONAL_V2_UPGRADE` | **45.00 PLN** | Free-standing stability is already `1.58×` SF without clamps |

> [!TIP]
> **V-Slot Polska Order Comment**: Ask V-Slot Polska to **tap M5 threads in both ends** of the `640 mm` `2040 V-Slot` cantilever arm (`4×` M5 end holes — 2 front + 2 rear, ~8 PLN service, or tap yourself in 3 minutes with a standard M5 tap!). That bolts the front Z-head (`axidraw_z_head.stl`) and rear twin-idler cap (`axidraw_arm_rear_cap.stl`) straight into the aluminum extrusion core with rock-solid rigidity.

---

## 1. Core Mechanical & Electronic Hardware (`CORE_UNCHANGING` — 741.90 PLN)

| ID | Category | Item | Exact Specification | Qty | Unit PLN | Total PLN | Polish Search Query |
| --- | --- | --- | --- | ---: | ---: | ---: | --- |
| `AX-01` | Frame | 4040 V-Slot Extrusion (Rear X-Base) | `900 mm` cut, silver anodized | 1 pcs | 68.00 | 68.00 | `profil aluminiowy 4040 V-Slot 900mm` |
| `AX-02` | Frame | 2040 V-Slot Extrusion (Cantilever Y-Arm) | `640 mm` cut, upright (`20×40`), M5 tapped ends | 1 pcs | 32.00 | 32.00 | `profil aluminiowy 2040 V-Slot 640mm` |
| `AX-03` | Linear Rail | MGN12H Linear Rail Kit (X-Axis) | `800 mm` rail + `2× MGN12H` blocks | 1 kit | 125.00 | 125.00 | `prowadnica liniowa MGN12H 800mm 2 wózki` |
| `AX-04` | Linear Rail | MGN12H Linear Rail Kit (Y-Arm) | `600 mm` rail + `2× MGN12H` blocks | 1 kit | 98.00 | 98.00 | `prowadnica liniowa MGN12H 600mm 2 wózki` |
| `AX-05` | Belt Drive | GT2 6 mm Timing Belt | Fiberglass core, `5 m` continuous (`3.1 m` loop) | 5 m | 4.50 | 22.50 | `pasek GT2 6mm zbrojony włóknem szklanym` |
| `AX-06` | Belt Drive | GT2 20T Drive Pulley | `5 mm` bore, `6 mm` belt | 2 pcs | 7.00 | 14.00 | `koło zębate GT2 20T 5mm pasek 6mm` |
| `AX-07` | Belt Drive | GT2 Smooth Idler Pulley | `5 mm` bore, `6 mm` belt (Central X-Carriage) | 4 pcs | 5.50 | 22.00 | `rolka gładka GT2 5mm pasek 6mm` |
| `AX-08` | Belt Drive | GT2 20T Toothed Idler Pulley | `5 mm` bore, `6 mm` belt (Rear Y-Arm Cap) | 2 pcs | 6.50 | 13.00 | `rolka zębata GT2 20T 5mm pasek 6mm` |
| `AX-09` | Actuators | NEMA 17 Stepper (`17HS4401`) | `1.5 A`, `42×42×40 mm`, `24 mm` shaft + `100 cm` cable | 2 pcs | 36.00 | 72.00 | `silnik krokowy NEMA 17 17HS4401` |
| `AX-10` | Electronics | MKS DLC32 v2.1 Controller Board | ESP32 GRBL/FluidNC, USB + Wi-Fi | 1 pcs | 79.00 | 79.00 | `MKS DLC32 v2.1 ESP32 GRBL` |
| `AX-11` | Electronics | TMC2209 v2.0 Stepper Driver | SilentStepStick + heatsink (`0.11 Ω`) | 2 pcs | 16.00 | 32.00 | `sterownik silnika krokowego TMC2209` |
| `AX-12` | Z-Axis | MG90S Metal-Gear Micro Servo | `180°`, `2.2 kg·cm`, `5 V` PWM | 1 pcs | 15.00 | 15.00 | `serwo MG90S metalowe tryby` |
| `AX-13` | Z-Axis | Hardened Steel Linear Shaft | `6 × 80 mm` (`h6/g6`) | 2 pcs | 5.50 | 11.00 | `wałek liniowy hartowany 6mm 80mm` |
| `AX-14` | Z-Axis | LM6UU Linear Ball Bearing | `6 × 12 × 19 mm` | 2 pcs | 4.50 | 9.00 | `łożysko liniowe LM6UU 6x12x19` |
| `AX-15` | Electronics | KW11 Microswitch (NC) | Miniature lever + 2-pin lead | 2 pcs | 3.00 | 6.00 | `mikrowyłącznik krańcowy KW11 dźwignia` |
| `AX-16` | Power (PL) | 12V 5A (60W) CE AC/DC Adapter | `230–240V AC` CEE 7/16 → `5.5×2.1 mm` (`+` center) | 1 pcs | 39.00 | 39.00 | `zasilacz impulsowy 12V 5A 60W wtyk 5.5/2.1` |
| `AX-17` | Fasteners | M5 Screws & 4040/2040 T-Nuts Kit | `M5×10/16/25/35 mm` + hammer T-nuts | 1 kit | 28.00 | 28.00 | `nakrętki młoteczkowe M5 2020 zestaw śrub DIN 912` |
| `AX-18` | Fasteners | M3 Rail Screws, M3 T-Nuts & M2.5 Kit | `M3×8/12/16` (`60×`) + `40× M3` V-Slot T-nuts + `M2.5` | 1 kit | 26.00 | 26.00 | `śruby M3x8 DIN 912 nakrętki młoteczkowe M3 2020` |
| `AX-19` | Toolhead | Neodymium Disc Magnets | `6 × 3 mm`, `N35/N52` | 16 pcs | 0.90 | 14.40 | `magnes neodymowy 6x3mm N52` |
| `AX-20` | Misc | `150 cm` Servo Ext + Endstop Leads + Feet | `1× 150 cm` JR servo ext + `2× 120 cm` JST-XH + pads + zip-ties | 1 kit | 16.00 | 16.00 | `przedłużacz serwa JR 150cm przewód JST-XH 2pin nóżki gumowe` |

---

## 2. Bambu Lab A1 Printable Filament (`PRINTED_BAMBU_A1` — 37.40 PLN consumed)

| ID | Material | Specification | Qty | Unit PLN | Total PLN | Note |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `PR-AX1` | PETG Basic `1.75 mm` | Cobalt Blue / Orange / Stiff PETG | 0.68 kg | 55.00 | 37.40 | `360.8 g + 231.5 g + 89.9 g = 682.2 g` real BambuStudio CLI slice across **3 balanced A1 `.3mf` plates** (`0` supports) |

---

## 3. Optional Upgrades (`OPTIONAL_V2_UPGRADE` — 45.00 PLN)

| ID | Category | Item | Specification | Qty | Unit PLN | Total PLN |
| --- | --- | --- | --- | ---: | ---: | ---: |
| `UP-AX1` | Stability | Compact Desk C-Clamps / Ballast | `2× 50 mm` mini clamps for rear pedestal heels | 2 pcs | 18.00 | 36.00 |
| `UP-AX2` | Toolhead | Extra Neodymium Magnets | `6 × 3 mm` for extra pre-loaded pen collets | 10 pcs | 0.90 | 9.00 |
