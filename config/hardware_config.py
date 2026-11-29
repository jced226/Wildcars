"""Assign pins, ports and servo positions after hardware selection."""

DRIVE_PORT = None
LIDAR_PORT = None
START_BUTTON_PIN = None
EMERGENCY_STOP_PIN = None
GRIPPER_SERVO_PIN = None
# BCM numbering, matching AngularServo(18) in the team bench test.
# GPIO18 corresponds to physical pin 12 on the 40-pin header.
SCHOOL_FLAG_SERVO_PIN = 18

# Initial values from the example. Calibrate the raised angle on the mechanism.
SCHOOL_FLAG_MIN_ANGLE = 0
SCHOOL_FLAG_MAX_ANGLE = 180
SCHOOL_FLAG_RAISED_ANGLE = 180
SCHOOL_FLAG_MIN_PULSE_WIDTH = 0.001
SCHOOL_FLAG_MAX_PULSE_WIDTH = 0.002
