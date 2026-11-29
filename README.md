# Team Wildcars

Python race-control skeleton for IEEE SoutheastCon 2027, with ROS 2 Jazzy integration for the Raspberry Pi. Local simulation requires Python 3.10 or newer. ROS nodes use the Pi's Jazzy-compatible Python environment. Run commands from this repository's root.

## Run locally

Create a virtual environment and select it in VS Code using Python Select Interpreter.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe main.py --simulate
```

The simulation uses only the Python standard library. In VS Code, the Wildcars simulated race debug configuration runs the same demonstration. It includes flag start, three completed laps, a pit stop, school flag raising, and final parking. Simulated timestamps are illustrative and do not represent actual race duration.

## Repository layout

```text
main.py                  Simulation or team adapter entry point
ros2/                    Jazzy interface definitions package
setup.py                 Standard Python/ROS package metadata
launch/                  ROS launch file
wildcars_ros/             Importable ROS node implementations
flag_raising.py           School flag target calculation
config/                  Race, hardware and vision configuration
control/                 Race state machine and pit-stop sequence
subsystems/vision/       Camera, flag, AprilTags and tire detection interface
subsystems/lidar/        Point input and obstacle processing interfaces
subsystems/navigation/   Navigation, positioning and tag passage candidates
subsystems/actuators/    Drive, gripper, servo and school flag interfaces
safety/                  Start and emergency button interfaces
simulation/              Explicit synthetic input events
scripts/                 Individual subsystem checks including school flag servo
tests/                   Race dispatch and school flag integration checks
legacy/                  Original team vision program and reference JSON
data/references/         Current race reference image and tag JSON
data/logs/               Runtime records
docs/                    Procedure and subsystem integration contracts
.vscode/                 Debug configuration and extension recommendations
```

Original AprilTag example images and chassis files retain their original paths. The root reference_tag.json is an existing sample, not an assignment loaded by the new controller.

## Vision on Raspberry Pi

The team's existing rpicam-vid capture, green HSV thresholds, upward movement threshold and tagStandard41h12 detector settings are used in the new vision modules. The original program is retained at legacy/vision_demo.py.

Use a compatible Python environment on Pi and install the existing requirements.txt dependencies. Their installation and hardware compatibility still need verification on Pi.

```bash
python -m pip install -r requirements.txt
python -m scripts.check_camera
```

The vision check requires rpicam-vid, a working camera and a graphical display for its preview. Press Q in the preview to quit. A terminal-only SSH session needs a display arrangement or a future headless check.

The new VisionSystem returns structured outputs and saves the first unambiguous pit ID from 1 to 3, along with a full reference frame. Each new instance learns a new assignment. Matching uses the decoded ID. The saved image supports inspection, rather than image-similarity matching.

## Integration status

main.py supports simulation and loading a team-provided RobotAdapter. RaceRunner already dispatches action changes once and handles stopping and resource cleanup. The team still needs to implement its concrete adapter, physical actions and sensor/button reads. Hardware placeholders raise NotImplementedError until their protocols, pins and calibration are defined. No physical motor stop is implemented yet.

ROS 2 operation uses the new race_controller node, which wraps the same race logic and connects to typed topics and an ExecuteManeuver action server. The Python RobotAdapter entry point remains available for direct integration. See the ROS 2 section below for the default Pi workflow.

The school flag servo uses gpiozero AngularServo on BCM GPIO18, initially uncontrolled, with a provisional raised target of 180 degrees in a 0 to 180 range. Calibrate this on the mechanism. Other servo applications remain placeholders. Tire detection, LiDAR processing, navigation and full-lap confirmation remain to be implemented. Tag reappearance alone can occur during backing up or a pit maneuver and must be gated by course progress.

Pit stop defaults to after lap 1, configurable to lap 2. Action-completion inputs indicate that a movement or timed sequence has ended. Physical tire-grip and release verification is deferred per team decision.

See docs/race_procedure.md and docs/subsystem_interfaces.md before connecting hardware. GitHub publication and Raspberry Pi deployment are separate steps.

## School flag and team integration

On Pi, install `requirements-pi.txt`. Then run the standalone bench check.

```bash
python -m pip install -r requirements-pi.txt
python -m scripts.check_school_flag --angle 180
```

The servo stays open until Enter is pressed. The race runner keeps it open across updates and requests the raise once when two laps have been completed. The original `from flag_raising import flag_raising` example is supported. No physical servo or camera has been validated by the local simulation.

For an unloaded bench servo, `--interactive --release-after 1` removes PWM one second after each entered target. This can reduce holding jitter but also releases holding torque. For ROS, set `flag_release_after:=1.0` only after verifying that the flag mechanism stays raised without active servo torque. The default 0.0 keeps the holding signal enabled. Pulse timing and power quality still require hardware validation.

When the team implements its adapter factory, launch it with the following form. `team_integration` is an example module name that still needs to be created.

```bash
python main.py --adapter team_integration:create_adapter
```

Read docs/subsystem_interfaces.md for the exact variables and action names. Variables from separate processes require an explicit communication channel.

Run the software integration checks without GPIO dependencies.

```bash
python -m unittest discover -v
```

## ROS 2 Jazzy on the Raspberry Pi

The wildcars_ros Python package is at the repository root. The wildcars_interfaces package is under ros2/wildcars_interfaces. Pass both paths explicitly to colcon and rosdep because the interface package is nested inside the repository. The Windows .venv is only for local simulation and cannot be copied to the Pi. Use the Pi's ROS-compatible Python environment.

From the repository root on the Pi, with Jazzy and colcon installed, run the following commands.

```bash
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths . ros2/wildcars_interfaces --ignore-src --rosdistro jazzy -y
colcon build --paths . ros2/wildcars_interfaces --symlink-install
source install/setup.bash
ros2 launch wildcars_ros race.launch.py
```

The default launch starts race control and a simulated school flag. It waits for a live emergency-stop input. The team's maneuver action server and button driver must be supplied before a physical race can run. The vision node is optional so it can be replaced with the team's existing ROS vision publisher.

To use this repository's camera code and the physical UK flag servo, first confirm the Pi's ROS Python environment can import cv2, numpy, pupil_apriltags and gpiozero. The pupil_apriltags dependency remains the version in requirements.txt and must be installed in the same Python environment as the vision executable. Then launch with the following arguments.

```bash
ros2 launch wildcars_ros race.launch.py start_vision:=true simulate_servo:=false raised_angle:=180.0
```

180 degrees is a provisional target to calibrate on the actual mechanism. GPIO18 uses BCM numbering. The separate school_flag process owns the servo, and race control requests raising when two laps have been completed. school_flag/command_sent reports a software command, without physical position sensing.

If the existing LiDAR driver publishes sensor_msgs/msg/LaserScan on /scan, enable the optional relay. These topic values are examples until verified on the Pi.

```bash
ros2 launch wildcars_ros race.launch.py start_lidar_bridge:=true lidar_topic:=/scan
```

For a PointCloud2 driver, set lidar_type:=point_cloud and choose the actual lidar_topic and a corresponding lidar_output_topic such as /lidar/points. The bridge preserves the incoming measurements and frame information. Obstacle processing and navigation still belong to the team's implementation.

The topic and action contract is documented in docs/subsystem_interfaces.md. ROS build products are ignored by Git. Package maintainer contact and license fields are placeholders for the team to complete before distributing a release.

Local checks cover Python packaging, race transitions and ROS event/action handling through transport stubs. Generated ROS interfaces, DDS communication, launch execution and GPIO must still be built and tested on the Pi because ROS 2 is not installed on this Windows computer.

