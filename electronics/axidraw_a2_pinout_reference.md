# A2-AxiDraw CoreXY Cantilever — MKS DLC32 v2.1 Pinout & Cable Routing Reference

Companion document to [wiring_schematic.svg](wiring_schematic.svg), [pinout_reference.md](pinout_reference.md), and [fluidnc_config_axidraw_a2.yaml](../firmware/axidraw_a2/fluidnc_config_axidraw_a2.yaml).

The **A2-AxiDraw CoreXY Cantilever** reuses **100% of the exact same MKS DLC32 v2.1 controller, 2× TMC2209 drivers (`1/16`, `Vref = 0.85 V`), 2× NEMA 17 steppers, MG90S servo, 2× KW11 NC endstops, and CE 240V→12V 5A Polish power brick** as the v1 closed-frame version. Only the **physical cable lengths and routing channels** change for the `900 mm` rear `4040` X-beam and `640 mm` sliding `2040` cantilever Y-arm!

---

## 1. Electrical Pinout (Identical to v1 Core!)

| Function | FluidNC Pin | Connector | A2-AxiDraw Physical Location |
| --- | --- | --- | --- |
| I2SO Bus (`BCK / DATA / WS`) | `gpio.16 / 21 / 17` | Internal `74HC595` | Fixed on MKS DLC32 v2.1 PCB |
| Shared Driver Enable | `i2so.0:high` | All sockets (`EN`) | Motors hold torque after `$X` / `$H` |
| **CoreXY Motor A (Left Pedestal)** | `i2so.1` / `i2so.2:high` | `J-X` (`TMC2209`, `1/16`) | Left pedestal (`X = -432 mm`), single belt plane `Z = 60 mm` |
| **CoreXY Motor B (Right Pedestal)** | `i2so.5` / `i2so.6:low` | `J-Y` (`TMC2209`, `1/16`) | Right pedestal (`X = +432 mm`), single belt plane `Z = 60 mm` |
| **Spare Z Driver Socket** | `i2so.3` / `i2so.4` | `J-Z` (**EMPTY**) | Reserved for future motorized tangential calligraphy rotation |
| **Z Pen Lifter Servo (`MG90S`)** | `gpio.22` (`50 Hz`) | `Probe/Servo` (`+5V/GND/S`) | Front nose of `640 mm` cantilever Y-arm (`1000–1950 µs`) |
| **X-Min Homing Endstop** | `gpio.36:low` | `X-` (`SIG` + `GND`, **`V` EMPTY!**) | **Stationary** on Left Pedestal inboard ear (`X = 0`) |
| **Y-Min Homing Endstop** | `gpio.35:low` | `Y-` (`SIG` + `GND`, **`V` EMPTY!**) | **Moving in X** on Central X-Carriage (`Y = 0` arm retracted) |

---

## 2. Complete A2-AxiDraw Wire-by-Wire Schedule & Lengths

| Harness | Conductors | Wire Color & Gauge | From (Physical Location) | To (MKS DLC32 Rear Case @ `X = -190 mm`) | Min Length (A2 Cantilever) | Routing Channel |
| --- | :---: | --- | --- | --- | :---: | --- |
| **`W1` Mains + 12V Brick** | 4 | Brown/Blue AC + Red/Black `18 AWG` | Desk behind left pedestal | `DC IN` `5.5×2.1 mm` (`+` center) | `120 cm` + `120 cm` | Stationary behind rear beam |
| **`W2` Host USB** | 4 | Red/White/Green/Black | Laptop / PC | `USB` (`CH340`) | `150 cm` | Exits rear-right case portal |
| **`U1_U2` TMC2209 + Shunts** | Stack | Gold shunts + `2× TMC2209` | On-PCB (`MS1=ON, MS2=ON, MS3=OFF`) | `X` & `Y` sockets (`EN` top-left, `Vref = 0.85 V`) | On-PCB | `Z` socket stays empty |
| **`W4` Motor A (Left)** | 4 | Blue/Red/Green/Black `22 AWG` | Left Pedestal (`X = -432 mm`) | `J-X` (4-pin JST-XH) | `100 cm` stock (`40 cm` min) | Stationary inside rear `4040` lower V-slot under clip |
| **`W5` Motor B (Right)** | 4 | Blue/Red/Green/Black `22 AWG` | Right Pedestal (`X = +432 mm`) | `J-Y` (4-pin JST-XH) | `100 cm` stock (`80 cm` min) | Stationary inside rear `4040` lower V-slot + Center Foot trough |
| **`W6` MG90S Servo Umbilical** | 3 | Orange/Red/Brown `24 AWG` | Cantilever nose (`X = ±305`, `Y = 0..440`) | `Probe/Servo` (`S / +5V / GND`) | **`175 cm`** (`25 cm` lead + `150 cm` JR ext!) | **Two-stage flex**: along top `2040` Y-arm V-slot → rear tail loop → Central X-Carriage tie → rear case |
| **`W7` X-Min Endstop** | 2 | White/Black `24 AWG` | **Stationary** Left Pedestal (`X = -406`) | `X-` (`S` + `G`, **`V` EMPTY!**) | `50 cm` stationary | Stationary inside rear `4040` lower V-slot alongside `W4` |
| **`W8` Y-Min Endstop** | 2 | Green/Black `24 AWG` | **Central X-Carriage** (`X = ±305`) | `Y-` (`S` + `G`, **`V` EMPTY!**) | `110 cm` flexing loop | Bundled with `W6` from Central X-Carriage back to rear case |

> [!WARNING]
> **Servo Extension Length (`W6`)**: Because the A2 cantilever travels `610 mm` along X **and** slides `440 mm` forward along Y, the servo wire MUST be at least **`175 cm` total** (`25 cm` stock MG90S lead + **`150 cm` 3-pin JR extension**). Route `W6` neatly inside the top V-slot of the `2040` cantilever arm under 2× `axidraw_cable_clip.stl` clips, exit at the rear tail cap with a gentle vertical loop to the Central X-Carriage tie slot, and arc cleanly back to the rear electronics enclosure!
