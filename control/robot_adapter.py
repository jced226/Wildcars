"""Contract connecting the team's programs to the race controller.

Implement these four methods in a concrete adapter. The adapter can call
vision/navigation functions or read their latest published results.
Global variables in another process are not shared automatically.
For separate processes, receive results through a queue, socket or another
explicit channel and convert them to RaceInputs.
"""

from typing import Protocol

from control.race_state import RaceInputs


class RobotAdapter(Protocol):
    def read_inputs(self) -> RaceInputs:
        """Return a fresh snapshot without blocking the control loop.

        Deliver and consume each event once. emergency_stop is a persistent
        level. Completion events must belong to the active action and must
        be discarded when switching actions.
        """
        ...

    def start_action(self, action: str, assigned_tag_id: int | None) -> None:
        """Start an action once, replacing or cancelling the previous action.

        Return immediately while the subsystem performs movement and vision.
        A later read_inputs call publishes completion when appropriate.
        """
        ...

    def stop_all(self) -> None:
        """Stop motors/gripper and cancel pending actions immediately.

        Repeated calls must be safe. Include all team actuators except the
        school flag, which is managed separately by RaceRunner.
        """
        ...

    def close(self) -> None:
        """Release sensors, processes, ports and GPIO owned by the adapter."""
        ...
