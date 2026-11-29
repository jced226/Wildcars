from control.race_state import RaceInputs


def demo_events():
    """Synthetic events for one complete race, with no physical actuation."""
    events = [
        {}, {"assigned_tag_id": 1}, {"was_flag_raised": True}, {},
        {"lap_crossed": True}, {"assigned_pit_reached": True},
        {"positioning_complete": True}, {"release_motion_complete": True},
        {"positioning_complete": True}, {"pickup_motion_complete": True},
        {"backup_complete": True}, {"lap_crossed": True}, {},
        {"lap_crossed": True}, {"finish_parking_complete": True},
    ]
    for index, values in enumerate(events):
        yield float(index), RaceInputs(**values)
