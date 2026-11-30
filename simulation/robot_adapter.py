"""Command receiver for testing the same dispatch path used on Pi."""


class SimulatedRobotAdapter:
    def __init__(self):
        self.actions = []
        self.active_action = None

    def start_action(self, action, assigned_tag_id):
        self.actions.append((action, assigned_tag_id))
        self.active_action = action

    def stop_all(self):
        self.active_action = None

    def close(self):
        pass

    def read_inputs(self):
        # main --simulate injects events explicitly through runner.step().
        raise NotImplementedError("Use demo_events with RaceRunner.step in simulation")
