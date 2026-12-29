# v3 Polargraph A2: builder manual

A wall-mounted plotter for white lettering and technical drawings on dark A2 paper (594 × 420 mm, edge to edge). Two motors move the carriage on belts, and it changes between two pens by itself. Everything sits on the front of the board. Parts cost about 507 PLN new ([list](../bom/polargraph_a2/BOM_Poland.md)).

![Finished plotter](images/polargraph_a2/wall.jpg)

**Build it with the pictures:**
- [Interactive 3D guide](../assets/polargraph3d/index.html): play the build, turn the model, follow each cable. Run `./serve.sh` first, it does not open from a plain file.
- Film: [English](images/polargraph_a2/build_en.mp4), [Polish](images/polargraph_a2/build_pl.mp4), 2 minutes.
- [Checklist, 10 steps](../polargraph-a2-instructions.html) and [wiring table](../electronics/polargraph_a2_pinout_reference.md).

## 1. What decides accuracy at this size

These numbers are calculated or simulated. They are not measurements of a finished machine.

| Cause | Before | Now | How |
| --- | ---: | ---: | --- |
| Motor spacing and sheet position, measured by hand | 2.12 mm | 0.36 mm | `calibrate.py`, median largest error of 120 simulated builds; 9 in 10 were under 0.53 mm |
| Belt sag and stretch, not corrected | 0.26 mm | 0.00 mm | `plot.py` computes both at every point, if the weight and belt stiffness match |
| Pen loose in its sleeve | 0.30 mm | 0.00 mm | a sprung tongue presses each pen into a V |
| Second pen lands beside the first | depends on the build | about 0.1 mm | `05_pens` scales read to 0.1 mm, `calibrate.py --pen2` |
| Start point set by eye on a cross | your eye | repeatable | printed dock |
| Step size | 0.0125 mm | 0.00625 mm | 0.9° motors, 160 steps/mm |

What stays outside these figures: how well you read the ruler, a board that is not flat, belts that slip in a clamp and paper that shrinks or grows with humidity. Expect a few tenths of a millimetre on a good build.

**Why the board is 1080 × 890 mm.** The motor spacing (1000 mm) and the height above the sheet (300 mm) decide accuracy, and they did not change: a belt error reaches the pen at most 1.36 times larger. The board is only as big as those distances, the two weight channels and the dock need. A smaller board would mean lower or closer motors, and slacker belts in the corners of the sheet.

**Two pens at one point.** The pens lean 18° to the left and right, and both tips meet on the axis that the belt arms turn on. So both write at the same machine position, whichever way the carriage turns. A bump of 0.1 mm under a pen shifts its line by only 0.03 mm.

**Weight.** The carriage weighs about 375 g. Twelve large washers sit low in its deck, so the high pens and servo do not tip it off the board. With a pen pressing at 0.2 N the feet still press on the board with about 0.3 N (calculated). Do not leave washers out, and do not lean the board less than 8°.

**Torque.** The motors have more than 20 times the torque that the worst point needs. Steps are lost only if something jams.

**Why not faster.** White gel ink needs a slow, even line, so drawing runs at 12 mm/s and travel at 55 mm/s. The motors could do more, but the ink could not.

## 2. Board

![Sizes](images/polargraph_a2/layout.svg)

| Item | Value |
| --- | --- |
| Board | 1080 × 890 × 12 mm, flat, no cut-outs |
| Motor shafts | (40, 45) and (1040, 45) mm from the top-left corner |
| Sheet | X 243–837, Y 345–765 |
| Dock, pen position | (540, 807), 42 mm below the sheet |
| Electronics tray | 160 × 90 mm, centre at (540, 65) |
| Mast | upper left, bar at X 106–115, Y 49; holds the servo lead 160 mm in front of the board |
| PVC channels | 40 × 40 × 800 mm, centred at X = 28.6 and 1051.4, from Y 86 to 886 |
| Paper surround | 754 × 580 mm, X 163–917, Y 265–845, same thickness as the sheet |
| Catch strips | two of 360 × 12 × 15 mm at Y 872, left and right of the dock |
| Lean | 8°, with 20 mm behind the top edge and 145 mm behind the bottom |

