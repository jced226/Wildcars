"""Bridge between the race state machine and real or simulated subsystems."""

import time

from control.race_controller import RaceController
from control.race_state import RacePhase


class RaceRunner:
    def __init__(self, adapter, school_flag, controller=None):
        self.adapter = adapter
        self.school_flag = school_flag
        self.controller = controller or RaceController()
        self.active_action = None

    def step(self, inputs, now):
        """Process one input snapshot without restarting an unchanged maneuver."""
        command = self.controller.update(inputs, now)
        if command in ("stop_all", "stop_waiting_for_pit_id"):
            # Stopping cancels the previous maneuver and clears its identifier.
            # Resuming sends a new command even if its action name is unchanged.
            try:
                self.adapter.stop_all()
            finally:
                self.school_flag.stop()
            self.active_action = None
        elif command == "raise_school_flag":
            # This is a parallel command. The previous navigation action stays active.
            # Keep the servo open to maintain its target between updates.
            self.school_flag.raise_flag()
        elif command != self.active_action:
            self.adapter.start_action(command, self.controller.state.assigned_tag_id)
            self.active_action = command
        return command

    def run(self, poll_interval=0.02):
        """Pi control loop. Adapter calls must not block while waiting for sensors."""
        if poll_interval <= 0:
            raise ValueError("poll_interval must be positive")
        try:
            while self.controller.state.phase not in (RacePhase.FINISHED, RacePhase.STOPPED):
                self.step(self.adapter.read_inputs(), time.monotonic())
                # Coordinator polling interval, independent of gripper movement timing.
                time.sleep(poll_interval)
        finally:
            # Also runs on Ctrl+C or subsystem failure.
            self.close()

    def close(self):
        # Nested finally blocks attempt to release every resource even when
        # one controller raises an exception during cleanup.
        try:
            self.adapter.stop_all()
        finally:
            try:
                self.school_flag.close()
            finally:
                self.adapter.close()
