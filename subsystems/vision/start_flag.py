from config.vision_config import GREEN_LOWER, GREEN_UPPER, MINIMUM_GREEN_AREA, UPWARD_MOVEMENT_THRESHOLD


class StartFlagDetector:
    """Team's green-mask algorithm, returning a single rising event."""

    def __init__(self):
        self.initial_y = None
        self.flag_triggered = False

    def update(self, frame):
        import cv2
        import numpy as np

        if self.flag_triggered:
            return False
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, np.array(GREEN_LOWER, dtype=np.uint8), np.array(GREEN_UPPER, dtype=np.uint8))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        candidates = [contour for contour in contours if cv2.contourArea(contour) > MINIMUM_GREEN_AREA]
        if not candidates:
            self.initial_y = None
            return False
        _, y, _, height = cv2.boundingRect(max(candidates, key=cv2.contourArea))
        center_y = y + height // 2
        if self.initial_y is None:
            self.initial_y = center_y
        self.flag_triggered = self.initial_y - center_y >= UPWARD_MOVEMENT_THRESHOLD
        return self.flag_triggered
