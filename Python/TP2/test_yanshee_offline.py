"""YanAPI simulator for local verification. Only the API contract is simulated."""
import io, contextlib, sys
from unittest.mock import patch
from pathlib import Path
import tp2_yanshee as y
def ok(data=None): return {"code":0,"data":data or {}}
class Robot:
    def __init__(self,case):
        self.case=case
        self.steps=0
        self.turns=0
        self.reads=0
        self.starting={"RightElbowFlex":90,"LeftElbowFlex":90}
        self.servos=dict(self.starting)
        self.writes=[]
        self.moves=[]
        self.exits=self.stops=0
    def get_robot_battery_info(self):
        return ok({"charging": int(self.case=="plugged"),"percent": 10 if self.case=="low" else 65})
    def get_current_motion_play_state(self):
        return ok({"status":"run" if self.case=="busy" else "idle"})
    def get_motion_gait_state(self):
        return ok({"status":2 if self.case=="walking" else 8})
    def sync_play_motion(self,name,direction="",speed="normal",repeat=1):
        assert speed=="slow" and repeat==1
        self.moves.append((name,direction))
        if name=='raise' and self.case=='denied':return False
        if name=='turn around':
            assert direction=="right"
            self.turns+=1
        return True
    def sync_do_motion_gait(self,speed_v,speed_h,steps,period,wave):
        assert speed_v==1 and speed_h==0 and steps==3 and period==1 and not wave
        if self.case=='interrupt':raise KeyboardInterrupt()
        if self.case=='loss':raise TimeoutError("No reply")
        self.steps=steps
        return self.case!='gaitfail'
    def exit_motion_gait(self):
        self.exits+=1
        return ok()
    def get_sensors_gyro(self):
        self.reads+=1
        increment={'stall':0,'overshoot':50,'small':8,'wrap':-30,'near':44,'opposite':180}.get(self.case,30)
        yaw=((-165+self.turns*increment+180)%360)-180
        if self.case=='missing':return ok({})
        if self.case=='invalid':yaw=float('nan')
        if self.case=='unstable':yaw+=8*(self.reads%2)
        return ok({"gyro":[{"euler-z":yaw}]})
    def get_servos_angles(self,names):
        return ok({n:self.servos[n] for n in names})
    def set_servos_angles(self,angles,runtime):
        assert runtime==1000 and len(angles)==1
        self.writes.append(angles)
        if self.case=="noresponse":raise TimeoutError()
        if self.case=="stuck":self.servos.update({k:110 for k in angles})
        else:self.servos.update(angles)
        return ok({n:self.case!='rejected' for n in angles})
    def stop_play_motion(self):
        self.stops+=1
        return ok()
def run(r,task):
    with contextlib.redirect_stdout(io.StringIO()) as log, contextlib.redirect_stderr(log),patch.object(y.time,'sleep'):
        code=y.run(r,task)
    return code,log.getvalue()
for case in ['ok','wrap','near','opposite','denied','gaitfail','interrupt','loss','stall','small','overshoot','missing','unstable','invalid','low','plugged','busy','walking']:
    r=Robot(case)
    code,log=run(r,"routine")
    if case in ('ok','wrap','near','opposite'):
        assert code==0 and r.steps==3 and r.exits==1 and r.stops==0 and r.moves[:2]==[('raise','both'),('reset','')] and r.moves[-1]==('reset',''),log
        assert r.turns=={'ok':6,'wrap':6,'near':4,'opposite':1}[case]
    elif case in ('low','plugged','busy','walking'):
        assert not r.moves and r.stops==0 and code==1
    else:
        assert code==1 and r.stops==1,log
        if case in ('interrupt','loss','gaitfail'):assert r.exits==1 and not r.turns
        if case in ('missing','unstable','invalid'):assert r.turns==0
        if case=='stall':assert r.turns==1
        if case=='overshoot':assert r.turns==3
        if case=='small':assert r.turns==12
    print('PASS',case)
for case in ('normal','start','rejected','stuck','noresponse'):
    r=Robot(case)
    if case=='start':r.servos['RightElbowFlex']=115
    code,log=run(r,"elbows")
    assert not r.moves and not r.steps
    if case=='normal':
        assert code==0 and r.servos==r.starting and r.writes==[{'RightElbowFlex':85},{'RightElbowFlex':90},{'LeftElbowFlex':95},{'LeftElbowFlex':90}],log
    else:
        assert code==1 and len(r.writes)==(0 if case=='start' else 1),log
    print('PASS elbow',case)
for args in [['--execute'],['--ip','127.0.0.1'],['--execute','--ip','127.0.0.1']]:
    with contextlib.redirect_stderr(io.StringIO()),patch.object(sys,'argv',['tp2_yanshee.py',*args]):
        try:y.main();raise AssertionError(args)
        except SystemExit as e: assert e.code==2
print('PASS 3 incomplete hardware invocation checks')
expected=[('raise','both'),('reset',''),('raise','right'),('reset',''),('raise','left'),('reset',''),('raise','both'),('reset','')]
r=Robot('ok')
with patch.object(y.time,'sleep') as delay,contextlib.redirect_stdout(io.StringIO()):
    code=y.run(r,'dance')
assert code==0 and r.moves==expected and r.steps==0 and r.turns==0 and r.exits==0 and not r.writes
assert [call.args[0] for call in delay.call_args_list]==[0.5]*7
print('PASS dance on its own, pose order and seven half-second pauses')
r=Robot('ok')
code,log=run(r,"routine")
assert code==0 and r.moves[:8]==expected and r.steps==3 and r.turns and r.moves[-1]==('reset','')
print('PASS dance in the full sequence')
for task in ('dance','routine'):
    r=Robot('ok')
    original=r.sync_play_motion
    def fail_left(**k):
        original(**k)
        return k["direction"]!="left"
    r.sync_play_motion=fail_left
    code,log=run(r,task)
    assert code==1 and r.moves==expected[:5] and r.stops==1 and r.steps==0 and r.turns==0
    print('PASS left arm rejected in',task)
