"""Local read-only server. OBS only reads a single fixed URL and its JSON state."""
import json,socket,sys,threading,time
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from obs_model import EMPTY
from obs_settings import sanitize,display_parts
HOST='127.0.0.1'
PORT=8766
ROOT=Path(__file__).resolve().parent
RESOURCES={'/obs':('obs.html','text/html; charset=utf-8'),
           '/obs.css':('obs.css','text/css; charset=utf-8'),
           '/obs.js':('obs.js','application/javascript; charset=utf-8')}
class Store:
    def __init__(self,settings):
        self.lock=threading.Lock();self.settings=sanitize(settings);self.values=dict(EMPTY);self.updated=time.monotonic()
    def configure(self,settings):
        with self.lock:self.settings=sanitize(settings)
    def publish(self,values):
        with self.lock:self.values=dict(values);self.updated=time.monotonic()
    def snapshot(self):
        with self.lock:
            values=self.values if time.monotonic()-self.updated<5 else EMPTY
            s=self.settings
            return {'parts':display_parts(s,values),'connected':values['connected'],
                    'style':{k:s[k] for k in ('color','size','font','bold','outline','outline_color','outline_width','shadow','align','gap')}}
class Server(ThreadingHTTPServer):
    daemon_threads=True
    allow_reuse_address=False
    def __init__(self,store,port=PORT):
        self.store=store
        self.resources={path:((ROOT/name).read_bytes(),mime) for path,(name,mime) in RESOURCES.items()}
        super().__init__((HOST,port),Handler)
    def server_bind(self):
        if sys.platform=='win32':self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        super().server_bind()
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def setup(self):super().setup();self.connection.settimeout(3)
    def respond(self,code,body,mime='text/plain; charset=utf-8'):
        self.send_response(code)
        for k,v in [('Content-Type',mime),('Content-Length',str(len(body))),('Cache-Control','no-store'),
                    ('X-Content-Type-Options','nosniff'),('X-Frame-Options','DENY'),('Referrer-Policy','no-referrer'),
                    ('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")]:
            self.send_header(k,v)
        self.end_headers()
        try:self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError):pass
    def do_GET(self):
        if self.headers.get('Host','').lower() not in {f'{HOST}:{self.server.server_port}',f'localhost:{self.server.server_port}'}:
            return self.respond(403,b'Forbidden')
        if self.path=='/state':
            return self.respond(200,json.dumps(self.server.store.snapshot(),ensure_ascii=False).encode(),'application/json; charset=utf-8')
        if self.path=='/':resource=self.server.resources['/obs']
        else:resource=self.server.resources.get(self.path)
        if resource:return self.respond(200,*resource)
        if self.path=='/favicon.ico':return self.respond(204,b'')
        self.respond(404,b'Not found')
    def do_POST(self):self.respond(405,b'Method not allowed')
    def do_PUT(self):self.respond(405,b'Method not allowed')
