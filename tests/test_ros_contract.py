"""Exercise transport-independent ROS contracts without a ROS installation."""
from concurrent.futures import Future
import importlib.util
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from control.race_controller import RaceController

ROS_SOURCE = Path(__file__).resolve().parents[1] / "wildcars_ros"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


buffer_module = load_module("contract_input_buffer", ROS_SOURCE / "input_buffer.py")


class NodeStub:
    """Model Jazzy's reserved handle property while stubbing ROS transport."""

    def __init__(self, name):
        self.native_handle = object()
        self.create_publisher = Mock()
        self.create_subscription = Mock()
        self.create_timer = Mock()

    @property
    def handle(self):
        return self.native_handle

    @handle.setter
    def handle(self, value):
        raise AttributeError("handle cannot be modified after node creation")

    def declare_parameter(self, name, default):
        return SimpleNamespace(value=default)


class InputContractTests(unittest.TestCase):
    def test_vision_state_repetition_produces_one_start_event(self):
        buffer = buffer_module.InputBuffer()
        buffer.vision(True, 2)
        self.assertTrue(buffer.read().was_flag_raised)
        buffer.vision(True, 3)
        result = buffer.read()
        self.assertFalse(result.was_flag_raised)
        self.assertEqual(result.assigned_tag_id, 2)

    def test_button_must_be_released_before_another_press(self):
        buffer = buffer_module.InputBuffer()
        buffer.button(True)
        self.assertTrue(buffer.read().start_button_pressed)
        buffer.button(True)
        self.assertFalse(buffer.read().start_button_pressed)
        buffer.button(False)
        buffer.button(True)
        self.assertTrue(buffer.read().start_button_pressed)

    def test_repeated_lap_messages_do_not_increment_twice(self):
        buffer = buffer_module.InputBuffer()
        buffer.laps(1, racing=True)
        self.assertTrue(buffer.read().lap_crossed)
        buffer.laps(1, racing=True)
        self.assertFalse(buffer.read().lap_crossed)
        with self.assertRaises(ValueError):
            buffer.laps(3, racing=True)
        with self.assertRaises(ValueError):
            buffer.laps(2, racing=False)

    def test_maneuver_completion_is_consumed_once(self):
        buffer = buffer_module.InputBuffer()
        buffer.complete("pick_up_blue_tire")
        self.assertTrue(buffer.read().pickup_motion_complete)
        self.assertFalse(buffer.read().pickup_motion_complete)
        self.assertTrue(buffer.read().emergency_stop)


class ActionContractTests(unittest.TestCase):
    def setUp(self):
        # Stub the transport imports only. These tests do not simulate DDS or
        # replace the required Jazzy integration test on the Raspberry Pi.
        modules = {}
        for name in ("rclpy", "rclpy.node", "rclpy.action", "action_msgs",
                     "action_msgs.msg", "std_msgs", "std_msgs.msg",
                     "wildcars_interfaces", "wildcars_interfaces.action",
                     "wildcars_interfaces.msg", "wildcars_ros", "wildcars_ros.input_buffer"):
            modules[name] = ModuleType(name)
        modules["rclpy.node"].Node = NodeStub
        modules["rclpy.action"].ActionClient = Mock
        modules["action_msgs.msg"].GoalStatus = SimpleNamespace(STATUS_SUCCEEDED=4)
        modules["std_msgs.msg"].Bool = Mock
        modules["std_msgs.msg"].UInt32 = Mock
        modules["wildcars_interfaces.action"].ExecuteManeuver = SimpleNamespace(Goal=SimpleNamespace)
        modules["wildcars_interfaces.msg"].RaceStatus = Mock
        modules["wildcars_interfaces.msg"].VisionState = Mock
        modules["wildcars_ros.input_buffer"].InputBuffer = buffer_module.InputBuffer
        with patch.dict(sys.modules, modules):
            module = load_module("contract_race_node", ROS_SOURCE / "race_node.py")
            self.flag_module = load_module("contract_flag_node", ROS_SOURCE / "flag_node.py")
        self.node_type = module.RaceNode
        self.node = module.RaceNode.__new__(module.RaceNode)
        node = self.node
        node.controller = RaceController()
        node.inputs = buffer_module.InputBuffer()
        node.fault = ""
        node.get_logger = Mock()
        node.client = Mock()
        node.sending = False
        node.goal_handle = None
        node.active = None
        node.desired = "find_assigned_pit"
        node.canceling = False
        node.pending_since = None
        node.response_timeout = 3.0

    def test_node_initialization_preserves_ros_native_handle(self):
        node = self.node_type()
        self.assertIs(node.handle, node.native_handle)
        self.assertIsNone(node.goal_handle)
        node.create_timer.assert_called_once()
        # The initial update must stay stopped while waiting for safety input.
        node.update()
        self.assertIs(node.handle, node.native_handle)

    def test_flag_release_does_not_reapply_pwm_on_repeated_requests(self):
        node = self.flag_module.FlagNode()
        node.release_after = 1.0
        node.flag = Mock(raise_command_sent=True)
        with patch.object(self.flag_module.time, 'monotonic', return_value=10.0) as clock:
            for timestamp in (10.0, 10.5, 11.1, 11.5):
                clock.return_value = timestamp
                node.on_request(SimpleNamespace(data=True))
                node.update()
        node.flag.raise_flag.assert_called_once()
        node.flag.stop.assert_called_once()
        self.assertTrue(node.pwm_released)

    def test_late_accepted_goal_is_canceled_after_stop(self):
        node = self.node
        accepted = Future()
        node.client.send_goal_async.return_value = accepted
        node.pump_action(0)
        node.desired = None  # Stop arrived while goal acceptance was in flight.
        handle = Mock(accepted=True)
        handle.get_result_async.return_value = Future()
        handle.cancel_goal_async.return_value = Future()
        accepted.set_result(handle)
        node.pump_action(0.1)
        handle.cancel_goal_async.assert_called_once()

    def test_replacement_waits_for_canceled_action_result(self):
        node = self.node
        node.goal_handle = Mock()
        node.goal_handle.cancel_goal_async.return_value = Future()
        node.active = "navigate_race"
        node.pump_action(0)
        node.client.send_goal_async.assert_not_called()
        node.goal_handle.cancel_goal_async.assert_called_once()
        result = Future()
        result.set_result(SimpleNamespace(status=5, result=SimpleNamespace(success=False)))
        node.on_result(result)
        self.assertFalse(node.inputs.read().assigned_pit_reached)
        node.pump_action(0.1)
        node.client.send_goal_async.assert_called_once()

    def test_failed_action_latches_emergency(self):
        node = self.node
        node.active = node.desired
        result = Future()
        result.set_result(SimpleNamespace(status=6, result=SimpleNamespace(success=False, message="blocked")))
        node.on_result(result)
        self.assertTrue(node.fault)
        self.assertTrue(node.inputs.read().emergency_stop)


if __name__ == "__main__":
    unittest.main()
