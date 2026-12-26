import json,threading
from http.server import BaseHTTPRequestHandler,HTTPServer
import box_adapter
seen={}
class H(BaseHTTPRequestHandler):
 def do_POST(self):
  seen['auth']=self.headers.get('Authorization'); seen['body']=self.rfile.read(int(self.headers['Content-Length']))
  self.send_response(201);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(b'{"entries":[{"id":"123","name":"brief.md"}]}')
 def log_message(self,*a): pass
s=HTTPServer(('127.0.0.1',0),H);threading.Thread(target=s.serve_forever,daemon=True).start()
r=box_adapter.upload(f'http://127.0.0.1:{s.server_port}','brief.md',b'# brief')
assert r['entries'][0]['id']=='123' and seen['auth'] is None and b'# brief' in seen['body']
print('PASS box mock upload, no Authorization header')
