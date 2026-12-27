"""Opt-in loopback automation API; not a public hosting server."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import hmac,json,re,secrets,shutil,threading

_instances={}


class LocalAPI:
    def __init__(self,data,store,queue,search,port=8510):
        self.data=Path(data);self.store=store;self.queue=queue;self.search=search
        token_path=self.data/'api-token.txt'
        if token_path.exists():self.token=token_path.read_text().strip()
        else:self.token=secrets.token_urlsafe(32);token_path.write_text(self.token)
        owner=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def reply(self,status,value):
                data=json.dumps(value,ensure_ascii=False).encode();self.send_response(status)
                self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)))
                self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
            def allowed(self):
                origin=self.headers.get('Origin')
                if origin and origin not in {'http://127.0.0.1:8501','http://localhost:8501'}:
                    self.reply(403,{'error':'Origin not allowed'});return False
                supplied=self.headers.get('Authorization','')
                if not hmac.compare_digest(supplied,'Bearer '+owner.token):
                    self.reply(401,{'error':'Bearer token required'});return False
                return True
            def do_GET(self):
                if self.path=='/health':self.reply(200,{'app':'CueRove','status':'ok','local_only':True});return
                if not self.allowed():return
                if self.path=='/library':self.reply(200,{'sources':owner.store.sources()})
                elif self.path=='/jobs':self.reply(200,{'jobs':owner.queue.jobs()})
                elif self.path=='/bookmarks':self.reply(200,{'bookmarks':owner.store.bookmarks()})
                elif self.path.startswith('/clips/'):
                    name=self.path.removeprefix('/clips/')
                    if not re.fullmatch(r'[a-f0-9]{64}\.mp4',name):self.reply(400,{'error':'Invalid clip'});return
                    path=owner.data/'exports'/name
                    if not path.is_file():self.reply(404,{'error':'Clip not found'});return
                    self.send_response(200);self.send_header('Content-Type','video/mp4');self.send_header('Content-Length',str(path.stat().st_size));self.end_headers()
                    with path.open('rb') as source:shutil.copyfileobj(source,self.wfile)
                else:self.reply(404,{'error':'Unknown endpoint'})
            def do_POST(self):
                if not self.allowed():return
                try:
                    length=int(self.headers.get('Content-Length','0'))
                    if not 0<length<=65536:raise ValueError('Request body must be under 64 KB')
                    body=json.loads(self.rfile.read(length))
                    if not isinstance(body,dict):raise ValueError('Expected a JSON object')
                    if self.path=='/search':
                        query=body.get('query','')
                        if not isinstance(query,str) or not query.strip() or len(query)>500:raise ValueError('Enter a query up to 500 characters')
                        self.reply(200,owner.search(body))
                    elif self.path=='/prepare':
                        ids=body.get('source_ids',[])
                        if not isinstance(ids,list) or not 1<=len(ids)<=200 or any(not isinstance(i,str) for i in ids):raise ValueError('Choose one to 200 saved source IDs')
                        known={r['id'] for r in owner.store.sources()}
                        if not set(ids)<=known:raise ValueError('Unknown source ID')
                        self.reply(202,{'job_id':owner.queue.start(ids)})
                    elif self.path=='/clip':
                        from media_tools import export_clip
                        identity=body.get('source_id');row=next((r for r in owner.store.sources() if r['id']==identity),None)
                        if not row:raise ValueError('Unknown saved source')
                        path=export_clip(owner.store.source_path(identity),Path(row['name']).suffix,identity,float(body['start']),float(body['end']),owner.data/'exports')
                        self.reply(200,{'clip_url':'/clips/'+path.name,'human_verified':False})
                    else:self.reply(404,{'error':'Unknown endpoint'})
                except (ValueError,TypeError,KeyError,OSError) as exc:self.reply(400,{'error':str(exc)[:400]})
                except Exception:self.reply(500,{'error':'Request failed. Check the local app and prepared sources.'})
        self.server=ThreadingHTTPServer(('127.0.0.1',port),Handler);self.server.daemon_threads=True
        self.port=self.server.server_address[1]
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True,name='cuerove-local-api');self.thread.start()

    def stop(self):self.server.shutdown();self.server.server_close()


def start_api(data,store,queue,search,port=8510):
    key=str(Path(data).resolve())
    if key not in _instances:_instances[key]=LocalAPI(data,store,queue,search,port)
    return _instances[key]


def stop_api(data):
    instance=_instances.pop(str(Path(data).resolve()),None)
    if instance:instance.stop()


def get_api(data):return _instances.get(str(Path(data).resolve()))
