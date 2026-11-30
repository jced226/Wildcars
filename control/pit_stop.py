from enum import Enum, auto


class PitPhase(Enum):
    FIND_ASSIGNED_PIT = auto()
    POSITION_RED_TIRE = auto()
    RELEASE_RED_TIRE = auto()
    LOCATE_AND_POSITION_BLUE_TIRE = auto()
    PICK_UP_BLUE_TIRE = auto()
    BACK_OUT = auto()
    COMPLETE = auto()


class PitStop:
    """Maneuver sequence using the same internal expanding gripper.

    The adapter reports when each movement or timed sequence finishes.
    Physical grip/release verification is deferred until bench testing,
    as agreed with the team.
    """

    def __init__(self):
        self.phase = PitPhase.FIND_ASSIGNED_PIT

    def update(self, inputs):
        # Only evaluate the current phase. One read advances at most one phase,
        # even when other events arrive at the same time.
        transitions = {
            PitPhase.FIND_ASSIGNED_PIT: (inputs.assigned_pit_reached, PitPhase.POSITION_RED_TIRE),
            PitPhase.POSITION_RED_TIRE: (inputs.positioning_complete, PitPhase.RELEASE_RED_TIRE),
            PitPhase.RELEASE_RED_TIRE: (inputs.release_motion_complete, PitPhase.LOCATE_AND_POSITION_BLUE_TIRE),
            PitPhase.LOCATE_AND_POSITION_BLUE_TIRE: (inputs.positioning_complete, PitPhase.PICK_UP_BLUE_TIRE),
            PitPhase.PICK_UP_BLUE_TIRE: (inputs.pickup_motion_complete, PitPhase.BACK_OUT),
            PitPhase.BACK_OUT: (inputs.backup_complete, PitPhase.COMPLETE),
        }
        ready, next_phase = transitions.get(self.phase, (False, self.phase))
        if ready:
            self.phase = next_phase
        return self.phase
