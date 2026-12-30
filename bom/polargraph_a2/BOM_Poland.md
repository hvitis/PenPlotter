# Bill of materials: v3 Polargraph A2

Machine-readable list: [bom.csv](bom.csv). Total about **510.70 PLN** new.

Prices are estimates for planning, not quotes. Shop prices were checked in December 2026 for the drivers, the converter, the 12 V supply, the WAGO connectors and the M10 washers (OBI, 24.99 PLN per kg). I found no Polish price for the 6808 ZZ bearing, so 18 PLN each is a guess. Everything else is a typical retail price. Postage is not included.

**Changed on 29 December 2026** (everything on the front, two pens): board 1080 × 890 mm, bearings **6808 instead of 6804**, M10 instead of M6 washers, thin silicone wire for the servo loop. Do not buy 6804 bearings.

## Cost by group

| Group | IDs | PLN | Notes |
| --- | --- | ---: | --- |
| Board, wall cleats and PVC channels | `PG01–PG04` | 89.00 | 12 mm board without cut-outs |
| Belts, pulleys, bearings | `PG05–PG07` | 67.00 | GT2 with glass-fibre core, 2 × 6808 |
| Motors | `PG08` | 118.00 | €27.70 a pair in your cart, at about 4.25 PLN/EUR |
| Controller, drivers, servo | `PG09–PG11` | 79.00 | Uno, CNC Shield V3, 2 × TMC2209 |
| 12 V supply and 5 V converter | `PG12–PG13` | 56.00 | Sealed 30 W supply, LM2596S with display |
| Cables and connectors | `PG17` | 36.00 | Everything the five cables need |
| Fasteners, ballast, skids | `PG14–PG15` | 47.00 | M10 wide washers as weights |
| Printed parts | `PG16` | 18.70 | 327 g PETG, two A1 plates |
| **Total** | `PG01–PG17` | **510.70 PLN** | |

## Full list

| ID | Item | Specification | Qty | Unit PLN | Total PLN | Search in Polish shops |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `PG01` | Flat backing panel | 1080 × 890 × 12 mm smooth MDF or chipboard + HDF face, no cut-outs | 1 pc | 38.00 | 38.00 | `płyta wiórowa 12 mm formatka na wymiar Castorama Leroy Merlin` |
| `PG02` | Wall mounting cleats | 2 × 800 mm pine battens (28×48 mm) planed to 8° + anti-lift latch; 20 mm gap at the top, 145 mm at the bottom | 1 set | 18.00 | 18.00 | `łata sosnowa strugana 28x48 mm 2m` |
| `PG03` | Wall fixings | Allowance only • select anchors for actual wall and ~10 kg load | 1 set | 15.00 | 15.00 | `kołki rozporowe do ściany mocowanie listwy` |
| `PG04` | PVC counterweight channels | 1 × 2 m PVC cable trunking 40×40 mm cut into two 800 mm lanes | 1 pc | 18.00 | 18.00 | `kanał kablowy elektroinstalacyjny 40x40 mm 2m` |
| `PG05` | Open GT2 belt | 6 mm wide fibreglass core • two continuous 1.5 m lengths | 3 m | 6.00 | 18.00 | `pasek zębaty GT2 6 mm zbrojony włóknem szklanym` |
| `PG06` | Aluminum GT2 pulleys | GT2 20T • 5 mm bore • 6 mm belt • M3 grub screws | 2 pc | 6.50 | 13.00 | `koło zębate GT2 20T otwór 5 mm pasek 6 mm` |
| `PG07` | Coaxial pivot bearings | 6808 ZZ (61808-2Z) • 40×52×7 mm • 6808 2RS also fits | 2 pc | 18.00 | 36.00 | `łożysko kulkowe 6808 ZZ 61808 2Z 40x52x7` |
| `PG08` | 0.9° NEMA 17 steppers | StepperOnline 17HM15-0904S • 0.9° (400 steps) • 36 N·cm • 0.9 A • 40 mm body • 5 mm shaft • 4 wires | 2 pc | 59.00 | 118.00 | `17HM15-0904S silnik krokowy 0.9` |
| `PG09` | Controller board | Arduino Uno R3 compatible (ATmega328P) with USB-B cable | 1 pc | 20.00 | 20.00 | `moduł zgodny z Arduino Uno R3 ATmega328 kabel USB` |
| `PG10` | CNC Shield V3 + 2× TMC2209 | CNC Shield V3 with jumpers + 2 × BTT TMC2209 v1.3 with heatsinks | 1 set | 50.00 | 50.00 | `BIGTREETECH TMC2209 v1.3 + CNC Shield V3 Arduino Uno` |
| `PG11` | Pen switching micro servo | SG90 9 g • 1.8 kg·cm • 5 V PWM • double-ended horn (MG90S also fits) | 1 pc | 9.00 | 9.00 | `serwo mikro SG90 9g 180 stopni` |
| `PG12` | Sealed 12 V 2.5 A supply | CE 230 V → 12 V DC 2.5 A (30 W) • 5.5×2.1 mm plug • centre (+) | 1 pc | 34.00 | 34.00 | `zasilacz justPi 12V 2.5A wtyk DC 5.5/2.1` |
| `PG13` | 5 V converter and DC jack | LM2596S step-down module with voltage display + DC 5.5/2.1 jack with screw terminals | 1 set | 22.00 | 22.00 | `przetwornica step down LM2596S z wyświetlaczem gniazdo DC 5.5/2.1 zaciski śrubowe` |
| `PG14` | Fasteners & steel ballast | 30 M10 wide washers 10.5×30×2.5 mm, DIN 9021 (12 carriage + 18 counterweights, 370 g) • 8 M3×8 countersunk ISO 10642 / DIN 7991 (motors, not longer) • 4 M3×8 + 4 wide M3 washers (ballast) • 6 M3×12 (sleeves + holder) • 4 M3×16 + nuts (belts + collars) • 2 M4×30 and 2 M6×35 countersunk + nuts • 11 wood screws 4×16 • 12 wood screws 3.5×12 | 1 set | 32.00 | 32.00 | `podkładki poszerzane M10 10.5x30 DIN 9021 śruby stożkowe M3 M4 M6` |
| `PG15` | PTFE skids & surround | 3× Ø10×1 mm PTFE pads + thin elastic + ties + low-tack tape + surround card | 1 set | 15.00 | 15.00 | `ślizgi PTFE 1 mm taśma malarska low tack gumka kapeluszowa` |
| `PG16` | PETG filament (2 A1 plates) | 327.49 g sliced across 17 parts (allow 340 g @ 55 PLN/kg) | 0.34 kg | 55.00 | 18.70 | `filament PETG 1.75 mm` |
| `PG17` | Cable and connector kit | 2 × WAGO 221-413 • 1 m of 4-core 0.22–0.5 mm² • 1 m of 2×0.75 mm² red/black • 3 × 1.3 m thin silicone wire AWG28 (free servo loop) • 100 cm servo extension • 4-pin and 1-pin Dupont housings • heat-shrink • 10 cable clips + ties | 1 set | 36.00 | 36.00 | `WAGO 221-413 przewód 4x0.22 linka przewód silikonowy 28AWG przedłużacz serwa 100 cm dupont` |

