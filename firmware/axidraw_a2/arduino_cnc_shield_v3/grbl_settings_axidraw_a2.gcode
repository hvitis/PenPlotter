; =============================================================================
; grbl_settings_axidraw_a2.gcode — EEPROM Setup for Arduino Uno + CNC Shield v3
; Machine:  A2-AxiDraw CoreXY Cantilever (610 x 440 mm ISO A2 Landscape)
; Firmware: GRBL 1.1h + grbl-servo (#define COREXY, Z homing disabled)
; Paste line-by-line into UGS / CNCjs console (115200 baud) after flashing!
; =============================================================================
$0=10        ; Step pulse length (10 us)
$1=255       ; Keep steppers energized between moves (holds A2 cantilever rock-steady!)
$2=0         ; Step port invert mask
$3=2         ; Direction invert mask (flip bit 0/1 if X or Y moves backwards!)
$4=0         ; Step enable active-LOW (standard CNC Shield v3 + TMC2209)
$5=1         ; Limit pins INVERTED = 1 (required for fail-safe KW11 NC switches!)
$10=1        ; Report Machine Position (MPos)
$11=0.010    ; Junction deviation (mm)
$12=0.002    ; Arc tolerance (mm)
$13=0        ; Report in millimeters
$20=1        ; Soft limits ENABLED (protects 610 x 440 mm A2 travel!)
$21=0        ; Hard limits disabled (rely on homing + soft limits)
$22=1        ; Homing cycle ENABLED ($H)
$23=3        ; Homing dir invert: Home to X-Min (left pedestal) & Y-Min (arm retracted)
$24=400.0    ; Homing locate feed rate (mm/min)
$25=1800.0   ; Homing search seek rate (mm/min)
$26=250      ; Homing debounce delay (ms)
$27=3.000    ; Homing switch pull-off distance (mm)
$30=255      ; Max servo PWM scale (M3 S0..S255)
$31=0        ; Min servo PWM scale
$32=0        ; Laser mode OFF (required so M3 Sxx executes cleanly during pen up/down!)
$100=80.000  ; X steps/mm (200 * 16 / 40 mm -> 0.0125 mm/step, M0=ON M1=ON M2=OFF)
$101=80.000  ; Y steps/mm (200 * 16 / 40 mm -> 0.0125 mm/step, M0=ON M1=ON M2=OFF)
$102=100.000 ; Z nominal (unused — Z handled by D11 servo)
$110=10000.0 ; X max rate (mm/min)
$111=9000.0  ; Y max rate (mm/min)
$120=1000.0  ; X acceleration (mm/sec^2 — smooth zero-ringing cantilever motion)
$121=900.0   ; Y acceleration (mm/sec^2)
$130=610.000 ; X max travel (mm — full ISO A2 Landscape width 594 + 16 mm margin)
$131=440.000 ; Y max travel (mm — full ISO A2 Landscape depth 420 + 20 mm margin)
$132=20.000  ; Z nominal travel
$$           ; Print all saved EEPROM settings to verify!
