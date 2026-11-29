from config.vision_config import TAG_FAMILY, VALID_PIT_IDS


class AprilTagDetector:
    def __init__(self):
        from pupil_apriltags import Detector

        self.detector = Detector(
            families=TAG_FAMILY, nthreads=2, quad_decimate=1.0,
            quad_sigma=0.0, refine_edges=1, decode_sharpening=0.25,
        )

    def detect(self, frame):
        import cv2

        return self.detector.detect(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))

    @staticmethod
    def pit_ids(detections):
        return {int(tag.tag_id) for tag in detections if tag.tag_id in VALID_PIT_IDS}
