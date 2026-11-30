"""Publish the team's existing vision results without blocking race control."""
import rclpy
from rclpy.node import Node
from wildcars_interfaces.msg import VisionState

from subsystems.vision.camera import PiCamera
from subsystems.vision.vision_system import VisionSystem


class VisionNode(Node):
    def __init__(self):
        super().__init__("vision")
        # This is a writable runtime path, outside the installed Python package.
        directory = self.declare_parameter("reference_dir", "~/wildcars_data/references").value
        from pathlib import Path

        self.vision = VisionSystem(Path(directory).expanduser())
        self.publisher = self.create_publisher(VisionState, "vision/state", 10)
        self.camera = PiCamera()
        self.camera.open()
        self.create_timer(1.0 / 30.0, self.update)

    def update(self):
        # Camera reads may block, so this node runs in its own process.
        frame = self.camera.read()
        if frame is None:
            raise RuntimeError("Camera stream ended")
        result = self.vision.process(frame)
        message = VisionState()
        message.start_flag_raised = self.vision.flag.flag_triggered
        message.assigned_tag_id = result.assigned_tag_id or 0
        message.visible_tag_ids = sorted(result.visible_tag_ids)
        message.reference_visible = result.reference_visible
        self.publisher.publish(message)

    def destroy_node(self):
        self.camera.close()
        return super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = VisionNode()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
