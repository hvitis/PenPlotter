; =============================================================================
; 01_homing_and_z_servo_sweep.gcode — Safe First-Run Air Check (NO PEN)
; Purpose: Verify X/Y CoreXY directions, soft limits, and MG90S Z-cam travel.
; Machine: A1-Plot CoreXY v1 (440 x 320 mm, FluidNC GRBL 1.1)
; =============================================================================
$H
G21 ; Millimeters
G90 ; Absolute positioning
G0 Z10.000 ; Safe pen-up position

; Move to workspace center and cycle Z-cam 3 times
G0 X220.000 Y160.000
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

; Trace outer safe A3 framing perimeter in mid-air (Z=10)
G0 X20.000 Y20.000
G0 X420.000 Y20.000
G0 X420.000 Y300.000
G0 X20.000 Y300.000
G0 X20.000 Y20.000

; Return to origin parked safely
G0 X0.000 Y0.000
M2
