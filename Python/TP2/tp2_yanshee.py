"""TP 2, Step 4. Reconstructed UBTECH Yanshee exercise using YanAPI 2.0.

    python tp2_yanshee.py                    # offline preview, no robot or SDK
    python tp2_yanshee.py --task dance       # preview greeting and dance only
    python tp2_yanshee.py --help             # options for a supervised lab test

For hardware use the lab's YanAPI.py. First review the code with the instructor,
check the connection and battery, and put the robot upright on clear, level
ground. Check that speed_v=1 is forward and euler-z gives yaw in degrees on
this firmware. Have a local stop ready: a lost connection can block SDK calls.
Use --ip 127.0.0.1 if executing on the robot itself. Select ONE live test.
The greeting follows our observation. The arm dance is new, since the original
choreography was unavailable. The elbow targets and turn controller are examples.
"""
import argparse
import math
import sys
import time
from ipaddress import IPv4Address

# Test a small change on each side, one servo at a time. API angles are in
# degrees, and the observed direction of elbow movement depends on mounting.
ELBOWS = (("RightElbowFlex", 85), ("LeftElbowFlex", 95))
TURN_GOAL = 180
TOLERANCE = 5
MAX_TURNS = 12
DANCE = ("right", "left", "both")  # Direction is from the robot's perspective.
BEAT = 0.5  # Extra pause after a completed action, in seconds.


def checked(reply):
    """YanAPI status queries return a dictionary with code 0 on success."""
    if not isinstance(reply, dict) or reply.get("code") != 0:
        raise RuntimeError("Unexpected YanAPI response: {}".format(reply))
    return reply.get("data", {})


def play(api, action, direction=""):
    """Wait for one stored action to finish. Never queue a failed action twice."""
    print("Motion: {} {}".format(action, direction).rstrip())
    if api is not None:
        ok = api.sync_play_motion(name=action, direction=direction, speed="slow", repeat=1)
        if not ok:
            raise RuntimeError("Motion failed: " + action)


def heading(api):
    """Read yaw after the robot settles. Reject missing or unstable readings."""
    time.sleep(0.5)
    readings = []
    for _ in range(3):
        data = checked(api.get_sensors_gyro())
        yaw = float(data["gyro"][0]["euler-z"])
        if not math.isfinite(yaw):
            raise RuntimeError("Invalid yaw reading")
        readings.append(yaw)
        time.sleep(0.1)
    # Comparing wrapped differences also works when readings straddle +/-180.
    if any(abs((x - readings[0] + 180) % 360 - 180) > 3 for x in readings):
        raise RuntimeError("Unstable heading. Check balance and sensor units.")
    return readings[-1]


def half_turn(api):
    """Target a half turn. One 'turn around' action has no fixed angle in the API."""
    print("Turn right toward 180 deg. Check yaw after each motion (tolerance 5 deg).")
    if api is None:
        return  # Do not invent a measured angle or a number of repetitions.

    start = heading(api)
    previous = 0
    for _ in range(MAX_TURNS):
        play(api, "turn around", "right")
        # Opposite headings are 180 degrees apart regardless of yaw sign.
        progress = abs((heading(api) - start + 180) % 360 - 180)
        print("Heading change: {:.1f} deg".format(progress))
        if abs(TURN_GOAL - progress) <= TOLERANCE:
            return
        increment = progress - previous
        if increment < 2:
            raise RuntimeError("No reliable progress toward the half turn.")
        if progress + increment > TURN_GOAL + TOLERANCE:
            raise RuntimeError("Another preset turn could overshoot. Check calibration.")
        previous = progress
    raise RuntimeError("Turn limit reached before the heading was confirmed.")


def greeting_and_dance(api):
    """Greet, then dance in place. No walking or turning commands in this mode."""
    print("Greeting")
    play(api, "raise", "both")
    if api is not None:
        time.sleep(BEAT)
    play(api, "reset")
    # Each pair of actions gives one lift and one return. Wait until the
    # robot has finished each preset before starting the half-second pause.
    print("New arm dance (0.5 s between actions)")
    for side in DANCE:
        if api is not None:
            time.sleep(BEAT)
        play(api, "raise", side)
        if api is not None:
            time.sleep(BEAT)
        play(api, "reset")


