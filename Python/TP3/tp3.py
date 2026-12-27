"""TP 3 | Tower of Hanoi. Reconstructed from the supplied starter file.

Run with Python 3.7 or newer, beside the original cobot.py.
    python tp3.py                 # Transfer three cubes from A to C
    python tp3.py --round-trip    # Step 4, one cube from A to B and back
Both modes use only the simulator's default points. No robot connection.
"""
import argparse

from cobot import Cobot, CobotError, BLOCK_H

height = {"A": 3, "B": 0, "C": 0}  # Bottom to top, A starts with 3, 2, 1.


def pick(robot, peg):
    """Lift the top cube and return vertically to the clearance height."""
    n = height[peg]
    if n == 0:
        raise CobotError("Cannot pick from empty position " + peg)
    x, y, z1 = robot.points[peg]
    # The first cube is already included in z1.
    z = z1 + (n - 1) * BLOCK_H
    safe = robot.z_safe()
    robot.go(x, y, safe)
    robot.go(x, y, z)
    robot.grab()
    height[peg] -= 1  # Update only after a successful grab.
    robot.go(x, y, safe)


def place(robot, peg):
    """Place the held cube one level above the existing stack."""
    x, y, z1 = robot.points[peg]
    z = z1 + height[peg] * BLOCK_H
    safe = robot.z_safe()
    robot.go(x, y, safe)
    robot.go(x, y, z)
    robot.release()
    height[peg] += 1  # A rejected release must not change our count.
    robot.go(x, y, safe)


def move(robot, src, dst):
    """Transfer exactly one cube."""
    pick(robot, src)
    place(robot, dst)


def hanoi(robot, n, src, dst, via):
    """Move n cubes. The largest of these can move only once uncovered."""
    if n <= 0:
        return
    hanoi(robot, n - 1, src, via, dst)
    move(robot, src, dst)
    hanoi(robot, n - 1, via, dst, src)


def main():
    parser = argparse.ArgumentParser(description="TP 3 simulation with three cubes")
    parser.add_argument("--round-trip", action="store_true",
                        help="move the top cube to B and back instead of solving Hanoi")
    args = parser.parse_args()
    height.update(A=3, B=0, C=0)
    robot = None
    try:
        robot = Cobot(real=False)
        robot.ready()
        if args.round_trip:
            move(robot, "A", "B")
            move(robot, "B", "A")
        else:
            hanoi(robot, 3, "A", "C", "B")
        robot.ready()
    except CobotError as error:
        print("STOPPED:", error)
        return 1
    finally:
        if robot is not None:
            robot.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
