"""Relay an existing LiDAR driver topic into the team's navigation namespace."""
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan, PointCloud2


class LidarBridge(Node):
    def __init__(self):
        super().__init__("lidar_bridge")
        source = self.declare_parameter("input_topic", "/scan").value
        output = self.declare_parameter("output_topic", "/lidar/scan").value
        format_name = self.declare_parameter("input_type", "laser_scan").value
        types = {"laser_scan": LaserScan, "point_cloud": PointCloud2}
        if format_name not in types:
            raise ValueError("input_type must be laser_scan or point_cloud")
        if self.resolve_topic_name(source) == self.resolve_topic_name(output):
            raise ValueError("LiDAR input and output topics must differ")
        message_type = types[format_name]
        self.publisher = self.create_publisher(message_type, output, qos_profile_sensor_data)
        self.create_subscription(message_type, source, self.publisher.publish, qos_profile_sensor_data)
        self.get_logger().info(f"Relaying {source} to {output} as {format_name}")


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = LidarBridge()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
