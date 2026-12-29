# GRBL 1.1h for the two-pen rocker

`grbl_polargraph_a2_uno.hex` is ready to flash on an Arduino Uno R3 (ATmega328P, 115200 baud). It is GRBL 1.1h
from [vankesteren/grbl-servo](https://github.com/vankesteren/grbl-servo), branch `servo`, commit
`478583c245b2ce7780f3fe04e84abf4c8e778715`, plus `polargraph_a2_servo.patch`. The licence is GPLv3 (`COPYING`).

The patch changes two things in `grbl/spindle_control.c`:

- the servo range is 1.02–2.05 ms instead of 0.5–1.15 ms,
- reset, `M5` and `M2` move the rocker to 1.54 ms, so **both pens go up**; the original drives the servo to an end stop.

Belts, planner and settings are plain GRBL.

| Command (needs `$30=255`, `$31=0`, `$32=0`) | Pulse | Rocker |
|---|---|---|
| `M3 S136`, `M5`, reset | 1.54 ms | level, both pens up 8 mm |
| `M3 S72` | 1.28 ms | pen 1 (left) on paper |
| `M3 S199` | 1.79 ms | pen 2 (right) on paper |

If your servo turns the other way, swap the pens in `plot.py`: `--pen1-down 199 --pen2-down 72`.

One timer step is 64 µs, about 6° of rocker. It equals 16 units of S, so change S in steps of 16.

## Flash the ready file

```bash
avrdude -c arduino -p m328p -b 115200 -P /dev/cu.usbmodemXXXX -U flash:w:grbl_polargraph_a2_uno.hex:i
```

XLoader (Windows) and the "Upload hex" function of most G-code senders also work. An Uno clone with a CH340 chip
appears as `/dev/cu.usbserial-XXXX`, and an old bootloader needs `-b 57600`.

## Or build it yourself

```bash
git clone -b servo https://github.com/vankesteren/grbl-servo.git && cd grbl-servo
git checkout 478583c245b2ce7780f3fe04e84abf4c8e778715
git apply /path/to/polargraph_a2_servo.patch
arduino-cli compile -b arduino:avr:uno --library grbl grbl/examples/grblUpload
arduino-cli upload -b arduino:avr:uno -p /dev/cu.usbmodemXXXX grbl/examples/grblUpload
```

The build was compiled with arduino:avr 1.8.8. It has not been run on a real servo yet: on the first start keep the
pens capped and check the three commands above.
