# Race procedure

The controller is a nonblocking state machine updated with input events and a monotonic timestamp. RaceRunner dispatches action changes once through RobotAdapter and continues polling its inputs. The team's concrete adapter must implement the physical actions and quick, fresh input reads.

1. Wait for the green flag rising event or the backup start button. Learn the assigned pit ID when a single valid ID is visible near the starting area.
2. With button start, keep all actuators still for at least five seconds. Flag start has no additional delay. The internal time budget starts when the robot receives the start event. A late button start does not extend the referee's clock, so official timing must be accounted for during integration.
3. Navigate the track. Confirm full-lap crossings through navigation and tag evidence. Count completed laps from zero.
4. After completed lap 1 by default, enter the assigned pit. The strategy can instead select lap 2.
5. Position the red tire, contract the internal gripper and withdraw it. Locate the blue tire, position the contracted gripper inside, expand and pick up. Retain the blue tire for the rest of the race. Action details such as arm lifting belong to the eventual actuator sequence.
6. Back out and continue the race. Physical grip/release checks are deferred. The sequence still needs motion-completion events or defined timing to advance.
7. Raise the school flag when two laps have been completed, at the start of the final lap.
8. After three completed laps, navigate to and finish in the assigned pit box. The final parking routine must satisfy the rule requiring more than 75 percent of the robot inside.
9. An emergency input or internal 180-second limit requests stop_all. STOPPED remains latched for this controller instance. Physical stopping must be implemented and validated in the hardware layer.

RaceRunner and the main adapter-loading entry point are implemented. The concrete team adapter and hardware validation remain pending. The camera read currently blocks while waiting for stream bytes and must not run on the emergency polling path. Keep camera processing separate or introduce bounded reads during integration.

The manual's detailed match-play section specifies raising the green flag. This follows the team's confirmed field behavior. Official rule updates and Q&A should be checked before competition.
