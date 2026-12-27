# Bill of Materials — A2-AxiDraw CoreXY (Arduino Uno R3 + Moduł Shield CNC V3)

Complete Polish sourcing guide for running the **A2-AxiDraw CoreXY Cantilever** on **Arduino Uno R3 + Moduł Shield CNC V3 (`Arduino Uno Sterownik 3D`) + MP1584EN 5V Servo Buck + GRBL 1.1h (`grbl-servo`)**.

Machine-readable CSV copy: [bom_arduino_cnc_v3.csv](bom_arduino_cnc_v3.csv)

---

## Summary Totals

| Build Stage | Lifecycle Tag | Estimated Cost (PLN) | Notes |
| --- | --- | ---: | --- |
| **Core Hardware (Arduino Uno + CNC Shield v3 + Twin MGN12H)** | `CORE_UNCHANGING` | **726.90 PLN** | **`15.00 PLN` cheaper** than MKS DLC32 v2.1 (`741.90 PLN`) |
| **3D-Printed Parts (Real 3MF Slice `699.2 g` PETG)** | `PRINTED_BAMBU_A1` | **38.50 PLN** | Includes dedicated Arduino Uno + CNC Shield v3 + Buck case |
| **Total A2-AxiDraw Arduino Build (Material Cost)** | — | **765.40 PLN** | Out-of-pocket w/ full 1 kg spool: **781.90 PLN** |
| **Optional Desk C-Clamps & Extra Magnets** | `OPTIONAL_V2_UPGRADE` | **45.00 PLN** | Free-standing stability is already `1.58×` SF |

---

## Controller Delta vs MKS DLC32 v2.1 (`64.00 PLN` total replacing `AX-10` `79.00 PLN`)

| ID | Item | Exact Specification | Qty | Unit PLN | Total PLN | Polish Search Query |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `ARD-01` | Arduino Uno R3 (`ATmega328P`) | `5 V`, `16 MHz`, USB Type-B cable included | 1 pcs | 32.00 | 32.00 | `Arduino Uno R3 ATmega328P kabel USB` |
| `ARD-02` | **Moduł Shield CNC V3** | `Arduino Uno Sterownik 3D` (v3.00) + `2.54 mm` jumpers | 1 pcs | 15.00 | 15.00 | `Moduł Shield CNC V3 Arduino Uno Sterownik 3D` |
| `ARD-03` | Step-Down Buck `12V → 5V 3A` (`MP1584EN`) | Clean dedicated `5.00 V` rail for `MG90S` servo (prevents Uno resets!) | 1 pcs | 8.00 | 8.00 | `przetwornica step down MP1584EN 5V 3A` |
| `ARD-04` | DC `5.5×2.1` Screw Adapter + Dupont Wires | Connects CE `12V 5A` brick cleanly to CNC Shield & Buck + `Z+/D11` PWM lead | 1 kit | 9.00 | 9.00 | `gniazdo DC 5.5/2.1 złącze śrubowe przewody Dupont` |

All mechanical frame, `4040`/`2040` extrusions, `MGN12H` rails, `TMC2209` drivers, NEMA 17 steppers, `MG90S` servo, `6×80 mm` shafts, `LM6UU` bearings, `KW11` switches, and sealed `12V 5A` Polish power brick remain **100% identical** to [BOM_Poland.md](BOM_Poland.md).