## Cable lengths

| Cable | Length needed | What to buy |
| --- | --- | --- |
| Left motor to X | about 800 mm | The motor has about 300 mm of lead. Extend by 550 mm of 4-core. |
| Right motor to Y | about 490 mm | Extend by 250 mm of 4-core. |
| Servo, free loop | 1060 mm + 60 mm on the carriage | 3 × 1.3 m of AWG28 silicone wire. It is light and soft, so it does not pull the carriage. |
| Servo, along the board | about 920 mm | 100 cm servo extension. |
| 12 V on the tray | about 1 m in total | 2 × 0.75 mm², red and black. |
| USB and the 12 V supply | 1.1 m down to the bottom of the board | If the supply lead does not reach your socket, buy a 5.5/2.1 mm extension. |

Solder the thin motor wires and cover each joint with heat-shrink. WAGO 221 connectors are meant for the thicker 12 V wires.

## What not to downgrade

- **Motors.** Do not use 28BYJ-48. Its gearbox has 0.17–0.33 mm of play at the belt every time the direction changes, which is visible in 2 mm lettering. Any 1.8° NEMA 17 works too, but then set `$100` and `$101` to 80 and `STEPS = 80` in `plot.py`.
- **Drivers.** TMC2209 is quieter and smoother than A4988. With A4988, fit all three jumpers (M0, M1, M2) for 1/16 step.
- **Belt.** Use GT2 with a glass-fibre core. Plain rubber stretches much more than the correction assumes.

## Pens for the 10 mm sleeves

The carriage holds two pens with the same barrel, for example white and a colour, or white in two widths. Pens are not in the total.

- Uni-ball Signo Broad UM-153 white: 10.0 mm, fits as printed.
- Sakura Gelly Roll white: 9.2 mm. Re-export with `parts.py --barrel 9.2`.
- Posca PC-1MR: 10.6 mm. Re-export with `parts.py --barrel 10.6`.

Each sleeve grips the barrel with a spring, so give `--barrel` the measured diameter without adding clearance.
