"""Standard ament Python package containing the race core and ROS nodes."""
from setuptools import find_packages, setup

packages = find_packages(
    include=["config*", "control*", "subsystems*", "wildcars_ros*"],
)

setup(
    name="wildcars_ros",
    version="0.1.0",
    # All packages are relative to setup.py. This supports both regular
    # installation and setuptools develop as invoked by --symlink-install.
    packages=packages,
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/wildcars_ros"]),
        ("share/wildcars_ros", ["package.xml"]),
        ("share/wildcars_ros/launch", ["launch/race.launch.py"]),
    ],
    install_requires=["setuptools"],
    zip_safe=False,
    maintainer="Team Wildcars",
    maintainer_email="wildcars@example.com",
    description="ROS 2 Jazzy nodes for Wildcars",
    license="TODO",
    entry_points={"console_scripts": [
        "race_controller = wildcars_ros.race_node:main",
        "school_flag = wildcars_ros.flag_node:main",
        "vision = wildcars_ros.vision_node:main",
        "lidar_bridge = wildcars_ros.lidar_bridge:main",
    ]},
)
