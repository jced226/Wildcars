"""Integration tests without connected GPIO, camera or motors."""

import unittest
from unittest.mock import Mock

from config.race_config import RaceConfig
from control.race_controller import RaceController
from control.race_runner import RaceRunner
from control.race_state import RaceInputs, RacePhase
from flag_raising import flag_raising
from simulation.simulated_inputs import demo_events
from subsystems.actuators.school_flag import SchoolFlag


class RaceIntegrationTests(unittest.TestCase):
    def make_runner(self, config=None):
        # The simulated servo exposes the same angle property as AngularServo.
        servo = Mock(angle=None)
        factory = Mock(return_value=servo)
        flag = SchoolFlag(servo_factory=factory)
        adapter = Mock()
        runner = RaceRunner(adapter, flag, RaceController(config))
        return runner, adapter, flag, servo, factory

    def test_complete_race_raises_flag_on_final_lap(self):
        runner, adapter, flag, servo, factory = self.make_runner()
        for now, inputs in demo_events():
            runner.step(inputs, now)
            if runner.controller.state.lap_counter < 2:
                self.assertIsNone(servo.angle)
        self.assertEqual(runner.controller.state.phase, RacePhase.FINISHED)
        self.assertTrue(runner.controller.state.pit_stop_completed)
        self.assertEqual(servo.angle, 180)
        self.assertTrue(flag.raise_command_sent)
        factory.assert_called_once()
        self.assertIsNone(factory.call_args.kwargs['initial_angle'])
        actions = [call.args[0] for call in adapter.start_action.call_args_list]
        self.assertEqual(actions, [
            'navigate_race', 'find_assigned_pit', 'position_red_tire',
            'release_red_tire', 'locate_and_position_blue_tire',
            'pick_up_blue_tire', 'back_out', 'navigate_race',
            'park_in_assigned_pit',
        ])
        runner.close()
        servo.close.assert_called_once()
        adapter.close.assert_called_once()

    def test_repeated_updates_do_not_restart_navigation_or_servo(self):
        runner, adapter, flag, servo, _ = self.make_runner()
        runner.controller.state.phase = RacePhase.RACING
        runner.controller.state.pit_stop_completed = True
        runner.step(RaceInputs(), 0)
        runner.step(RaceInputs(), 1)
        self.assertEqual(adapter.start_action.call_count, 1)
        runner.controller.state.lap_counter = 2
        runner.step(RaceInputs(), 2)
        self.assertTrue(flag.raise_command_sent)
        # A second request does not change the target or restart navigation.
        servo.angle = 90
        flag.raise_flag()
        self.assertEqual(servo.angle, 90)
        runner.step(RaceInputs(), 3)
        self.assertEqual(adapter.start_action.call_count, 1)

    def test_button_delay_and_timeout(self):
        runner, adapter, _, servo, _ = self.make_runner()
        runner.step(RaceInputs(start_button_pressed=True), 10)
        runner.step(RaceInputs(), 14.99)
        adapter.start_action.assert_not_called()
        self.assertIsNone(servo.angle)
        runner.step(RaceInputs(), 15)
        adapter.start_action.assert_called_once_with('navigate_race', None)
        runner.step(RaceInputs(), 190)
        self.assertEqual(runner.controller.state.stop_reason, 'race_timeout')
        servo.detach.assert_called()

    def test_emergency_overrides_start_and_latches_stop(self):
        for phase in (RacePhase.WAIT_FOR_START, RacePhase.START_DELAY,
                      RacePhase.RACING, RacePhase.PIT_STOP, RacePhase.FINISH_PARKING):
            with self.subTest(phase=phase):
                runner, adapter, _, servo, _ = self.make_runner()
                runner.controller.state.phase = phase
                runner.step(RaceInputs(emergency_stop=True, was_flag_raised=True), 0)
                self.assertEqual(runner.controller.state.phase, RacePhase.STOPPED)
                runner.step(RaceInputs(was_flag_raised=True), 1)
                adapter.start_action.assert_not_called()
                servo.detach.assert_called()

    def test_pit_after_second_lap_and_single_flag_event(self):
        runner, _, flag, _, _ = self.make_runner(RaceConfig(pit_after_lap=2))
        runner.step(RaceInputs(was_flag_raised=True, assigned_tag_id=2), 0)
        runner.step(RaceInputs(), 1)
        runner.step(RaceInputs(lap_crossed=True), 2)
        self.assertFalse(flag.raise_command_sent)
        runner.step(RaceInputs(lap_crossed=True), 3)
        self.assertTrue(flag.raise_command_sent)
        self.assertEqual(runner.step(RaceInputs(), 4), 'find_assigned_pit')

    def test_runner_failure_still_releases_all_resources(self):
        runner, adapter, _, servo, _ = self.make_runner()
        adapter.read_inputs.side_effect = RuntimeError('sensor failure')
        with self.assertRaises(RuntimeError):
            runner.run()
        adapter.stop_all.assert_called()
        servo.close.assert_called_once()
        adapter.close.assert_called_once()

    def test_flag_function_and_calibrated_destination(self):
        self.assertEqual(flag_raising(1, None), 180)
        self.assertIsNone(flag_raising(1, 180))
        self.assertIsNone(flag_raising(0, None))
        self.assertEqual(flag_raising(1, None, raised_angle=110), 110)
        with self.assertRaises(ValueError):
            flag_raising(2, None)
        with self.assertRaises(ValueError):
            SchoolFlag(servo_factory=Mock(), raised_angle=181)


if __name__ == '__main__':
    unittest.main()
