; =============================================================================
; 01_homing_and_z_servo_sweep.gcode — Safe First-Run Air Check (NO PEN)
; Machine: A2-AxiDraw CoreXY Cantilever (610 x 440 mm, FluidNC GRBL 1.1)
; =============================================================================
$H
G21 ; Millimeters
G90 ; Absolute positioning
G0 Z10.000 ; Safe pen-up position

; Move to A2 center and cycle MG90S Z-cam 3 times
G0 X305.000 Y220.000
G1 Z0.000 F1500
G4 P0.5
G0 Z10.000
G4 P0.5
G1 Z0.000 F1500
G4 P0.5
G0 Z10.000
G4 P0.5
G1 Z0.000 F1200
G4 P0.5
G0 Z10.000

; Trace outer safe A2 Landscape perimeter in mid-air (Z=10)
G0 X15.000 Y15.000
G0 X595.000 Y15.000
G0 X595.000 Y425.000
G0 X15.000 Y425.000
G0 X15.000 Y15.000

; Retract cantilever arm cleanly to home (0,0)
G0 X0.000 Y0.000
M2
