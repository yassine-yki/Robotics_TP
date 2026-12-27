from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from io import StringIO
import grpc
import tp2_ugot_check as tp
from tp2_ugot_check import device_pb2 as d,device_pb2_grpc as ds,power_pb2 as p,power_pb2_grpc as ps
class Device(ds.DeviceServiceGrpcServicer):
    def getDeviceSoftwareVersion(self,req,ctx):
        if partial: ctx.abort(grpc.StatusCode.UNIMPLEMENTED, 'not implemented')
        return d.DeviceVersionResponse(software_version="example-1.2")
    def getDeviceList(self,req,ctx):
        out=d.DeviceListResponse()
        if not partial: out.data["motor"].device_list.add(type="motor",deviceId="2",firmware="example-3.4")
        return out
class Power(ps.PowerServiceGrpcServicer):
    def getPowerValue(self,req,ctx):
        return p.PowerValueResponse(data=p.PowerValueInfo(scale=65,status=0,power_plug=False))
server=grpc.server(ThreadPoolExecutor(max_workers=2))
ds.add_DeviceServiceGrpcServicer_to_server(Device(),server)
ps.add_PowerServiceGrpcServicer_to_server(Power(),server)
server.add_insecure_port("127.0.0.1:50051")
server.start()
try:
 for partial in [False, True]:
    with redirect_stdout(StringIO()) as buf:tp.check("127.0.0.1")
    s=buf.getvalue()
    print(s)
    assert "65% (normal)" in s and 'Channel closed.' in s
    if partial:assert 'UNIMPLEMENTED' in s and "No peripherals reported" in s
    else:assert 'example-1.2' in s and 'example-3.4' in s
finally:
 server.stop(0).wait()
tp.TIMEOUT=.5
with redirect_stdout(StringIO()) as buf: tp.check("127.0.0.1")
s=buf.getvalue()
assert 'timed out' in s and 'Channel closed.' in s
print(s)
