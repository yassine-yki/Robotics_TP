"""TP 2, Step 2. Motion sequence for the two-wheeled UGOT balancing car.

    python tp2_ugot.py                         # Offline preview, no SDK needed
    python tp2_ugot.py --help                  # Options for lab use

For a live run, install ugot==0.2.13, check the robot with tp2_ugot_check.py,
and get instructor approval. Verify the IP, use a clear level floor, keep
hands clear and be ready to stop the car locally if communication fails.
Do not leave the car balancing unattended after the program ends.
"""

import argparse
from ipaddress import IPv4Address
import math
import sys
import time

# Positive angles turn left, negative angles turn right. The three turns
# cancel out, so the dance ends facing the same way it started.
SWAY = (15, -30, 15)
MODEL = "balance"


def sequence(car, dance_id=None, dance_seconds=None):
    """Run the five requested steps. The caller always handles the final stop."""
    car.balance(True)
    car.wait(2, "Allow the car to balance")

    # 1. The car's controller limits the move to two seconds, even if Wi-Fi drops.
    car.forward(speed=15, seconds=2)

    # 2. Stop travelling, keep balancing, then pause for one full second.
    car.balance(False)
    car.wait(1, "Pause")
    car.balance(True)

    # 3. Specify a target angle, not just a timed rotation.
    car.turn(degrees=-90, speed=45)

    # 4. Use an approved onboard action if supplied. The SDK does not document
    # a universal Dance ID, so the default is a predefined Python routine.
    if dance_id:
        car.preset(dance_id, dance_seconds)
    else:
        print("Sway dance (predefined in Python)")
        for angle in SWAY:
            car.turn(degrees=angle, speed=30)

    # 5. For this car, standing means stationary with active balance.
    # The finally block below requests that state, even on an interrupted run.


def checked(reply):
    """Stop the sequence if the robot rejects a request."""
    if reply.code != 0:
        raise RuntimeError(f"UGOT error {reply.code}: {reply.msg}")
    return reply


