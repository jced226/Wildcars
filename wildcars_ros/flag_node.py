"""Own the UK flag GPIO in a separate ROS process."""
import time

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
        self.flag = SimulatedSchoolFlag() if simulated else SchoolFlag(raised_angle=angle)
        self.last_command = None
        self.requested = False
        self.create_subscription(Bool, "school_flag/request", self.on_request, 10)
        self.status = self.create_publisher(Bool, "school_flag/command_sent", 10)
        self.create_timer(0.1, self.update)

    def on_request(self, message):
        self.last_command = time.monotonic()
        self.requested = message.data

    def update(self):
        active = self.last_command is not None and time.monotonic() - self.last_command < self.timeout
        if active and self.requested:
            self.flag.raise_flag()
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
