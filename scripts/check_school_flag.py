"""Manual Pi bench test using python -m scripts.check_school_flag."""

import argparse

from config.hardware_config import SCHOOL_FLAG_RAISED_ANGLE
from subsystems.actuators.school_flag import SchoolFlag


def main():
    parser = argparse.ArgumentParser(description="School flag servo bench test on BCM GPIO18")
    parser.add_argument("--angle", type=float, default=SCHOOL_FLAG_RAISED_ANGLE)
    args = parser.parse_args()
    flag = SchoolFlag(raised_angle=args.angle)
    try:
        flag.raise_flag()
        print(f"Servo target: {args.angle} degrees")
        # Only the bench test waits for Enter. The race main never calls input().
        input("Press Enter to end the bench test and release the servo. ")
    finally:
        flag.close()


if __name__ == "__main__":
    main()