def walk_and_turn(api):
    """Reconstruct the walking and turning targets in the TP instructions."""
    print("Walk forward: 3 steps")
    if api is not None:
        try:
            # steps counts individual steps. Never use zero for the step count.
            ok = api.sync_do_motion_gait(speed_v=1, speed_h=0, steps=3, period=1, wave=False)
            if not ok:
                raise RuntimeError("Walking command failed")
        finally:
            # Leave gait mode and return to a standing posture before turning.
            checked(api.exit_motion_gait())
    half_turn(api)
    play(api, "reset")  # Stand by with both arms down.


def angle(api, joint):
    """Read the named joint, without assuming a universal neutral angle."""
    value = checked(api.get_servos_angles([joint]))[joint]
    if type(value) is not int or not 0 <= value <= 180:
        raise RuntimeError("Invalid elbow reading for " + joint)
    return value


def set_angle(api, joint, degrees):
    """Allow the requested one-second movement, then check the reported angle."""
    accepted = checked(api.set_servos_angles({joint: degrees}, runtime=1000))
    if accepted.get(joint) is not True:
        raise RuntimeError("Servo request rejected: " + joint)
    time.sleep(1.2)
    measured = angle(api, joint)
    print("  Target {} deg, readback {} deg".format(degrees, measured))
    if abs(measured - degrees) > 5:
        raise RuntimeError("Servo did not reach its target. Check the robot.")


def elbows(api):
    # Expected effect: a small movement of one forearm while the other stays
    # still. Record the actual effect on the robot before reporting it.
    for joint, target in ELBOWS:
        print("Servo: {} to {} deg, then restore its starting angle".format(joint, target))
        if api is None:
            continue
        initial = angle(api, joint)
        if not 0 < abs(target - initial) <= 15:
            raise RuntimeError("Check starting pose before testing " + joint)
        print("  Starting angle: {} deg".format(initial))
        set_angle(api, joint, target)
        # Only restore after a successful readback. Do not retry on lost contact.
        set_angle(api, joint, initial)


def run(api, task):
    """Run one supervised test, or preview both without sending any requests."""
    active = False
    try:
        if api is None:
            print("OFFLINE PREVIEW. No hardware connected. No measured results.")
        else:
            power = checked(api.get_robot_battery_info())
            if power["charging"] != 0 or not 20 <= power["percent"] <= 100:
                raise RuntimeError("Check the charging cable and battery before starting.")
            state = checked(api.get_current_motion_play_state())
            gait = checked(api.get_motion_gait_state())
            if state["status"].lower() != "idle" or gait["status"] not in (7, 8):
                raise RuntimeError("Robot is already active. Check it locally.")
            active = True
        if task in ("routine", "dance", "preview"):
            greeting_and_dance(api)
        if task in ("routine", "preview"):
            if api is not None:
                time.sleep(BEAT)
            walk_and_turn(api)
        if task in ("elbows", "preview"):
            elbows(api)
        return 0
    except (KeyboardInterrupt, Exception) as error:
        print("Stopped: {}".format(error or "interrupted"), file=sys.stderr)
        if active:
            print("Check the robot locally. Do not restart automatically.", file=sys.stderr)
            try:
                # This stops stored motions. It cannot cancel every servo command.
                checked(api.stop_play_motion())
            except (Exception, KeyboardInterrupt):
                print("Stop unconfirmed. Use the local stop.", file=sys.stderr)
        return 1


def main():
    parser = argparse.ArgumentParser(description="Preview the reconstructed Yanshee exercise.")
    parser.add_argument("--task", choices=("dance", "routine", "elbows"),
                        help="dance: greeting and arm dance only. routine: add three steps "
                             "and a half-turn. elbows: test two servos independently.")
    parser.add_argument("--ip", type=IPv4Address, help="Yanshee IPv4 address on the lab network")
    parser.add_argument("--execute", action="store_true", help="Send commands after instructor review")
    args = parser.parse_args()
    if not args.execute:
        if args.ip is not None:
            parser.error("Omit --ip for the offline preview.")
        return run(None, args.task or "preview")
    if not args.ip or not args.task:
        parser.error("Live tests require --ip and a task (dance, routine or elbows).")
    try:
        import YanAPI
        YanAPI.yan_api_init(str(args.ip))
    except Exception as error:
        print("Could not initialize the lab's YanAPI: {}".format(error), file=sys.stderr)
        return 1
    return run(YanAPI, args.task)


if __name__ == "__main__":
    sys.exit(main())
