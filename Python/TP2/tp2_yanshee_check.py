"""TP 2, step 3. Reconstructed status check for UBTECH Yanshee.

Run without arguments to preview the requests offline.
On the same network as the robot: python tp2_yanshee_check.py --ip ROBOT_IP
On the robot itself, the equivalent address is 127.0.0.1.

This uses only Python 3's standard library and the Yanshee REST API.
It does not need the original YanAPI.py file or issue any motion commands.
"""

import argparse
import http.client
import json
import sys
from ipaddress import IPv4Address

VERSION = "/v1/devices/versions?type=core"
BATTERY = "/v1/devices/battery"


def read(ip, path):
    """Make one read-only request and always release the connection."""
    connection = http.client.HTTPConnection(str(ip), 9090, timeout=5)
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError("HTTP status {}".format(response.status))
        reply = json.loads(response.read().decode("utf-8"))
        if not isinstance(reply, dict) or reply.get("code") != 0:
            reason = reply.get("msg") if isinstance(reply, dict) else None
            raise ValueError(reason or "Robot did not confirm success")
        if not isinstance(reply.get("data"), dict):
            raise ValueError("Robot returned no data object")
        return reply["data"]
    finally:
        connection.close()


def check(ip):
    # A failed version query should not prevent a separate battery check.
    failed = False
    for label, path in [("Core version", VERSION), ("Battery", BATTERY)]:
        try:
            result = read(ip, path)
            if path == VERSION:
                # YanAPI equivalent: get_robot_version_info("core")
                core = result.get("core")
                if not core:
                    raise ValueError("Core version missing")
                print("Core version:", core)
            else:
                # YanAPI equivalent: get_robot_battery_info()
                percent = result.get("percent")
                if type(percent) is not int or not 0 <= percent <= 100:
                    raise ValueError("Missing or invalid battery percentage")
                print("Battery: {}%".format(percent))
                if "voltage" in result:
                    print("Voltage: {} mV".format(result["voltage"]))
                print("Charging:", {0: "no", 1: "yes"}.get(result.get("charging"), "unknown"))
        except (OSError, http.client.HTTPException, ValueError) as error:
            failed = True
            print("{} unavailable: {}".format(label, error), file=sys.stderr)
    return int(failed)


def main():
    parser = argparse.ArgumentParser(description="Check Yanshee status without moving it.")
    parser.add_argument("--ip", type=IPv4Address, help="Your robot's IPv4 address")
    args = parser.parse_args()
    if args.ip is None:
        print("Offline preview. No robot contacted and no measurements taken.")
        print("GET", VERSION)
        print("GET", BATTERY)
        return 0
    try:
        return check(args.ip)
    except KeyboardInterrupt:
        print("Cancelled. Connection closed.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
