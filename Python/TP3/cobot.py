"""cobot.py - helper for TP 3 (Dobot Magician E6). Supplied: do not modify.

The same class drives a SIMULATED robot (default) or the REAL robot.
Every movement is checked against a small model of the table (reach, height,
collisions with the blocks, Hanoi rule) BEFORE it is sent to the robot.

    python cobot.py teach G1          practise in simulation (points_G1_sim.json)
    python cobot.py teach G1 --real   teach the real robot (points_G1.json)

Simulation: Python 3.7+, nothing to install.
Real robot: Python 3.10+ and  pip install DobotTCP
"""
import json
import math
import os
import sys
import time

# ---------------------------------------------------------------- lab settings
# To be checked by the instructor before the session.
ROBOT_IP = "192.168.5.1"
TOOL = "sucker"             # "sucker", "flexgripper", "servogripper" or "none"
SERVO_OPEN, SERVO_CLOSE = 1, 2   # state groups, only for "servogripper"
PAYLOAD_KG = 0.3            # tool + one block
SPEED = 20                  # global speed, % of the maximum
READY = (0, 0, -90, 0, 90, 0)    # joints (deg): arm raised, tool pointing down
BLOCK_H = 30.0              # height of one block, mm
R_MIN, R_MAX = 150.0, 400.0  # allowed distance from the base axis, mm
Z_MAX = 450.0               # highest allowed position, mm

# Points used by the simulator when no file has been taught (mm).
SIM_POINTS = {"A": [250.0, -70.0, 60.0],
              "B": [250.0, 0.0, 60.0],
              "C": [250.0, 70.0, 60.0]}
TOL = 3.0                   # position tolerance of the checks, mm


class CobotError(Exception):
    """The movement was refused, or the robot reported a problem."""


def load_points(filename, real):
    try:
        with open(filename, encoding="utf-8") as f:
            data = json.load(f)
        if real and data["robot"] != "real":
            raise CobotError("%s was taught in simulation: teach it on the real robot"
                             % filename)
        return {name: data["points"][name] for name in "ABC"}
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise CobotError("Cannot use the points file %s (%r)" % (filename, e))


