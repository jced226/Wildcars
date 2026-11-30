from config.vision_config import REQUIRED_MISSING_FRAMES


class TagPassageDetector:
    """Passage candidate only. Navigation must confirm a full lap.

    Pit maneuvers and backing up can re-expose the same tag. Gate these
    events with course progress before producing RaceInputs.lap_crossed.
    """

    def __init__(self):
        self.missing_frames = 0
        self.armed = False

    def update(self, reference_visible):
        if not reference_visible:
            self.missing_frames += 1
            if self.missing_frames >= REQUIRED_MISSING_FRAMES:
                self.armed = True
            return False
        passage = self.armed
        self.armed = False
        self.missing_frames = 0
        return passage
