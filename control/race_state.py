from dataclasses import dataclass
from enum import Enum, auto


class RacePhase(Enum):
    WAIT_FOR_START = auto()
    START_DELAY = auto()
    RACING = auto()
    PIT_STOP = auto()
    FINISH_PARKING = auto()
    FINISHED = auto()
    STOPPED = auto()


@dataclass
class RaceState:
    """Race memory retained between main-loop updates."""

    phase: RacePhase = RacePhase.WAIT_FOR_START
    lap_counter: int = 0  # Completed laps, final lap begins at 2.
    assigned_tag_id: int | None = None
    pit_stop_completed: bool = False
    school_flag_raised: bool = False  # Raise requested; no position sensor.
    started_at: float | None = None
    motion_allowed_at: float | None = None
    stop_reason: str | None = None


@dataclass(frozen=True)
class RaceInputs:
    """Input contract returned by the team's read_inputs implementation.

    Create a fresh instance for each read. Deliver True events once, then
    reset them to False. emergency_stop remains True while active.
    Completion events refer to the currently active maneuver.
    """

    was_flag_raised: bool = False  # Vision detected the green start flag rising.
    start_button_pressed: bool = False  # Backup start button press edge.
    emergency_stop: bool = False  # Overrides starting and other maneuvers.
    assigned_tag_id: int | None = None  # ID 1..3; None means no reference yet.
    lap_crossed: bool = False  # Confirmed full-lap crossing event.
    assigned_pit_reached: bool = False  # Arrival at the pit box matching the assigned ID.
    positioning_complete: bool = False  # Alignment finished for the current phase.
    release_motion_complete: bool = False  # Red tire release sequence finished.
    pickup_motion_complete: bool = False  # Blue tire pickup sequence finished.
    backup_complete: bool = False  # Pit back-out maneuver finished.
    finish_parking_complete: bool = False  # Final parking maneuver finished.
