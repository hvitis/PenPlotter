# A2-AxiDraw CoreXY — Arduino Uno R3 + Moduł Shield CNC V3 Wiring & Pinout Guide

Companion guide to [wiring_schematic_arduino_cnc_v3.svg](wiring_schematic_arduino_cnc_v3.svg), [config_corexy_servo.h](../firmware/axidraw_a2/arduino_cnc_shield_v3/config_corexy_servo.h), and [grbl_settings_axidraw_a2.gcode](../firmware/axidraw_a2/arduino_cnc_shield_v3/grbl_settings_axidraw_a2.gcode).

This drop-in controller option replaces the **MKS DLC32 v2.1** with the widely available Polish **Arduino Uno R3 + Moduł Shield CNC V3 (`Arduino Uno Sterownik 3D`) + MP1584EN 5V Buck + DC Barrel Adapter** kit (`64.00 PLN` vs `79.00 PLN` — **`15.00 PLN` cheaper**!), keeping 100% of the A2 cantilever mechanics, twin `MGN12H` rails, `TMC2209` drivers, NEMA 17 steppers, `MG90S` servo, and CE `12V 5A` power brick completely unchanged.

---

## 1. Exact Arduino Uno R3 + CNC Shield v3.00 Pin Map

| Function | Arduino Uno Pin | CNC Shield v3.00 Header | Notes / Critical Gotchas |
| --- | --- | --- | --- |
| **CoreXY Motor A (Left Pedestal)** | `D2` (STEP) / `D5` (DIR) | `X` Driver Slot (`4-pin X`) | `TMC2209`, `1/16`, `Vref = 0.85 V` |
| **CoreXY Motor B (Right Pedestal)** | `D3` (STEP) / `D6` (DIR) | `Y` Driver Slot (`4-pin Y`) | `TMC2209`, `1/16`, `Vref = 0.85 V` |
| **Shared Stepper Enable (`EN`)** | `D8` (active-LOW) | On-shield (`EN`) | Shared across all slots |
| **Spare `Z` & `A` Slots** | `D4/D7`, `D12/D13` | `Z` & `A` Slots (**EMPTY**) | Remove any `A`-axis clone jumpers! |
| **MG90S Servo PWM Signal (Orange)** | **`D11` (Timer2 HW PWM)** | **Header labeled `Z+` (White row)!** | **CRITICAL v3.00 GOTCHA:** GRBL 0.9+ swapped `D11` & `D12` — so `D11` PWM exits on **`Z+`** on v3.00 shields! |
| **MG90S Servo Power (`+5V` / `GND`)** | External `MP1584EN` (`ARD-03`) | Buck `OUT+` (`5.00 V`) / `OUT-` (`GND`) | **NEVER power MG90S from Uno 5V!** Tie Buck `GND` to CNC Shield `GND`. |
| **X-Min Homing Switch (`KW11`)** | `D9` + `GND` | Header `X-` (White=`D9`, Black=`GND`) | Wire **COM → Black (GND)**, **NC → White (`D9`)**, set `$5=1`. |
| **Y-Min Homing Switch (`KW11`)** | `D10` + `GND` | Header `Y-` (White=`D10`, Black=`GND`) | Wire **COM → Black (GND)**, **NC → White (`D10`)**, set `$5=1`. |
| **12V Motor Power Input** | Screw Terminal (`12–36V`) | Blue terminal block (`+` / `-`) | Fed from sealed CE `12V 5A` brick via `ARD-04` `5.5×2.1 mm` barrel-to-screw adapter. |

---

## 2. TMC2209 Microstepping Jumpers on CNC Shield v3

Install jumper shunts underneath **both `X` and `Y` driver sockets**:
- **`M0` = ON** (jumper installed)
- **`M1` = ON** (jumper installed)
- **`M2` = OFF** (open!)
- Result for **TMC2209 v2.0** in standalone mode: **`1/16` microstepping** (interpolated to `1/256` by StealthChop2) → exact **`80.000 steps/mm`** (`0.0125 mm/step`), matching our CoreXY math!
- Align the driver's **`EN`** pin with **`EN`** printed on the CNC Shield v3 PCB (verify silkscreen twice — reversed insertion burns the driver!).
- Tune both trimpots to **`Vref = 0.85 V DC`** (`~0.95 A RMS`) with `12V` ON and motor cables unplugged.

---

## 3. Step-by-Step MP1584EN 5V Buck Setup (Mandatory for Reliable Servo Lift)

1. Connect `12V` (`+` red, `-` black) from the `ARD-04` DC barrel-to-screw adapter to **BOTH** the CNC Shield blue `12–36V` terminal AND the `MP1584EN` `IN+` / `IN-` pads.
2. **BEFORE connecting the MG90S servo**, power on the `12V 5A` brick and measure `OUT+` to `OUT-` on the `MP1584EN` with your multimeter.
3. Turn the tiny brass screw gently until the meter reads **`5.00 V DC`** (`4.95–5.10 V`).
4. Unplug `12V`. Connect:
   - `MG90S` **Red (`+5V`)** → `MP1584EN OUT+`
   - `MG90S` **Brown (`GND`)** → `MP1584EN OUT-` *(already shares common ground with Arduino/CNC Shield via `IN-`!)*
   - `MG90S` **Orange (`PWM`)** → CNC Shield **`Z+` (White signal pin = Uno `D11`)** via a 1-pin Dupont wire.

---

## 4. Flashing GRBL 1.1h + `grbl-servo` & `vpype` Profile

1. Download **`grbl-servo`** (e.g. `cprezzi/grbl-servo` or `robottini/grbl-servo`, GRBL 1.1h + RC servo on `D11`) and open it in **Arduino IDE**.
2. Apply the 4 lines from [`config_corexy_servo.h`](../firmware/axidraw_a2/arduino_cnc_shield_v3/config_corexy_servo.h):
   - Uncomment `#define COREXY`
   - Replace `HOMING_CYCLE_0` / `HOMING_CYCLE_1` so **only X & Y home** (removes Z homing!)
3. Select **Board: Arduino Uno**, pick the USB serial port, and click **Upload**.
4. Open **Universal Gcode Sender (UGS)** or **CNCjs** (`115200` baud) and paste [`grbl_settings_axidraw_a2.gcode`](../firmware/axidraw_a2/arduino_cnc_shield_v3/grbl_settings_axidraw_a2.gcode) to save all A2 `610 × 440 mm` limits and `80.000 steps/mm` into EEPROM.
5. Convert any SVG with `vpype-gcode` using:
   - Pen Up: `M3 S90` + `G4 P0.25`
   - Pen Down: `M3 S20` + `G4 P0.25`
   - *(Tip: connect the Arduino Uno via USB to a **Raspberry Pi** running **CNCjs** anytime later if you want Wi-Fi WebUI control!)*