class Car:
    """Use the SDK's gRPC services so each request has a timeout and status."""

    def __init__(self, ip):
        self.ip = ip
        self.channel = None
        self.started = False

    def connect(self):
        if self.ip is None:
            print("OFFLINE PREVIEW | No hardware connected. Waits are skipped.")
            return

        # Load hardware dependencies only for a live run. No motion is sent
        # until both the model and the power supply have been checked.
        import grpc
        from ugot.src.device_client import device_pb2, device_pb2_grpc
        from ugot.src.power_client import power_pb2, power_pb2_grpc
        from ugot.src.model_client import model_pb2, model_pb2_grpc

        self.channel = grpc.insecure_channel(
            f"{self.ip}:50051", options=[("grpc.enable_retries", 0)]
        )
        device = device_pb2_grpc.DeviceServiceGrpcStub(self.channel)
        power = power_pb2_grpc.PowerServiceGrpcStub(self.channel)
        model = checked(device.getDeviceModel(device_pb2.DeviceModelRequest(), timeout=4))
        if model.name != MODEL:
            raise RuntimeError(f"Expected the balancing car, received {model.name!r}.")
        battery = checked(power.getPowerValue(power_pb2.PowerRequest(), timeout=4))
        if not battery.HasField("data") or battery.data.scale <= 0:
            raise RuntimeError("Battery level unavailable. Check the robot.")
        if battery.data.power_plug or battery.data.status not in (0, 3):
            raise RuntimeError("Check the battery and disconnect the charging cable.")
        print(f"Model: {model.name}, battery: {battery.data.scale}%")
        self.messages = model_pb2
        self.motion = model_pb2_grpc.ModelServiceGrpcStub(self.channel)

    def wait(self, seconds, reason):
        print(f"{reason}: {seconds:g} s")
        if self.ip is not None:
            time.sleep(seconds)

    def balance(self, start):
        # Equivalent to balance_start_balancing() or balance_stop_balancing().
        # Both requests preserve balance. Do not release the wheel motors.
        print("Start balancing" if start else "Stop motion and keep balancing")
        if start:
            self.started = True  # Also try to stop if the start reply is lost.
        if self.ip is not None:
            request = self.messages.BalanceKeepBalancingRequest(
                type=MODEL, params={"start": start, "keep_balance": True}
            )
            checked(self.motion.balanceKeepBalancing(request, timeout=3))

    @staticmethod
    def timed_call(method, request, duration):
        # Some firmware replies before the motion finishes. Count elapsed time
        # only once. This is a timing estimate, not a position measurement.
        start = time.monotonic()
        checked(method(request, timeout=duration + 4))
        remaining = duration - (time.monotonic() - start)
        if remaining > 0:
            time.sleep(remaining)

    def forward(self, speed, seconds):
        print(f"Forward: {speed} cm/s for {seconds} s")
        if self.ip is not None:
            # Same fields as balance_move_speed_times(0, speed, seconds, 0).
            request = self.messages.ModelControlRequest(
                type=MODEL, params={"direction": 0, "linear_speed": speed, "time": seconds}
            )
            self.timed_call(self.motion.modelCommonControl, request, seconds)

    def turn(self, degrees, speed):
        direction = "left" if degrees > 0 else "right"
        print(f"Turn {direction}: {abs(degrees)} deg at {speed} deg/s")
        if self.ip is not None:
            # The speed carries the sign. The target angle is always positive.
            request = self.messages.ModelControlRequest(
                type=MODEL, params={"rotate_speed": speed if degrees > 0 else -speed,
                                    "target_angle": abs(degrees)}
            )
            # Leave a short settling margin between successive turns.
            self.timed_call(self.motion.modelCommonControl, request, abs(degrees) / speed + 0.5)

    def preset(self, name, seconds):
        print(f"Onboard action: {name} ({seconds:g} s)")
        if self.ip is not None:
            # Use only an ID and duration confirmed for this car by the lab.
            request = self.messages.PerformActionRequest(type=MODEL, params={"actionId": name})
            self.timed_call(self.motion.performAction, request, seconds)


def run(car, dance_id=None, dance_seconds=None):
    """On an error, skip all remaining moves and attempt to stop before closing."""
    result = 0
    try:
        car.connect()
        sequence(car, dance_id, dance_seconds)
    except KeyboardInterrupt:
        print("Interrupted by operator.", file=sys.stderr)
        result = 130
    except Exception as error:
        print(f"Sequence aborted: {error}", file=sys.stderr)
        result = 1
    finally:
        try:
            if car.started:
                car.balance(False)
        except (Exception, KeyboardInterrupt) as error:
            print(f"Stop unconfirmed. Use the local stop immediately! {error}", file=sys.stderr)
            result = 1
        finally:
            if car.channel is not None:
                car.channel.close()
                print("Connection closed.")
    return result


def main():
    parser = argparse.ArgumentParser(description="Preview the sequence or run an approved lab test.")
    parser.add_argument("--ip", type=IPv4Address, help="IPv4 address of your UGOT")
    parser.add_argument("--execute", action="store_true", help="Move the robot after instructor approval")
    parser.add_argument("--dance-id", help="Exact onboard dance ID verified for your car")
    parser.add_argument("--dance-seconds", type=float, help="Duration of that onboard dance")
    args = parser.parse_args()
    if args.execute != (args.ip is not None):
        parser.error("Use --execute and --ip together for hardware, or omit both to preview.")
    if args.dance_id is not None or args.dance_seconds is not None:
        duration = args.dance_seconds
        if not (args.dance_id or "").strip() or duration is None or not math.isfinite(duration) or duration <= 0:
            parser.error("Supply both a verified --dance-id and a positive --dance-seconds.")
    return run(Car(args.ip), args.dance_id, args.dance_seconds)


if __name__ == "__main__":
    sys.exit(main())
