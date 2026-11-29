import json
from dataclasses import dataclass
from pathlib import Path

from config.vision_config import TAG_FAMILY
from subsystems.vision.april_tags import AprilTagDetector
from subsystems.vision.start_flag import StartFlagDetector


@dataclass(frozen=True)
class VisionResult:
    """Results available for mapping into the integration adapter."""
    was_flag_raised: bool
    assigned_tag_id: int | None
    visible_tag_ids: frozenset[int]
    reference_visible: bool


class VisionSystem:
    """A new instance learns the reference for the current race."""

    def __init__(self, reference_dir=None):
        self.flag = StartFlagDetector()
        self.tags = AprilTagDetector()
        self.assigned_tag_id = None
        self.reference_dir = Path(reference_dir or Path(__file__).resolve().parents[2] / "data" / "references")

    def process(self, frame):
        import cv2

        was_flag_raised = self.flag.update(frame)
        visible_ids = self.tags.pit_ids(self.tags.detect(frame))
        # Learn a single reference per race. Multiple IDs in one frame are
        # ambiguous, so wait for a frame containing a single candidate.
        if self.assigned_tag_id is None and len(visible_ids) == 1:
            tag_id = next(iter(visible_ids))
            self.reference_dir.mkdir(parents=True, exist_ok=True)
            image_path = self.reference_dir / "assigned_tag.jpg"
            if not cv2.imwrite(str(image_path), frame):
                raise OSError(f"Cannot save reference image to {image_path}")
            # Save the frame for inspection. Matching uses the decoded ID
            # rather than visual similarity between photographs.
            reference = {"reference_id": tag_id, "tag_family": TAG_FAMILY}
            (self.reference_dir / "reference_tag.json").write_text(json.dumps(reference, indent=4), encoding="utf-8")
            self.assigned_tag_id = tag_id
        return VisionResult(was_flag_raised, self.assigned_tag_id, frozenset(visible_ids), self.assigned_tag_id in visible_ids)
