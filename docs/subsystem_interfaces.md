# Subsystem inputs and outputs

## ROS 2 Jazzy contract

ROS operation uses the root wildcars_ros package and ros2/wildcars_interfaces. Build with both paths explicitly listed, as shown in README.md. race_controller subscribes to the following relative topic names. Default names resolve under the root namespace and can be remapped with ROS arguments.

| Topic | Type | Publisher responsibility |
| --- | --- | --- |
| vision/state | wildcars_interfaces/msg/VisionState | Publish fresh camera results repeatedly. start_flag_raised remains true after detection; assigned_tag_id is 0 until known, then 1..3. Restart vision and race control together for a new race. |
| safety/start_button | std_msgs/msg/Bool | Publish debounced button state; the receiver detects rising edges. |
| safety/emergency_stop | std_msgs/msg/Bool | Publish the physical stop level repeatedly, at least 5 Hz. True means stop. |
| navigation/completed_laps | std_msgs/msg/UInt32 | Publish confirmed completed laps as absolute counts 0, 1, 2, 3. Advance by one only while race/status reports RACING. Tag visibility alone is insufficient. |

Race control publishes race/status as wildcars_interfaces/msg/RaceStatus, robot/stop_requested as std_msgs/msg/Bool, and school_flag/request as std_msgs/msg/Bool. Commands and stop levels are refreshed at 50 Hz. The school_flag node publishes school_flag/command_sent at 10 Hz. All control topics use reliable volatile delivery with depth 10; publishers supplying inputs must offer compatible QoS. LiDAR uses the standard sensor-data QoS profile.

The motor/maneuver implementation must honor robot/stop_requested=True immediately, cancel its current motion and default to stopped until a fresh False arrives. It must also stop if the command heartbeat disappears. An independent physical emergency-stop circuit remains necessary. A topic cannot guarantee stopping after process or network failure.

Race control waits for the first emergency input before proceeding. A held emergency input latches STOPPED. Emergency, vision and flag input timeouts default to 2 seconds; the school flag detaches PWM after 1 second without a fresh request. Restart the complete race after a latched stop. Heartbeats should be published from actual fresh sensor results rather than repeatedly recycling stale camera data.

### Maneuver action server

The team supplies an action server named robot/execute_maneuver using wildcars_interfaces/action/ExecuteManeuver. Its goal contains command and assigned_tag_id, with 0 meaning unknown. The command names and completion semantics are in the table below. Navigation handles its own motor output and sensor inputs, including the existing LiDAR topic or optional relay.

The result contains success and message. Feedback contains stage. The client waits for the previous action's canceled/finished result before sending the replacement. It discards results from canceled actions. Servers must honor cancellation, stop motion before returning canceled, reject unsupported commands and report failures instead of reporting success for placeholders.

navigate_race runs continuously until canceled; publish completed laps through navigation/completed_laps. All other successful action results map automatically to the matching RaceInputs completion event. The shared input contract below also remains available for the direct Python adapter workflow.

Race control stops on unavailable/rejected/failed maneuvers. Goal acceptance and cancellation have a configurable 3-second response timeout. The total race limit remains 180 seconds. These transport deadlines require verification on the Pi.

### UK school flag

school_flag is a complete GPIO wrapper around the existing SchoolFlag controller. The launch defaults to simulate_servo=true. Set simulate_servo=false to use AngularServo on BCM GPIO18. Calibrate raised_angle before track operation. The request is repeated while the flag should remain raised, and a stop detaches PWM. command_sent indicates a target was issued rather than measured position. After a stop, restart the race nodes before running again.

## Direct Python adapter contract

The integration point is RobotAdapter in control/robot_adapter.py. The team implements four methods. Launch the integration using `python main.py --adapter team_integration:create_adapter`. In this example, the team creates team_integration.py and its create_adapter() factory returns the adapter object. That concrete module still needs to be implemented.

`read_inputs()` returns RaceInputs. `start_action(action, assigned_tag_id)` starts a maneuver without blocking and replaces the previous action. `stop_all()` cancels pending actions and stops the adapter's actuators. `close()` releases resources. The main program manages the UK school flag separately.

Deliver each event once. Programs in separate processes need an explicit communication channel. If subsystems are imported into the same process, the adapter can read their results directly. For separate processes, the adapter must receive messages and map them to this contract.

## Variables received by the main program

