"""Shared entry point for simulation and team subsystem integration.

The adapter supplies RaceInputs, RaceController selects actions, and
RaceRunner dispatches commands to the subsystem implementations.
"""
import argparse
from importlib import import_module

from control.race_runner import RaceRunner
from simulation.simulated_inputs import demo_events
from simulation.robot_adapter import SimulatedRobotAdapter
from subsystems.actuators.school_flag import SchoolFlag, SimulatedSchoolFlag


def load_adapter(specification):
    """Example adapter specification: team_integration:create_adapter."""
    module_name, separator, factory_name = specification.partition(":")
    if not separator or not module_name or not factory_name:
        raise ValueError("Use --adapter module:factory_function")
    factory = getattr(import_module(module_name), factory_name)
    adapter = factory()
    required = ("read_inputs", "start_action", "stop_all", "close")
    if not all(callable(getattr(adapter, name, None)) for name in required):
        raise TypeError(f"The adapter must implement {required}")
    return adapter


def main():
    parser = argparse.ArgumentParser(description="Wildcars race control")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--simulate", action="store_true", help="Demonstration race without GPIO")
    mode.add_argument("--ros", action="store_true", help="Run the Jazzy race node after sourcing the ROS workspace")
    mode.add_argument("--adapter", help="Team hardware integration, module:factory_function")
    args = parser.parse_args()
    if args.ros:
        try:
            from wildcars_ros.race_node import main as ros_main
        except ImportError as error:
            parser.error(f"Build and source the ROS workspace first: {error}")
        ros_main(args=[])
        return
    if args.simulate:
        # Use the same runner with simulated input producers and actuators.
        # Timestamps are synthetic; this demonstration does not wait in real time.
        runner = RaceRunner(SimulatedRobotAdapter(), SimulatedSchoolFlag())
        try:
            for now, inputs in demo_events():
                command = runner.step(inputs, now)
                state = runner.controller.state
                print(f"{now:5.1f}s | {state.phase.name:16} | laps={state.lap_counter} | {command}")
        finally:
            runner.close()
        return

    # Load team subsystems through their adapter factory. This program owns
    # the school flag servo, with configurable GPIO18 settings and target angle.
    adapter = load_adapter(args.adapter)
    try:
        flag = SchoolFlag()
    except BaseException:
        try:
            adapter.stop_all()
        finally:
            adapter.close()
        raise
    RaceRunner(adapter, flag).run()


if __name__ == "__main__":
    main()
