class Gripper:
    """Same internal expanding gripper for the red and blue tires."""

    def expand(self):
        raise NotImplementedError("Gripping position and actuator pending")

    def contract(self):
        raise NotImplementedError("Release position and actuator pending")
