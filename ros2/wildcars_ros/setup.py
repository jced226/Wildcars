"""Install ROS wrappers and the existing core from this repository checkout."""
from pathlib import Path
from setuptools import find_packages, setup

root = Path(__file__).resolve().parents[2]
core_packages = find_packages(str(root), include=["config*", "control*", "subsystems*"])

setup(
    name="wildcars_ros",
    version="0.1.0",
    packages=["wildcars_ros"] + core_packages,
    package_dir={"": str(root), "wildcars_ros": "wildcars_ros"},
    py_modules=["flag_raising"],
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
