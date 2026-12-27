// =============================================================================
// config_corexy_servo.h — Required config.h Overrides for GRBL 1.1h + grbl-servo
// Controller: Arduino Uno R3 + Moduł Shield CNC V3 (ATmega328P)
// Machine:    A2-AxiDraw CoreXY Cantilever (610 x 440 mm, MG90S Servo on D11 / Z+)
//
// Instructions:
//   1. Clone grbl-servo (GRBL 1.1h with RC servo PWM on D11, e.g. robottini/grbl-servo
//      or cprezzi/grbl-servo) into Arduino/libraries/grbl/.
//   2. Enable / verify the 4 blocks below inside grbl/config.h.
//   3. Flash to Arduino Uno via Arduino IDE (115200 baud), then send
//      grbl_settings_axidraw_a2.gcode in UGS / CNCjs!
// =============================================================================

// 1. Enable CoreXY kinematics (Delta_A = Delta_X + Delta_Y, Delta_B = Delta_X - Delta_Y)
#define COREXY

// 2. Enable variable spindle PWM on Arduino Pin D11 (labeled "Z+" on CNC Shield v3.00!)
//    Used by grbl-servo to drive the MG90S 50 Hz RC servo via M3 S0..S255!
#define VARIABLE_SPINDLE

// 3. CRITICAL: Disable Z-axis homing! There is NO Z stepper or Z limit switch —
//    pen lift is handled by the MG90S servo, so home X and Y together directly:
#undef HOMING_CYCLE_0
#undef HOMING_CYCLE_1
#define HOMING_CYCLE_0 ((1<<X_AXIS)|(1<<Y_AXIS))

// 4. Recommended servo pulse mapping in spindle_control.c (grbl-servo):
//    M3 S20 -> ~1050 us (Pen DOWN — cam clear by 2.0 mm, pure gravity float!)
//    M3 S90 -> ~1900 us (Pen UP   — cam lifts Z-slider +11 mm cleanly!)
//    Verify direction on first test WITHOUT pen installed!
