from config.race_config import RaceConfig
from control.pit_stop import PitPhase, PitStop
from control.race_state import RaceInputs, RacePhase, RaceState


class RaceController:
    """Select the race phase and return the requested action name.

    No waits or sensor access occur here. On Pi, now uses time.monotonic().
    RaceRunner prevents repeated updates from restarting the same action.
    """

    def __init__(self, config=None):
        self.config = config or RaceConfig()
        if self.config.total_laps != 3 or self.config.pit_after_lap not in (1, 2):
            raise ValueError("Race requires three laps and a pit stop after lap 1 or 2")
        self.state = RaceState()
        self.pit_stop = PitStop()

    def update(self, inputs: RaceInputs, now: float) -> str:
        state = self.state
        # Stop is latched. Releasing the button does not restart the race.
        if state.phase in (RacePhase.FINISHED, RacePhase.STOPPED):
            return "stop_all"
        if inputs.emergency_stop:
            state.phase = RacePhase.STOPPED
            state.stop_reason = "emergency_stop"
            return "stop_all"
        # Includes the pit stop and the five-second manual-start delay.
        if state.started_at is not None and now - state.started_at >= self.config.race_timeout:
            state.phase = RacePhase.STOPPED
            state.stop_reason = "race_timeout"
            return "stop_all"
        # Keep the first valid assignment for this entire race.
        if state.assigned_tag_id is None and inputs.assigned_tag_id in (1, 2, 3):
            state.assigned_tag_id = inputs.assigned_tag_id
        if state.phase == RacePhase.WAIT_FOR_START:
            if inputs.was_flag_raised or inputs.start_button_pressed:
                state.started_at = now
                # Flag start takes priority when both start signals arrive together.
                delay = 0.0 if inputs.was_flag_raised else self.config.button_start_delay
                state.motion_allowed_at = now + delay
                state.phase = RacePhase.START_DELAY
            return "stop_all"
        if state.phase == RacePhase.START_DELAY:
            if now < state.motion_allowed_at:
                return "stop_all"
            state.phase = RacePhase.RACING
        if state.phase == RacePhase.RACING:
            # Navigation must already have rejected tag reappearances caused by pit maneuvers.
            if inputs.lap_crossed:
                state.lap_counter += 1
            if state.lap_counter >= self.config.total_laps:
                state.phase = RacePhase.FINISH_PARKING
                return self._parking_command()
            if state.lap_counter == self.config.total_laps - 1 and not state.school_flag_raised:
                # Two completed laps mark the start of the third and final lap.
                # This boolean records the request rather than measured position.
                state.school_flag_raised = True
                return "raise_school_flag"
            if state.lap_counter >= self.config.pit_after_lap and not state.pit_stop_completed:
                state.phase = RacePhase.PIT_STOP
                return "find_assigned_pit" if state.assigned_tag_id else "stop_waiting_for_pit_id"
            return "navigate_race"
        if state.phase == RacePhase.PIT_STOP:
            # The assigned ID is required to select the correct pit box.
            if state.assigned_tag_id is None:
                return "stop_waiting_for_pit_id"
            pit_phase = self.pit_stop.update(inputs)
            if pit_phase == PitPhase.COMPLETE:
                state.pit_stop_completed = True
                state.phase = RacePhase.RACING
                return "navigate_race"
            return pit_phase.name.lower()
        # After the finish line, the remaining task is parking in the assigned box.
        if inputs.finish_parking_complete:
            state.phase = RacePhase.FINISHED
            return "stop_all"
        return self._parking_command()

    def _parking_command(self):
        return "park_in_assigned_pit" if self.state.assigned_tag_id else "stop_waiting_for_pit_id"
