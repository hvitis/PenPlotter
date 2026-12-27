; =============================================================================
; 01_arduino_homing_and_servo_sweep.gcode — Safe First-Run Air Check (NO PEN)
; Controller: Arduino Uno R3 + CNC Shield v3 (GRBL 1.1h + grbl-servo on Z+/D11)
; Pen UP = M3 S90 (+ G4 P0.25) | Pen DOWN = M3 S20 (+ G4 P0.25)
; =============================================================================
$H
G21 ; Millimeters
G90 ; Absolute positioning
M3 S90 ; Safe pen-up position (servo lifted)
G4 P0.3

; Move to A2 center and cycle MG90S Z-cam 3 times
G0 X305.000 Y220.000
M3 S20
G4 P0.5
M3 S90
G4 P0.5
M3 S20
G4 P0.5
M3 S90
G4 P0.5
M3 S20
G4 P0.5
M3 S90
G4 P0.4

; Trace outer safe A2 Landscape perimeter in mid-air (Pen UP = M3 S90)
G0 X15.000 Y15.000
G0 X595.000 Y15.000
G0 X595.000 Y425.000
G0 X15.000 Y425.000
G0 X15.000 Y15.000

; Retract cantilever arm cleanly to home (0,0)
G0 X0.000 Y0.000
M3 S90
M2
