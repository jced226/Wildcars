"""Manual Pi bench test using python -m scripts.check_school_flag."""

import argparse

from config.hardware_config import (
    SCHOOL_FLAG_MAX_ANGLE, SCHOOL_FLAG_MIN_ANGLE, SCHOOL_FLAG_RAISED_ANGLE,
)
from subsystems.actuators.school_flag import SchoolFlag


def main():
    parser = argparse.ArgumentParser(description="School flag servo bench test on BCM GPIO18")
    parser.add_argument("--angle", type=float, default=SCHOOL_FLAG_RAISED_ANGLE)
    parser.add_argument("--interactive", action="store_true",
                        help="Keep GPIO open and enter target angles until q is entered")
    args = parser.parse_args()
    flag = SchoolFlag(raised_angle=args.angle)
    try:
        print(f"GPIO backend: {type(flag.servo.pin_factory).__name__}")
        if args.interactive:
            # Bench-only control intentionally allows repeated target changes.
            # Production raise_flag() remains a one-shot race command.
            print("Servo control stays open. Enter an angle or q to quit.")
            while True:
                value = input("Target angle: ").strip()
                if value.lower() == "q":
                    break
                try:
                    angle = float(value)
                except ValueError:
                    print("Enter a numeric angle or q.")
                    continue
                if not SCHOOL_FLAG_MIN_ANGLE <= angle <= SCHOOL_FLAG_MAX_ANGLE:
                    print(f"Use an angle from {SCHOOL_FLAG_MIN_ANGLE} to {SCHOOL_FLAG_MAX_ANGLE}.")
                    continue
                flag.servo.angle = angle
                print(f"Target requested: {angle} degrees; physical position is not measured.")
            return
        flag.raise_flag()
        print(f"Servo target: {args.angle} degrees")
        # Only the bench test waits for Enter. The race main never calls input().
        input("Press Enter to end the bench test and release the servo. ")
    except KeyboardInterrupt:
        print("\nBench test stopped.")
    finally:
        flag.close()


if __name__ == "__main__":
    main()
