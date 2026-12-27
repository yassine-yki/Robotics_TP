"""TP 3 - Group: ....   Members: ....

    python tp3_starter.py                       simulation
    python tp3_starter.py points_G1.json        real robot (your turn only!)
"""
import sys
from cobot import Cobot, CobotError, BLOCK_H

height = {"A": 3, "B": 0, "C": 0}      # number of blocks on each position


def pick(robot, peg):
    """Take the top block of the stack on peg, then go back up."""
    x, y, z1 = robot.points[peg]
    # TODO 1: compute z for the top block (z1 is the height for ONE block)
    # TODO 2: go above the stack, go down, grab, go up
    # TODO 3: update height[peg]


def place(robot, peg):
    """Put the held block on top of the stack on peg, then go back up."""
    # TODO 4


def move(robot, src, dst):
    """Move one block from src to dst."""
    pick(robot, src)
    place(robot, dst)


def hanoi(robot, n, src, dst, via):
    """Move n blocks from src to dst, using via."""
    # TODO 5 (Step 5): recursive function


def main():
    points = sys.argv[1] if len(sys.argv) > 1 else None
    robot = None
    try:
        robot = Cobot(points, real=points is not None)
        robot.ready()
        move(robot, "A", "B")               # Step 4
        # hanoi(robot, 3, "A", "C", "B")    # Step 5: replaces the line above
        robot.ready()
    except CobotError as e:
        print("STOPPED:", e)
    finally:
        if robot is not None:
            robot.close()


if __name__ == "__main__":
    main()
