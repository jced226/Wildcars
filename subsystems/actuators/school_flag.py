"""School flag controller using GPIO Zero; keeps the servo open during the race."""

from config import hardware_config as hardware
from subsystems.actuators.flag_raising import flag_raising


class SchoolFlag:
    def __init__(self, servo_factory=None, raised_angle=hardware.SCHOOL_FLAG_RAISED_ANGLE):
        # Deferred import allows Windows simulation without GPIO libraries.
        if not hardware.SCHOOL_FLAG_MIN_ANGLE <= raised_angle <= hardware.SCHOOL_FLAG_MAX_ANGLE:
            raise ValueError("Raised angle is outside the configured range")
        if servo_factory is None:
            from gpiozero import AngularServo

            servo_factory = AngularServo
        self.servo = servo_factory(
            hardware.SCHOOL_FLAG_SERVO_PIN,
            min_angle=hardware.SCHOOL_FLAG_MIN_ANGLE,
            max_angle=hardware.SCHOOL_FLAG_MAX_ANGLE,
            min_pulse_width=hardware.SCHOOL_FLAG_MIN_PULSE_WIDTH,
            max_pulse_width=hardware.SCHOOL_FLAG_MAX_PULSE_WIDTH,
            initial_angle=None,
        )
        self.raised_angle = raised_angle
        self.raise_command_sent = False

    def raise_flag(self):
        """Request raising once, without waiting for or measuring physical position."""
        if self.raise_command_sent:
            return
        target = flag_raising(True, self.servo.angle, self.raised_angle)
        if target is not None:
            self.servo.angle = target
        # Record the request only after the servo target assignment succeeds.
        self.raise_command_sent = True

    def stop(self):
        """Detach PWM without requesting a lowering movement."""
        self.servo.detach()

    def close(self):
        """Release GPIO at program exit or after an exception."""
        self.servo.close()


class SimulatedSchoolFlag:
    """Matching interface for testing main without powering a servo."""

    def __init__(self):
        self.raise_command_sent = False

    def raise_flag(self):
        self.raise_command_sent = True

    def stop(self):
        pass

    def close(self):
        pass
