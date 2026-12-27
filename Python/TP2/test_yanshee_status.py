from http.server import HTTPServer, BaseHTTPRequestHandler
import json,subprocess,threading,sys
import tp2_yanshee_check as test
from contextlib import redirect_stdout,redirect_stderr
import io
from unittest.mock import patch,MagicMock
class Stub(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        calls.append(self.path)
        version=self.path==test.VERSION
        self.send_response(503 if version and case=='http' else 200)
        self.send_header('Content-type','application/json')
        self.end_headers()
        data={"core":"sample-firmware"} if version else {"percent":0 if case=="empty" else 68,"voltage":4500,"charging":1}
        if not version and case=='range':data["percent"]=150
        payload={"code":1 if case=='err' and version else 0,"msg":"rejected","data":data}
        self.wfile.write(b'bad' if case=="json" and version else json.dumps(payload).encode())
server=HTTPServer(('127.0.0.1',9090),Stub)
thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
try:
 for case in ['good','http','err','json','range','empty']:
    calls=[]
    with redirect_stdout(io.StringIO()) as out,redirect_stderr(io.StringIO()) as err:
        r=test.check("127.0.0.1")
    assert calls==['/v1/devices/versions?type=core','/v1/devices/battery']
    assert bool(r)==(case not in ('good','empty'))
    if case!='range':assert ('Battery: 0%' if case=='empty'else 'Battery: 68%') in out.getvalue()
    if case=='good':assert 'sample-firmware' in out.getvalue() and '4500 mV' in out.getvalue()
    print("PASS",case)
finally:server.shutdown();server.server_close()
con=MagicMock();con.request.side_effect=TimeoutError('timeout')
with patch('tp2_yanshee_check.http.client.HTTPConnection',return_value=con):
    with redirect_stderr(io.StringIO()):
        assert test.check('127.0.0.1')==1
    assert con.close.call_count==2
print('PASS timeout and connection cleanup')