| RaceInputs variable | Type | When to provide it |
| --- | --- | --- |
| was_flag_raised | bool event | Vision detects the green start flag rising |
| start_button_pressed | bool event | Backup start button press, after debouncing |
| emergency_stop | bool level | True for the entire time the emergency stop is active |
| assigned_tag_id | int or None | Assigned ID 1, 2 or 3; None until known |
| lap_crossed | bool event | Navigation confirms a complete circuit |
| assigned_pit_reached | bool event | find_assigned_pit reaches the assigned box |
| positioning_complete | bool event | Red tire positioning or blue tire gripper alignment finishes for the active action |
| release_motion_complete | bool event | Gripper contraction and withdrawal finish, releasing the red tire |
| pickup_motion_complete | bool event | Gripper insertion, expansion and blue tire pickup finish |
| backup_complete | bool event | Pit back-out maneuver finishes |
| finish_parking_complete | bool event | Final parking in the assigned box finishes |

For example, the adapter can return the following snapshot. Deliver was_flag_raised once, then reset it to False on subsequent reads.

```python
return RaceInputs(
    was_flag_raised=vision_result.was_flag_raised,
    assigned_tag_id=vision_result.assigned_tag_id,
    emergency_stop=emergency_button_active,
)
```

VisionSystem.process(frame) already produces the first two variables. lap_crossed must come from full-circuit confirmation. The same AprilTag can reappear while reversing or maneuvering in the pit. Reappearance after five missing frames alone does not establish a lap.

## Commands received by subsystems

RaceRunner calls start_action once when the maneuver changes. The action continues until replaced, completed or stopped. read_inputs() continues running in the meantime.

| Command | Adapter responsibility | Completion event |
| --- | --- | --- |
| navigate_race | Follow the track and avoid obstacles using continuously updated sensor data | lap_crossed for each confirmed full circuit |
| find_assigned_pit | Scan tags, match assigned_tag_id and approach the correct box | assigned_pit_reached |
| position_red_tire | Position the red tire for release | positioning_complete |
| release_red_tire | Contract the gripper and withdraw it | release_motion_complete |
| locate_and_position_blue_tire | Locate the blue tire and align/insert the contracted gripper | positioning_complete |
| pick_up_blue_tire | Expand the gripper and pick up the blue tire | pickup_motion_complete |
| back_out | Reverse out and prepare to resume racing | backup_complete |
| park_in_assigned_pit | Navigate to the assigned box and park with more than 75 percent of the robot inside | finish_parking_complete |

raise_school_flag is handled directly by the school flag controller while the previous navigation action remains active. stop_all and stop_waiting_for_pit_id call the adapter's stop_all() method instead of starting an ordinary maneuver.

When changing actions, cancel previous work and discard its pending events. Late results from an old action must not complete a new action. This is especially important for positioning_complete, which serves two different phases.

## Internal subsystem data

| Producer | Output | Consumer |
| --- | --- | --- |
| StartFlagDetector | One-update was_flag_raised event | RaceInputs and race controller |
| VisionSystem | assigned_tag_id, visible_tag_ids, reference_visible | Race controller and navigation |
| Camera | BGR image frame | VisionSystem and tire detector |
| TagPassageDetector | Reference reappearance candidate | Navigation full-lap confirmation |
| Navigation | One-update lap_crossed after confirming a full circuit | Race controller |
| LiDAR | Point array, format and units pending | Obstacle processor |
| Obstacle processor | Front obstacle and usable side clearance, schema pending | Navigation |
| Tire detector | Blue tire center and alignment error, units pending | Positioning |
| Positioning | assigned_pit_reached, positioning_complete, backup_complete | Pit state machine |
| Actuator sequence | release_motion_complete, pickup_motion_complete | Pit state machine |
| Final parking | finish_parking_complete | Race controller |
| Buttons | start_button_pressed, emergency_stop | Race controller |
| Race controller | Action name | RaceRunner and team adapter |

The first valid pit assignment remains fixed for the race. was_flag_raised is the Python name for the earlier wasFlagRaised concept. RaceState.school_flag_raised records a raise request rather than measured servo position.

Completion events can be produced after a timed sequence or the team's defined motion completes. Physical grip/release verification is deferred until bench testing.

Input reads must be quick and fresh. Camera/LiDAR capture and processing must run outside the main loop if they can block it. The adapter must propagate failures and avoid running indefinitely on stale data. Select and test this mechanism during hardware integration.