class Cobot:
    """robot = Cobot()                              simulation
       robot = Cobot("points_G1.json", real=True)   real robot"""

    def __init__(self, points=None, real=False, blocks=3, teaching=False):
        if real and points is None and not teaching:
            raise CobotError("Real robot: give the file of points you taught")
        self.points = load_points(points, real) if points else dict(SIM_POINTS)
        self.real = real
        self.teaching = teaching
        # stacks: bottom -> top. Block 1 is the smallest, it starts on top.
        self.stacks = {name: [] for name in self.points}
        self.stacks["A"] = list(range(blocks, 0, -1))
        self.held = None
        self.xyz = (300.0, 0.0, 300.0)
        self.rot = (180.0, 0.0, 0.0)
        self._bot = self._tool = None
        if real:
            self._connect()

    # ------------------------------------------------------ what you can call
    def ready(self):
        """Go to the READY position: arm raised, tool pointing down."""
        x, y, z = self.xyz
        if not self.teaching and z < self.z_safe():
            self.go(x, y, self.z_safe())           # leave the blocks first
        self._say("ready")
        if self.real:
            self._send(self._bot.MoveJJ, *READY)
            self._send(self._read_pose)
        else:
            self.xyz = (300.0, 0.0, 300.0)

    def pose(self):
        """Return (x, y, z) of the tool in mm, in the base frame."""
        return self.xyz

    def go(self, x, y, z):
        """Move in a straight line to (x, y, z) in mm, tool pointing down."""
        self._check_limits(x, y, z)
        if not self.teaching:
            self._check_collision(x, y, z)
        self._say("go      x=%.1f  y=%.1f  z=%.1f" % (x, y, z))
        if self.real:
            self._send(self._bot.MoveLP, *[round(v, 3) for v in (x, y, z) + self.rot])
        self.xyz = (float(x), float(y), float(z))

    def grab(self):
        """Take the block that is under the tool."""
        if self.held is not None:
            raise CobotError("grab: the tool already holds block %d" % self.held)
        peg = self._peg_under_tool()
        stack = self.stacks.get(peg, [])
        if not stack or abs(self.xyz[2] - self._touch_z(peg, len(stack))) > TOL:
            raise CobotError("grab: no block at the tip of the tool")
        self._send(self._actuate, True)
        self.held = stack.pop()
        self._say("grab    block %d on %s" % (self.held, peg))

    def release(self):
        """Put down the block held by the tool."""
        if self.held is None:
            raise CobotError("release: the tool holds nothing")
        peg = self._peg_under_tool()
        if peg is None:
            raise CobotError("release: the tool is not above A, B or C")
        stack = self.stacks[peg]
        if abs(self.xyz[2] - self._touch_z(peg, len(stack) + 1)) > TOL:
            raise CobotError("release: wrong height, the block would fall")
        if stack and stack[-1] < self.held:
            raise CobotError("release: block %d on block %d is forbidden"
                             % (self.held, stack[-1]))
        self._send(self._actuate, False)
        stack.append(self.held)
        self._say("release block %d on %s   %s" % (self.held, peg, self.stacks))
        self.held = None

    def z_safe(self):
        """Height at which a carried block passes above a stack of 3 blocks."""
        return max(p[2] for p in self.points.values()) + 3 * BLOCK_H + 40.0

    def close(self):
        """Always call it at the end (finally): stop, disable, disconnect."""
        if self._bot is None:
            return
        for action in (self._bot.Stop, self._bot.DisableRobot, self._bot.Disconnect):
            try:
                action()
            except Exception as e:
                print("close:", e)
        self._bot = None

    # ----------------------------------------------------------------- checks
    def _touch_z(self, peg, level):
        return self.points[peg][2] + (level - 1) * BLOCK_H

    def _peg_under_tool(self):
        x, y, _ = self.xyz
        for name, p in self.points.items():
            if math.hypot(x - p[0], y - p[1]) <= TOL:
                return name
        return None

    def _check_limits(self, x, y, z):
        r = math.hypot(x, y)
        if not R_MIN <= r <= R_MAX:
            raise CobotError("go: distance %.0f mm from the base, allowed %.0f to %.0f"
                             % (r, R_MIN, R_MAX))
        if z > Z_MAX:
            raise CobotError("go: z=%.0f mm is above %.0f" % (z, Z_MAX))
        if not self.teaching and z < min(p[2] for p in self.points.values()) - TOL:
            raise CobotError("go: z=%.0f mm is too low, the tool would hit the table" % z)

    def _check_collision(self, x, y, z):
        x0, y0, z0 = self.xyz
        hang = BLOCK_H if self.held is not None else 0.0
        sideways = math.hypot(x - x0, y - y0) > TOL
        if sideways:
            top = max(p[2] + (len(self.stacks[n]) - 1) * BLOCK_H
                      for n, p in self.points.items())
            if min(z, z0) - hang < top + TOL:
                raise CobotError("go: COLLISION, sideways movement too low (z=%.0f)"
                                 % min(z, z0))
            return
        for name, p in self.points.items():
            if math.hypot(x - p[0], y - p[1]) <= TOL:
                limit = self._touch_z(name, len(self.stacks[name])) + hang
                if z < limit - TOL:
                    raise CobotError("go: COLLISION with the stack on %s" % name)

    # ------------------------------------------------------------- real robot
    def _say(self, text):
        print("[%s] %s" % ("REAL" if self.real else "SIM ", text))

    def _connect(self):
        try:
            import DobotTCP
        except (ImportError, SyntaxError, TypeError) as e:
            raise CobotError("DobotTCP needs Python 3.10+ and 'pip install DobotTCP' (%s)" % e)
        if input("Working area clear, one hand on the emergency stop? Type GO: ").strip() != "GO":
            raise CobotError("Start cancelled")
        self._bot = bot = DobotTCP.Dobot(ip=ROBOT_IP)
        bot.SetDebugLevel(0)
        try:
            bot.Connect()
            if bot.connection is None:
                raise CobotError("No robot at %s: check the cable and the address of the PC"
                                 % ROBOT_IP)
            bot.EnableRobot(PAYLOAD_KG)
            bot.User(0)
            bot.Tool(0)
            bot.SpeedFactor(SPEED)
            if TOOL == "sucker":
                self._tool = DobotTCP.Sucker(bot)
            elif TOOL == "flexgripper":
                self._tool = DobotTCP.FlexGripper(bot)
            elif TOOL == "servogripper":
                self._tool = DobotTCP.ServoGripper(bot)
            elif TOOL != "none":
                raise CobotError("Unknown TOOL: %r" % TOOL)
            self._actuate(False)        # tool open / suction off
            self._read_pose()
        except CobotError:
            self.close()
            raise
        except Exception as e:
            self.close()
            raise CobotError(str(e))
        except BaseException:
            self.close()
            raise

    @staticmethod
    def _send(command, *args):
        try:
            return command(*args)
        except Exception as e:
            raise CobotError("robot: %s" % e)

    def _read_pose(self):
        values = [float(v) for v in self._bot.GetPose(0, 0)[1].split(",")]
        self.xyz, self.rot = tuple(values[:3]), tuple(values[3:6])

    def _actuate(self, closed):
        if self._tool is None:          # simulation, or TOOL = "none"
            return
        if TOOL == "sucker":
            self._tool.On() if closed else self._tool.Off()
        elif TOOL == "flexgripper":
            self._tool.Close() if closed else self._tool.Open()
        else:
            self._tool.SetState(SERVO_CLOSE if closed else SERVO_OPEN)
        time.sleep(1.0)                 # let the tool act before moving


def teach(group, real):
    """Move the tool step by step with the keyboard and save A, B and C."""
    filename = "points_%s%s.json" % (group, "" if real else "_sim")
    print("Commands:  x 10 | y -5 | z -2   move by that many mm (20 at most)\n"
          "           save A | save B | save C   memorise the point\n"
          "           quit")
    robot = Cobot(real=real, teaching=True)
    taught = {}
    try:
        robot.ready()
        while True:
            print("tool at x=%.1f  y=%.1f  z=%.1f   saved: %s"
                  % (robot.pose() + (" ".join(sorted(taught)) or "-",)))
            words = input("> ").split()
            try:
                if words == ["quit"]:
                    break
                name, value = words
                if name == "save" and value.upper() in ("A", "B", "C"):
                    taught[value.upper()] = list(robot.pose())
                elif name in ("x", "y", "z"):
                    step = float(value)
                    if not abs(step) <= 20:
                        raise CobotError("20 mm at most per step")
                    p = list(robot.pose())
                    p["xyz".index(name)] += step
                    robot.go(*p)
                else:
                    print("Unknown command")
            except (ValueError, CobotError) as e:
                print("Refused:", e)
        if len(taught) == 3:
            if os.path.exists(filename):
                print("Replacing", filename)
            with open(filename, "w", encoding="utf-8") as f:
                json.dump({"robot": "real" if real else "simulation", "points": taught},
                          f, indent=2)
            print("Saved in", filename)
        else:
            print("Nothing saved: A, B and C are all needed")
    finally:
        robot.close()


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--real"]
    if len(args) == 2 and args[0] == "teach":
        teach(args[1], "--real" in sys.argv)
    else:
        print(__doc__)
