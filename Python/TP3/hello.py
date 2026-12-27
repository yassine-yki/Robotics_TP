"""TP 3, Step 2. Navigate from B to C with the supplied simulator only."""
from cobot import Cobot, CobotError


def main():
    robot = Cobot()  # No points file and no hardware connection.
    try:
        robot.ready()
        print("tool:", robot.pose())
        robot.go(250, 0, 200)
        robot.go(250, 0, 100)

        # Raise vertically, cross at the clearance height, then descend.
        clearance = robot.z_safe()
        robot.go(250, 0, clearance)
        robot.go(250, 70, clearance)
        robot.go(250, 70, 100)
        print("destination:", robot.pose())
        robot.ready()
    except CobotError as error:
        print("STOPPED:", error)
        return 1
    finally:
        robot.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