Nothing sticks out behind the board. The top batten sits 80 mm below the top edge, where the gap is 31 mm. The spacers at the bottom, 840 mm below the top edge, are 138 mm long. Leave an 80 mm gap in the top batten left of the centre (X 350–430) for the USB cable and the 12 V lead. The loaded board weighs about 10 kg. Use anchors made for your type of wall and add a stop that keeps the board from being lifted off.

## 3. Printed parts

Open [`Polargraph_A2_A1_PETG.3mf`](../cad/polargraph_a2/bambu_a1/Polargraph_A2_A1_PETG.3mf). PETG, 0.20 mm Strength profile, no supports, already sliced:

| Plate | Parts | Filament | Time |
| --- | --- | ---: | ---: |
| 1 | chassis, V holder, 2 swivels, 2 sleeves, 2 collars, rocker, spacer, 2 sleds, dock | 132.3 g | 8 h 55 min |
| 2 | electronics tray, 2 motor brackets, mast | 135.2 g | 8 h 15 min |

Print plate 1 first and try a pen in each sleeve. It should slide with light pressure and not wobble. Do not sand the sleeves. For another barrel, measure it and run:

```bash
python3 cad/polargraph_a2/parts.py --barrel 9.2
```

## 4. Assembly

The film and the 3D guide show each move. Order and points to watch:

1. **Motors.** Work on the bench. Screw each motor to `mount.stl` with four M3×8 countersunk screws from the inside. Fit the pulley with its hub toward the motor, belt groove centre 16.5 mm from the motor face, grub screw on the flat of the shaft. The same bracket fits left and right: turn it so that its walls face up and outward. Then screw it to the board through the three deep holes with 4×16 screws.
2. **Front.** Channels, paper surround, dock, two catch strips, mast at the upper left.
3. **Tray.** At the top centre. Uno, shield, jumpers M0 and M1 (M2 empty), drivers with EN at EN, converter, two WAGO connectors.
4. **Cable 1, 12 V.** Supply unplugged. Jack to WAGO, WAGO to shield and converter.
5. **Voltages.** 12 V on, motors and servo not connected: converter 5.00 V, Vref 1.05 V. 12 V off.
6. **Cables 2 and 3, motors.** Left motor to X, right motor to Y. One coil on pins 1–2, the other on 3–4.
7. **Carriage.**
   - Stick on the PTFE pads. Put 3 washers M10 (30 mm wide) in each of the four pockets, each stack held by one M3×8 with a wide washer.
   - Lower arm with its 6808 bearing, spacer, upper arm upside down, V holder with two M3×12.
   - Two sleeves with two M3×12 each. The servo lies on its side, shaft toward the pens, held by two cable ties.
   - Power the servo, send `M3 S136`, and only then push the rocker on so that it is level. Fix it with the small horn screw.
   - Pens in, tips on the paper. Clamp each collar 60 mm above the tip, measured along the pen, so that both pens lift by the same amount (about 8 mm). Elastic loops go from the sleeve screws to the collars and pull the pens down.
8. **Belts.** Fold each 1.5 m belt back inside its arm and clamp it. The other end goes on the sled. Nine M10 washers in each channel, about 135 g with the sled. Weigh the finished carriage with both pens. If it is not 375 g, create `firmware/polargraph_a2/machine.json` with the real value, for example `{"carriage_kg": 0.392}`. The calibration keeps it.
9. **Cable 4, servo.** Red to OUT+, brown to OUT−, orange to the Z+ signal pin. Use the thin silicone wire for the 1060 mm free loop between the carriage post and the mast.
10. **Cable 5, USB**, then hang the board. The 12 V plug goes in last.

![Carriage](images/polargraph_a2/carriage.jpg)

## 5. First start

