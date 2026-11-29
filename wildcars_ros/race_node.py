"""Translate ROS topics/actions into the existing race state machine."""
import time

import rclpy
from action_msgs.msg import GoalStatus
from rclpy.action import ActionClient
from rclpy.node import Node
from std_msgs.msg import Bool, UInt32
from wildcars_interfaces.action import ExecuteManeuver
from wildcars_interfaces.msg import RaceStatus, VisionState

from config.race_config import RaceConfig
from control.race_controller import RaceController
from control.race_state import RacePhase
from wildcars_ros.input_buffer import InputBuffer


class RaceNode(Node):
    def __init__(self):
        super().__init__("race_controller")
        pit_lap = self.declare_parameter("pit_after_lap", 1).value
        self.input_timeout = self.declare_parameter("input_timeout", 2.0).value
        self.response_timeout = self.declare_parameter("response_timeout", 3.0).value
        self.controller = RaceController(RaceConfig(pit_after_lap=pit_lap))
        self.inputs = InputBuffer()
        self.emergency_at = None
        self.vision_at = None
        self.flag_at = None
        self.fault = ""
        self.desired = None
        self.sending = False
        self.goal_handle = None
        self.active = None
        self.canceling = False
        self.pending_since = None
        self.requested_action = "stop_all"
        self.flag_requested = False
        self.client = ActionClient(self, ExecuteManeuver, "robot/execute_maneuver")
        self.stop_publisher = self.create_publisher(Bool, "robot/stop_requested", 10)
        self.flag_publisher = self.create_publisher(Bool, "school_flag/request", 10)
        self.status_publisher = self.create_publisher(RaceStatus, "race/status", 10)
        self.create_subscription(VisionState, "vision/state", self.on_vision, 10)
        self.create_subscription(Bool, "safety/start_button", self.on_button, 10)
        self.create_subscription(Bool, "safety/emergency_stop", self.on_emergency, 10)
        self.create_subscription(UInt32, "navigation/completed_laps", self.on_laps, 10)
        self.create_subscription(Bool, "school_flag/command_sent", self.on_flag, 10)
        self.create_timer(0.02, self.update)

    def fail(self, reason):
        if not self.fault:
            self.get_logger().error(reason)
            self.fault = reason
        self.inputs.emergency_stop = True

    def on_vision(self, message):
        self.vision_at = time.monotonic()
        self.inputs.vision(message.start_flag_raised, message.assigned_tag_id)

    def on_button(self, message):
        self.inputs.button(message.data)

    def on_emergency(self, message):
        self.emergency_at = time.monotonic()
        # Faults remain latched even if a later message releases the button.
        self.inputs.emergency_stop = message.data or bool(self.fault)

    def on_laps(self, message):
        try:
            self.inputs.laps(message.data, self.controller.state.phase == RacePhase.RACING)
        except ValueError as error:
            self.fail(str(error))

    def on_flag(self, message):
        self.flag_at = time.monotonic()

    def pump_action(self, now):
        """Cancel and await the old goal before sending a replacement goal."""
        if self.pending_since is not None and now - self.pending_since > self.response_timeout:
            self.fail("Maneuver goal acceptance or cancellation timed out")
            self.desired = None
        if self.sending:
            return
        if self.goal_handle is not None:
            if self.desired != self.active and not self.canceling:
                self.canceling = True
                self.pending_since = now
                handle = self.goal_handle
                future = handle.cancel_goal_async()
                future.add_done_callback(lambda response: self.on_cancel(response, handle))
            return
        if self.desired is None or self.fault:
            return
        if not self.client.server_is_ready():
            self.fail("The team's robot/execute_maneuver action server is unavailable")
            return
        goal = ExecuteManeuver.Goal()
        goal.command = self.desired
        goal.assigned_tag_id = self.controller.state.assigned_tag_id or 0
        self.active = self.desired
        self.sending = True
        self.pending_since = now
        self.client.send_goal_async(goal).add_done_callback(self.on_goal)

    def on_cancel(self, future, handle):
        if self.goal_handle is not handle:
            return  # A late cancellation response belongs to an older goal.
        try:
            if not future.result().goals_canceling:
                self.fail("Maneuver cancellation was rejected")
        except Exception as error:
            self.fail(f"Maneuver cancellation failed: {error}")

    def on_goal(self, future):
        self.sending = False
        self.pending_since = None
        try:
            handle = future.result()
            if not handle.accepted:
                self.active = None
                self.fail("Maneuver goal was rejected")
                return
            self.goal_handle = handle
            handle.get_result_async().add_done_callback(self.on_result)
            # pump_action cancels it if a stop arrived while acceptance was pending.
        except Exception as error:
            self.active = None
            self.fail(f"Maneuver submission failed: {error}")

    def on_result(self, future):
        command = self.active
        expected = not self.canceling and self.desired == command and not self.fault
        self.goal_handle = None
        self.active = None
        self.canceling = False
        self.pending_since = None
        try:
            result = future.result()
            if not expected:
                return  # Discard late completion from a canceled/replaced action.
            if result.status != GoalStatus.STATUS_SUCCEEDED or not result.result.success:
                self.fail(f"Maneuver failed: {result.result.message}")
            elif command == "navigate_race":
                self.fail("navigate_race must keep running until canceled")
            else:
                self.inputs.complete(command)
            self.desired = None
        except Exception as error:
            self.fail(f"Maneuver result failed: {error}")

    def update(self):
        now = time.monotonic()
        # Wait for the first live emergency input rather than consuming the
        # initial fail-closed value and permanently latching STOPPED at boot.
        if self.emergency_at is None:
            self.stop_publisher.publish(Bool(data=True))
            self.flag_publisher.publish(Bool(data=False))
            return
        if now - self.emergency_at > self.input_timeout:
            self.fail("Emergency input heartbeat expired")
        running = self.controller.state.started_at is not None
        if running and self.controller.state.phase not in (RacePhase.FINISHED, RacePhase.STOPPED):
            for name, stamp in (("Vision", self.vision_at), ("School flag", self.flag_at)):
                last_seen = self.controller.state.started_at if stamp is None else stamp
                if now - last_seen > self.input_timeout:
                    self.fail(f"{name} heartbeat expired")
        command = self.controller.update(self.inputs.read(), now)
        self.requested_action = command
        stopping = command in ("stop_all", "stop_waiting_for_pit_id") or bool(self.fault)
        if stopping:
            self.desired = None
            self.flag_requested = False
        elif command == "raise_school_flag":
            self.flag_requested = True
        else:
            self.desired = command
        self.pump_action(now)
        # A transport failure detected above must stop the robot this same tick.
        stopping = stopping or bool(self.fault)
        self.stop_publisher.publish(Bool(data=stopping))
        self.flag_publisher.publish(Bool(data=self.flag_requested and not stopping))
        state = self.controller.state
        status = RaceStatus()
        status.phase = state.phase.name
        status.completed_laps = state.lap_counter
        status.assigned_tag_id = state.assigned_tag_id or 0
        status.pit_stop_completed = state.pit_stop_completed
        status.school_flag_requested = self.flag_requested and not stopping
        status.requested_action = command
        status.fault = self.fault or state.stop_reason or ""
        self.status_publisher.publish(status)

    def destroy_node(self):
        self.stop_publisher.publish(Bool(data=True))
        self.flag_publisher.publish(Bool(data=False))
        if self.goal_handle is not None:
            self.goal_handle.cancel_goal_async()
        return super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = RaceNode()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
