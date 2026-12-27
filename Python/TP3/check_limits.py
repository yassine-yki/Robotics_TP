"""Reproduce two deliberate errors in simulation. Does not accept hardware options."""
from cobot import Cobot, CobotError


def check(start, target, expected):
    robot = Cobot(real=False)
    try:
        robot.ready()
        for xyz in start:
            robot.go(*xyz)
        previous = robot.pose()
        print("Testing robot.go" + str(target))
        try:
            robot.go(*target)
        except CobotError as error:
            print("CobotError:", error)
            if expected not in str(error) or robot.pose() != previous:
                raise AssertionError("Unexpected refusal or pose change")
        else:
            raise AssertionError("Expected the simulator to refuse this move")
    finally:
        robot.close()


if __name__ == "__main__":
    check([(250, 0, 200), (250, 0, 100)], (250, 70, 100),
          "COLLISION, sideways movement too low")
    check([], (450, 0, 200), "allowed 150 to 400")
