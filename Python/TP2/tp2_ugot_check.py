"""TP 2, Step 1. Read UGOT system information without issuing motion commands.

Use the lab Python environment with ugot 0.2.13. Review this script before use.
Connect the PC and UGOT to the same network, then run python tp2_ugot_check.py.
"""

from ipaddress import IPv4Address

import grpc
from ugot import ugot
from ugot.src.device_client import device_pb2, device_pb2_grpc
from ugot.src.power_client import power_pb2, power_pb2_grpc

# UGOT 0.2.13 uses TCP port 50051. Avoid waiting forever for a reply.
TIMEOUT = 5
STATES = {0: "normal", 1: "low", 2: "charging", 3: "full", 4: "abnormal"}


def read(label, method, request):
    """Handle each query separately. Older firmware may omit a service."""
    try:
        reply = method(request, timeout=TIMEOUT)
    except grpc.RpcError as error:
        print(f"{label} unavailable ({error.code().name})")
        return None
    if reply.code != 0:
        print(f"{label} unavailable (code {reply.code}, {reply.msg})")
        return None
    return reply


def check(ip):
    # Use the SDK's device and power services directly so we can set timeouts
    # and close one channel without starting any motion or camera services.
    channel = grpc.insecure_channel(f"{ip}:50051")
    try:
        grpc.channel_ready_future(channel).result(timeout=TIMEOUT)
        print(f"Connected to {ip} on port 50051")
        device = device_pb2_grpc.DeviceServiceGrpcStub(channel)
        power = power_pb2_grpc.PowerServiceGrpcStub(channel)

        # Controller software and peripheral firmware are separate readings.
        version = read("Controller software", device.getDeviceSoftwareVersion,
                       device_pb2.DeviceCommonRequest())
        if version is not None:
            print("Controller software:", version.software_version or "not reported")

        parts = read("Peripheral firmware", device.getDeviceList,
                     device_pb2.DeviceListRequest())
        if parts is not None:
            devices = [part for group in parts.data.values() for part in group.device_list]
            if not devices:
                print("No peripherals reported.")
            for part in devices:
                print(f"{part.type} {part.deviceId} firmware: {part.firmware or 'not reported'}")

        battery = read("Battery", power.getPowerValue, power_pb2.PowerRequest())
        if battery is not None and battery.HasField("data"):
            data = battery.data
            print(f"Battery: {data.scale}% ({STATES.get(data.status, 'unknown')})")
            print("Power cable connected:", "yes" if data.power_plug else "no")
        elif battery is not None:
            print("Battery data not reported.")
    except grpc.FutureTimeoutError:
        print("Connection timed out. Check the robot IP and the Wi-Fi network.")
    finally:
        # Release the connection even after a timeout or a keyboard interrupt.
        channel.close()
        print("Channel closed.")


if __name__ == "__main__":
    try:
        address = input("UGOT IPv4 address (press Enter to list nearby UGOTs): ").strip()
        if not address:
            # Select the correct robot by name when multiple groups share Wi-Fi.
            for name, ip in ugot.UGOT().scan_device().items():
                print(name, ip)
            address = input("Enter your robot's IPv4 address: ").strip()
        check(str(IPv4Address(address)))
    except ValueError:
        print("Invalid IPv4 address. Check the address shown on your UGOT.")
    except KeyboardInterrupt:
        print("Check cancelled.")
