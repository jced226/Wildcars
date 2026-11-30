"""ROS-independent event handling, also testable on Windows."""
from control.race_state import RaceInputs


COMPLETION_EVENTS = {
    "find_assigned_pit": "assigned_pit_reached",
    "position_red_tire": "positioning_complete",
    "release_red_tire": "release_motion_complete",
    "locate_and_position_blue_tire": "positioning_complete",
    "pick_up_blue_tire": "pickup_motion_complete",
    "back_out": "backup_complete",
    "park_in_assigned_pit": "finish_parking_complete",
}


class InputBuffer:
    def __init__(self):
        self.events = {}
        self.flag_seen = False
        self.button_down = False
        self.emergency_stop = True  # Require a live stop input before starting.
        self.assigned_tag_id = None
        self.completed_laps = 0

    def vision(self, raised, tag_id):
        if raised and not self.flag_seen:
            self.events["was_flag_raised"] = True
            self.flag_seen = True
        if self.assigned_tag_id is None and tag_id in (1, 2, 3):
            self.assigned_tag_id = tag_id

    def button(self, pressed):
        if pressed and not self.button_down:
            self.events["start_button_pressed"] = True
        self.button_down = pressed

    def laps(self, count, racing):
        # Absolute counts avoid counting repeated topic messages as new laps.
        if count == self.completed_laps:
            return
        if not racing or count != self.completed_laps + 1:
            raise ValueError("Lap count must advance by one while RACING")
        if self.events.get("lap_crossed"):
            raise ValueError("Multiple laps arrived before the control update")
        self.completed_laps = count
        self.events["lap_crossed"] = True

    def complete(self, command):
        self.events[COMPLETION_EVENTS[command]] = True

    def read(self):
        result = RaceInputs(
            assigned_tag_id=self.assigned_tag_id,
            emergency_stop=self.emergency_stop,
            **self.events,
        )
        self.events.clear()
        return result
