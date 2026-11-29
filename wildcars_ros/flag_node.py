"""Own the UK flag GPIO in a separate ROS process."""
import time
import math

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool

from subsystems.actuators.school_flag import SchoolFlag, SimulatedSchoolFlag


class FlagNode(Node):
    def __init__(self):
        super().__init__("school_flag")
        simulated = self.declare_parameter("simulate_servo", True).value
        angle = self.declare_parameter("raised_angle", 180.0).value
        self.timeout = self.declare_parameter("command_timeout", 1.0).value
        self.release_after = self.declare_parameter("release_after", 0.0).value
        if not math.isfinite(self.release_after) or self.release_after < 0:
            raise ValueError("release_after must be a finite nonnegative duration")
        self.flag = SimulatedSchoolFlag() if simulated else SchoolFlag(raised_angle=angle)
        self.last_command = None
        self.requested = False
        self.raised_at = None
        self.pwm_released = False
        self.create_subscription(Bool, "school_flag/request", self.on_request, 10)
        self.status = self.create_publisher(Bool, "school_flag/command_sent", 10)
        self.create_timer(0.1, self.update)

    def on_request(self, message):
        self.last_command = time.monotonic()
        self.requested = message.data

    def update(self):
        active = self.last_command is not None and time.monotonic() - self.last_command < self.timeout
        if active and self.requested:
            if self.raised_at is None:
                self.flag.raise_flag()
                self.raised_at = time.monotonic()
            # Optional release is nonblocking. The command remains latched,
            # so repeated ROS requests do not reapply PWM after detachment.
            if self.release_after and not self.pwm_released:
                if time.monotonic() - self.raised_at >= self.release_after:
                    self.flag.stop()
                    self.pwm_released = True
        else:
            self.flag.stop()
        # Reports that a target was issued, not measured mechanical position.
        self.status.publish(Bool(data=self.flag.raise_command_sent))

    def destroy_node(self):
        self.flag.close()
        return super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = FlagNode()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
