"""Servo target calculation compatible with the team's bench test.

This function calculates a target without opening GPIO or waiting for movement.
servo.angle represents the last requested target rather than measured position.
"""

from config.hardware_config import SCHOOL_FLAG_RAISED_ANGLE


def flag_raising(Raise_flag, current_angle, raised_angle=SCHOOL_FLAG_RAISED_ANGLE):
    """Return the raised target, or None when no new command is needed.

    Raise_flag accepts True/False or 1/0. False retains the current position.
    initial_angle=None is valid and allows the first raise request.
    """
    if Raise_flag not in (0, 1):
        raise ValueError("Raise_flag must be True/False or 1/0")
    if Raise_flag and current_angle != raised_angle:
        return raised_angle
    return None
