# Polargraph A2 wiring

For: Arduino Uno compatible board, CNC Shield V3, 2 × BTT TMC2209 v1.3, LM2596S converter with display, SG90 or MG90S servo, 2 × 17HM15-0904S, sealed 12 V 2.5 A supply.

See it in 3D: [interactive guide, cable mode](../assets/polargraph3d/index.html#cables). Diagram: [polargraph_a2.svg](polargraph_a2.svg).

## 1. Every wire, in connecting order

Work with the 12 V supply unplugged from the wall.

| Cable | Wire | From | To |
| --- | --- | --- | --- |
| **1. 12 V** | red | DC jack + | WAGO +12 V |
| | black | DC jack − | WAGO GND |
| | red | WAGO +12 V | Shield 12–36 V terminal, + |
| | black | WAGO GND | Shield 12–36 V terminal, − |
| | red | WAGO +12 V | LM2596S IN+ |
| | black | WAGO GND | LM2596S IN− |
| **2. Left motor** | black, green | coil A | Shield X, pins 1 and 2 |
| | red, blue | coil B | Shield X, pins 3 and 4 |
| **3. Right motor** | black, green | coil A | Shield Y, pins 1 and 2 |
| | red, blue | coil B | Shield Y, pins 3 and 4 |
| **4. Servo** | red | servo + | LM2596S OUT+ (5.00 V) |
| | brown | servo − | LM2596S OUT− |
| | orange | servo signal | Shield Z+ signal pin (Uno D11) |
| **5. USB, 12 V plug** | USB | computer | Uno |
| | plug | 12 V supply | DC jack, always last |

Set the voltages (section 3) after cable 1 and before cables 2, 3 and 4.

Everything is on the front of the board, so left and right are simply what you see.

## 2. Checks that depend on your exact parts

**Motor coils.** Black/green and red/blue is the usual StepperOnline pairing, but I could not confirm it from a datasheet for this motor. Test it with nothing connected: touch two wires together and turn the shaft by hand. If it turns noticeably harder, those two are one coil. Put one coil on pins 1–2 and the other on 3–4.

**Servo signal pin.** GRBL 1.1 sends the servo signal on Uno pin D11. On CNC Shield V3.00 that pin is labelled Z+. Shield clones differ, so set the multimeter to continuity and check that the pin you want to use beeps to D11. If Z+ does not, try Z−.

**Servo wire.** The free loop uses thin silicone wire (AWG28). Keep the three colours, or label both ends.

**Driver direction.** Match EN on the TMC2209 with EN on the shield. A driver plugged in the wrong way round is destroyed at power-on.

## 3. Voltages to set before connecting motors and servo

1. Plug in 12 V. Motors, servo and USB stay disconnected.
2. Turn the LM2596S trimmer until the output reads **5.00 V** (4.95–5.10 V). Check with a multimeter, and make sure the display shows OUT and not IN.
3. Measure from the trimmer on each TMC2209 to GND and set **Vref = 1.05 V**, which gives 0.75 A RMS. The motor is rated 0.9 A. Check its temperature after the first hour, see below.
4. Unplug 12 V, wait a few seconds, then connect cables 2, 3 and 4.

Current formula for this driver (sense resistor 0.11 Ω): `I_rms = Vref × 0.71`. 

**Motor temperature.** The motors hold the carriage all the time, so they stay warm. The motor drawing allows up to 80 °C above the room at 0.9 A. Heat falls with the square of the current: at most about 56 °C above the room at 0.75 A (Vref 1.05 V), and about 25 °C at 0.5 A (Vref 0.70 V). PETG softens near 75–80 °C. If a motor case is above 50 °C after an hour (too hot to keep a finger on), set Vref to 0.70 V. The motors then still have more than 7 times the torque the worst point needs (calculated).

## 4. Jumpers and pins

| Function | Uno pin | Shield | Setting |
| --- | --- | --- | --- |
| Left belt | D2 step, D5 direction | X | M0 on, M1 on, M2 off: 1/16 step |
| Right belt | D3 step, D6 direction | Y | M0 on, M1 on, M2 off: 1/16 step |
| Motor enable | D8 | EN | `$1=255` keeps the motors holding the carriage |
| Servo signal | D11 | Z+ | `M3 S136` both pens up, `M3 S72` pen 1 down, `M3 S199` pen 2 down |
| Z and A sockets | | empty | |

400 steps × 16 ÷ 40 mm per turn = **160 steps/mm**, or 0.00625 mm per step.

TMC2209 can turn the motor the opposite way from A4988. If `01_dry.gcode` moves the wrong way, change `$3` (try 2, then 1, 0 or 3). Do not swap wires with the power on.

The servo values need the GRBL build in [`firmware/polargraph_a2/grbl_servo`](../firmware/polargraph_a2/grbl_servo/README.md). Plain GRBL 1.1 cannot drive a servo.

## 5. Rules that protect the electronics

- Never connect or disconnect a motor while 12 V is on. The voltage spike kills the driver.
- Do not power the servo from the Uno 5 V pin. Its current peaks reset the board.
- Switch on USB first and 12 V last. Switch off 12 V first.
- Hold the carriage or seat it in the dock before you switch 12 V off: without power the motors do not hold it.

## 6. Routing

- Motor leads run along the top edge of the board in cable clips, about 800 mm for the left motor and 490 mm for the right. The belts never reach the electronics or this edge.
- The servo lead leaves the carriage at its lower left post, hangs in a free loop of 1060 mm and climbs to the mast in the upper left corner. From there it follows the top edge to the tray. Calculated over the whole sheet: it stays at least 26 mm above the paper and at least 30 mm away from both pens.
- Fix the lead with ties at the carriage post and at the mast tip, so it never pulls on the servo plug.
- The USB cable and the 12 V lead go over the top edge and down behind the board, through the gap between the wall battens.
