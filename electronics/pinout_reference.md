# MKS DLC32 v2.1 Pinout, Jumper & Vref Reference

Companion document to [wiring_schematic.svg](wiring_schematic.svg) and [fluidnc_config_a3.yaml](../firmware/fluidnc_config_a3.yaml).

---

## 1. ESP32 / 74HC595 `I2SO` Pin Assignment

The **MKS DLC32 v2.1** expands step/direction pins through an onboard `74HC595` shift register driven by the ESP32 I2S bus:

| Function | FluidNC Pin Identifier | Hardware Connector | Notes |
| --- | --- | --- | --- |
| I2SO Clock (`BCK`) | `gpio.16` | Internal | Fixed on PCB |
| I2SO Serial Data (`DATA`) | `gpio.21` | Internal | Fixed on PCB |
| I2SO Latch (`WS`) | `gpio.17` | Internal | Fixed on PCB |
| Shared Driver Enable | `i2so.0:high` | All sockets (`EN`) | Active-low on TMC2209 (`:high` matches FluidNC inverter convention for DLC32 v2.1; verify motors hold torque after `$X`) |
| **CoreXY Motor A (X Socket)** STEP | `i2so.1` | `J-X` (Rear-Left NEMA 17) | Lower GT2 Belt plane (`Z = 62 mm`) |
| **CoreXY Motor A (X Socket)** DIR | `i2so.2` | `J-X` | Flip polarity in YAML (`:low`) if reversed |
| **CoreXY Motor B (Y Socket)** STEP | `i2so.5` | `J-Y` (Rear-Right NEMA 17) | Upper GT2 Belt plane (`Z = 70 mm`) |
| **CoreXY Motor B (Y Socket)** DIR | `i2so.6` | `J-Y` | Flip polarity in YAML (`:low`) if reversed |
| **Spare Z Socket** STEP / DIR | `i2so.3` / `i2so.4` | `J-Z` (**Empty in v1**) | Reserved for future v3 rotary brush angle or carousel |
| **Z Pen Lifter Servo (`MG90S`)** PWM | `gpio.22` | `Probe` / `S` pin (`+5V`, `GND`, `SIG`) | `50 Hz`, `1000–1950 µs` (`rc_servo` maps `Z = 0..14 mm`) |
| **X-Min Homing Endstop** | `gpio.36:low` | `X-` header (`SIG` + `GND`) | Wire **COM → GND**, **NC → SIG** |
| **Y-Min Homing Endstop** | `gpio.35:low` | `Y-` header (`SIG` + `GND`) | Wire **COM → GND**, **NC → SIG** |

> **Check your board silkscreen!** Some MKS DLC32 v2.1 clones swap the `Probe` vs `TTL/Servo` 3-pin silkscreen label. Always confirm `+5V`, `GND`, and `IO22` with a multimeter before plugging in the MG90S servo.

---

## 2. TMC2209 Microstepping Jumpers & Orientation

1. **Driver Orientation**: Align the driver's **`EN`** pin with the **`EN`** label on the MKS DLC32 socket (potentiometer screw facing away from the ESP32 side on standard v2.1 boards — verify silkscreen `DIR / STEP / EN / GND / VM` pin-by-pin!).
2. **Microstep Jumpers** (under both `X` and `Y` driver sockets):
   - **`MS1` = ON (jumper installed)**
   - **`MS2` = ON (jumper installed)**
   - **`MS3` = OFF (open)**
   - Result: **1/16 microstepping** (interpolated internally to 1/256 by StealthChop2) → with `20T` GT2 pulley (`40 mm/rev`), `200 × 16 / 40 =` **`80.000 steps/mm`** (`0.0125 mm` per microstep).
3. **Current Limit (`Vref`) Calculation** (standard `0.11 Ω` sense resistors on BIGTREETECH/MKS/FYSETC TMC2209 v2.0 boards):

$$I_{\text{RMS}} = \frac{V_{\text{ref}} \times 1.77}{2.5}$$

For a `1.5 A` rated **17HS4401** NEMA 17 stepper running cool on a desktop frame (`~65%` rated current = `0.95 A RMS`):

$$V_{\text{ref}} = \frac{0.95 \times 2.5}{1.77} \approx \mathbf{0.85\text{ V DC}}$$

> Measure `Vref` with the **12V DC brick plugged in** and **motor cables unplugged**, probing between `GND` (black probe on DC negative or heatsink-free GND pin) and the **metal trim-pot screw** (red probe, ceramic screwdriver preferred!). Adjust gently in `±0.02 V` increments.

---

## 3. Identifying NEMA 17 Coil Pairs (Multimeter Check)

If you use a third-party stepper cable, never trust wire colors blindly:
1. Set multimeter to continuity / `Ω` resistance.
2. Probe pairs of pins on the motor connector:
   - Two wires showing **`~1.8–2.5 Ω`** (beep) = **Coil 1 (`1A` and `1B`)**.
   - The other two wires showing **`~1.8–2.5 Ω`** (beep) = **Coil 2 (`2A` and `2B`)**.
3. Insert Coil 1 into pins `1-2` and Coil 2 into pins `3-4` of the `J-X` / `J-Y` JST-XH header.

---

## 4. Power Rail Safety (240V Polish Grid)

- Use **only** a CE-certified sealed **100–240V AC → 12V DC 5A (60W)** desktop brick with **CEE 7/16 Europlug** and `5.5 × 2.1 mm` **center-positive** barrel connector.
- Total worst-case current draw:
  - 2× NEMA 17 @ `0.95 A` RMS ≈ `1.9 A` peak (much lower at `12V` chopper average ≈ `1.0–1.2 A`)
  - ESP32 + Wi-Fi ≈ `0.25 A`
  - MG90S servo peak stall ≈ `0.55 A`
  - **Total ≈ `2.0 A` continuous**, leaving > `2.5×` safety margin on the `5A` brick!
- Always **unplug the 12V barrel plug** before touching stepper driver sockets, motors, or endstop jumpers.
