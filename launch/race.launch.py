"""Jazzy entry point; existing LiDAR/navigation drivers start separately."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("simulate_servo", default_value="true"),
        DeclareLaunchArgument("start_vision", default_value="false"),
        DeclareLaunchArgument("raised_angle", default_value="180.0"),
        DeclareLaunchArgument("flag_release_after", default_value="0.0"),
        DeclareLaunchArgument("pit_after_lap", default_value="1"),
        DeclareLaunchArgument("start_lidar_bridge", default_value="false"),
        DeclareLaunchArgument("lidar_topic", default_value="/scan"),
        DeclareLaunchArgument("lidar_output_topic", default_value="/lidar/scan"),
        DeclareLaunchArgument("lidar_type", default_value="laser_scan"),
        Node(package="wildcars_ros", executable="school_flag", output="screen", parameters=[{
            "simulate_servo": ParameterValue(LaunchConfiguration("simulate_servo"), value_type=bool),
            "raised_angle": ParameterValue(LaunchConfiguration("raised_angle"), value_type=float),
            "release_after": ParameterValue(LaunchConfiguration("flag_release_after"), value_type=float),
        }]),
        Node(package="wildcars_ros", executable="race_controller", output="screen", parameters=[{
            "pit_after_lap": ParameterValue(LaunchConfiguration("pit_after_lap"), value_type=int),
        }]),
        Node(package="wildcars_ros", executable="vision", output="screen",
             condition=IfCondition(LaunchConfiguration("start_vision"))),
        Node(package="wildcars_ros", executable="lidar_bridge", output="screen",
             condition=IfCondition(LaunchConfiguration("start_lidar_bridge")), parameters=[{
                 "input_topic": LaunchConfiguration("lidar_topic"),
                 "output_topic": LaunchConfiguration("lidar_output_topic"),
                 "input_type": LaunchConfiguration("lidar_type"),
             }]),
    ])
