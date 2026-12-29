; =============================================================================
; grbl_settings_polargraph_a2.gcode — EEPROM Setup for Polargraph A2
; Controller: Arduino Uno R3 + CNC Shield V3 + 2x TMC2209 (M0=M1=ON, M2=OFF: 1/16)
; Motors:     2x NEMA 17 17HM15-0904S (0.9 deg) + GT2 20T pulleys (40 mm/rev)
; Firmware:   grbl_servo/grbl_polargraph_a2_uno.hex (GRBL 1.1h, X=left belt, Y=right belt)
; Paste into UGS / CNCjs (115200 baud) once after flashing.
; =============================================================================
$0=10        ; Step pulse duration (10 us, safe for TMC2209)
$1=255       ; CRITICAL: NEVER disable steppers (holds gondola on wall!)
$2=0         ; Step port invert mask
$3=2         ; Direction invert mask: try 2 first; TMC2209 may need 1 (see 01_dry)
$4=0         ; Step enable active-LOW (CNC Shield V3 + TMC2209)
$5=0         ; Limit pins unused
$10=1        ; Report Machine Position (MPos)
$11=0.010    ; Junction deviation (0.010 mm -> crisp technical lettering corners)
$12=0.002    ; Arc tolerance (mm)
$13=0        ; Report in millimeters
$20=0        ; Soft limits OFF (belt payouts are signed, 0,0 = carriage in dock)
$21=0        ; Hard limits OFF
$22=0        ; Homing cycle OFF (carriage seated in printed dock + Zero XY)
$30=255      ; Rocker scale: M3 S136 both pens up, S72 pen 1 down, S199 pen 2 down
$31=0        ; Rocker scale start (keep 0)
$32=0        ; Laser mode OFF (required so M3 Sxxx executes synchronously)
$100=160.000 ; Left belt X steps/mm  (400 * 16 / 40 mm = 0.00625 mm/step)
$101=160.000 ; Right belt Y steps/mm (400 * 16 / 40 mm = 0.00625 mm/step)
$102=100.000 ; Z nominal (unused; pens moved by the SG90 servo on D11/Z+)
$110=4200.0  ; Max belt speed X (70 mm/s = 11200 steps/s, well under 30 kHz cap)
$111=4200.0  ; Max belt speed Y (70 mm/s)
$120=180.0   ; Smooth acceleration X (180 mm/s^2 -> zero gondola pendulum swing)
$121=180.0   ; Smooth acceleration Y (180 mm/s^2)
$130=800.0   ; Nominal X travel
$131=800.0   ; Nominal Y travel
$132=20.0    ; Nominal Z travel
$$           ; Print EEPROM settings to verify
