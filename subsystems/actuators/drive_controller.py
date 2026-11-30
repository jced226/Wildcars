class DriveController:
    def move(self, linear_speed, angular_speed):
        raise NotImplementedError("Drive controller protocol pending")

    def stop(self):
        raise NotImplementedError("Implement physical motor stop before hardware operation")
