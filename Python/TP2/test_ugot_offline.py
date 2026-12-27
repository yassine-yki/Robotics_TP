"""Local UGOT gRPC integration tests. No physical devices or remote addresses."""
import io, time, sys, grpc
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch
from ugot.src.device_client import device_pb2 as d,device_pb2_grpc as ds
from ugot.src.model_client import model_pb2 as m,model_pb2_grpc as ms
from ugot.src.power_client import power_pb2 as p,power_pb2_grpc as ps
import tp2_ugot as u
class Device(ds.DeviceServiceGrpcServicer):
    def getDeviceModel(self,req,ctx):
        return d.DeviceModelResponse(name='dog' if case=='wrong' else 'balance')
class Power(ps.PowerServiceGrpcServicer):
    def getPowerValue(self,req,ctx):
        return p.PowerValueResponse(data=p.PowerValueInfo(
            power_plug=case=='cable',scale=7 if case=='low' else 70,
            status=1 if case=='low' else 0))
class Model(ms.ModelServiceGrpcServicer):
    def modelCommonControl(self,req,ctx):
        assert req.type=='balance'
        v=req.params
        actions.append(('drive',v.direction,v.linear_speed,v.time) if v.time else ('turn',v.rotate_speed,v.target_angle))
        if case=='reject' and not v.time:
            return m.ModelCommonResponse(code=42,msg="turn rejected")
        if case=='wifi' and not v.time:
            ctx.abort(grpc.StatusCode.UNAVAILABLE, 'Link lost')
        return m.ModelCommonResponse()
    def balanceKeepBalancing(self,req,ctx):
        assert req.type=='balance' and req.params.keep_balance
        actions.append('start' if req.params.start else 'stop')
        if case=='failstop' and not req.params.start: ctx.abort(grpc.StatusCode.DEADLINE_EXCEEDED, 'no reply')
        return m.ModelCommonResponse()
    def performAction(self,req,ctx):
        assert req.type=='balance'
        actions.append(('preset',req.params.actionId))
        return m.ModelCommonResponse()

server=grpc.server(ThreadPoolExecutor(max_workers=3))
ds.add_DeviceServiceGrpcServicer_to_server(Device(),server)
ps.add_PowerServiceGrpcServicer_to_server(Power(),server)
ms.add_ModelServiceGrpcServicer_to_server(Model(),server)
server.add_insecure_port("127.0.0.1:50051")
server.start()
expected=['start',('drive',0,15,2),'stop','start',('turn',-45,90),('turn',30,15),('turn',-30,30),('turn',30,15),'stop']
class TestClock:
    def monotonic(self):return time.monotonic()
    def sleep(self,secs):
        waits.append(secs)
        if case=='cancel' and len(waits)==2: raise KeyboardInterrupt()
try:
    for case in ['normal','preset','reject','cancel','wrong','low','cable','wifi','failstop']:
        actions=[];waits=[];robot=u.Car('127.0.0.1')
        out=io.StringIO()
        with redirect_stdout(out), redirect_stderr(out), patch.object(u,'time',TestClock()):
            rc=u.run(robot,'LAB_EXAMPLE',2) if case=='preset' else u.run(robot)
        log=out.getvalue()
        assert 'Connection closed.' in log
        assert rc==(0 if case in ('normal','preset') else 130 if case=='cancel' else 1),(log,rc)
        if case=='normal':
            assert actions==expected,actions
            assert len(waits)==7 and waits[2]==1 and 1.5<waits[1]<=2 and 2.0<waits[3]<=2.5,waits
        if case=='preset':assert actions==expected[:5]+[('preset','LAB_EXAMPLE'),'stop']
        if case=='cancel':assert actions==expected[:3]
        if case in ('reject','wifi'):assert actions==expected[:5]+['stop']
        if case in ('wrong','low','cable'):assert actions==[]
        if case=='failstop':assert 'unconfirmed' in log and actions==expected[:3]+['stop']
        print('PASS',case,actions)
finally:server.stop(0).wait()
for args in [['--execute'],['--ip','127.0.0.1'],['--dance-id','Example'],['--dance-id','Test','--dance-seconds','nan']]:
    with redirect_stderr(io.StringIO()),patch.object(sys,'argv',['tp2_ugot.py',*args]):
        try: u.main();raise AssertionError(args)
        except SystemExit as error:assert error.code==2
print("PASS 4 invalid input checks")