1. Flash [`grbl_polargraph_a2_uno.hex`](../firmware/polargraph_a2/grbl_servo/README.md). It is GRBL 1.1h with servo support and three rocker positions. Plain GRBL and `cprezzi/grbl-servo`, which this manual named before, do not move a servo. The build compiles, but it has not run on a real board yet, so test it with the pens capped.
2. Send [`grbl_settings_polargraph_a2.gcode`](../firmware/polargraph_a2/grbl_settings_polargraph_a2.gcode). `$$` should show `$1=255`, `$100=160`, `$101=160`.
3. **Set the start point the same way every time:** seat the carriage in the dock, switch 12 V on, reset the Uno. When 12 V comes on, the motor settles on the nearest of its natural positions, 0.4 mm of belt apart. The dock puts it close enough to pick the same one each time.
4. Run `01_dry.gcode` without pens. If a belt goes the wrong way, change `$3` (TMC2209 may need 1 instead of 2). Do not swap wires.
5. Test the rocker: `M3 S136` both pens up, `M3 S72` left pen down, `M3 S199` right pen down. If the sides are swapped, add `--pen1-down 199 --pen2-down 72` to `plot.py`.
6. Run `03_return.gcode`. Each cross is drawn from two sides. If the lines do not meet, something is loose: clamp, grub screw, sleeve or V holder.

## 6. Calibration

1. Plot `02_grid.gcode` with a 0.3 mm pen on spare paper.
2. Measure between the numbered marks with a steel rule and fill in [`distances.csv`](../firmware/polargraph_a2/distances.csv): 12 distances and 4 gaps to the paper edge. The two diagonals matter most.
3. Run:

```bash
cd firmware/polargraph_a2
python3 calibrate.py                                    # writes machine.json
python3 plot.py 02_grid.svg my_grid.gcode --preset fineliner
```

4. Plot `my_grid.gcode` and measure again. `plot.py` now loads `machine.json` by itself for every job.

`calibrate.py` warns when a reading does not fit the others. Measure that one again.

If a small, uneven error remains, enter the leftover shift of each of the 25 crosses in `measurements.csv` and add `--map measurements.csv`.

**Second pen.** Do this after the wall calibration. Compile and plot `05_pens.svg` with both pens. On the top scale and on the left scale, find the number where the two lines meet best. If they are +3 and −2:

```bash
python3 calibrate.py --pen2 3 -2
```

This stores +0.3 mm and −0.2 mm in `machine.json`. Plot `05_pens` again: the crosses and circles, half from each pen, should close. Repeat after you change a pen.

**The supplied `.gcode` files assume a perfect wall.** After calibration, make your own from the `.svg` files.

**Belt stiffness.** The default, 10 kN, comes from published GT2 measurements. To check yours, hang 1 kg on 1 m of belt: it should get about 1 mm longer.

## 7. Your own drawings

Export an SVG of 594 × 420 mm with strokes only, no fills, text converted to single lines.

```bash
python3 firmware/polargraph_a2/plot.py my_guide.svg my_guide.gcode                        # everything with pen 1
python3 firmware/polargraph_a2/plot.py my_guide.svg my_guide.gcode --pen2 '#ffc531'       # this stroke colour with pen 2
python3 firmware/polargraph_a2/plot.py my_guide.svg my_guide.gcode --double-pass          # stronger white
```

`--pen2` takes one or more stroke colours, separated by commas. You can also mark a stroke or a group with `data-pen="2"`. All of pen 1 is drawn first, then all of pen 2.

Leave empty frames where the QR codes will be glued. `plot.py` draws from top to bottom and waits when a foot would cross ink younger than 25 s. The `04_detail` test sheet takes about 32 minutes.

## 8. Rebuilding the model, the film and the 3D guide

```bash
cad/polargraph_a2/build_cad.sh          # STL files, .3mf plates, 3D guide data
cad/polargraph_a2/build_cad.sh --film   # also renders the film, takes about 20 minutes
python3 tests/verify_polargraph.py      # checks geometry, firmware, plates, parts list and links
```
