"""Loopback byte-range playback of verified folder sources without RAM copies."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import re,secrets,threading,time


class MediaStream:
    def __init__(self):
        self.files={};self.lock=threading.Lock();owner=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def handle(self):
                # Seeking or navigating away can close a browser range request.
                try:super().handle()
                except ConnectionError:pass
            def do_HEAD(self):self.serve(False)
            def do_GET(self):self.serve(True)
            def serve(self,body):
                token=self.path.removeprefix('/media/').removesuffix('.mp4')
                with owner.lock:record=owner.files.get(token)
                if not record or time.time()-record['created']>43200:self.send_error(404);return
                path=record['path']
                try:stat=path.stat()
                except OSError:self.send_error(404);return
                if (stat.st_size,stat.st_mtime_ns)!=record['stamp']:self.send_error(409);return
                size=stat.st_size;start,end=0,size-1;partial=False
                value=self.headers.get('Range')
                if value:
                    match=re.fullmatch(r'bytes=(\d*)-(\d*)',value)
                    if not match or not any(match.groups()):self.send_error(416);return
                    first,last=match.groups()
                    if first:start=int(first);end=min(size-1,int(last)) if last else size-1
                    else:start=max(0,size-int(last))
                    if start>=size or end<start or (not first and int(last)==0):self.send_error(416);return
                    partial=True
                self.send_response(206 if partial else 200)
                self.send_header('Content-Type','video/mp4');self.send_header('Accept-Ranges','bytes')
                self.send_header('Content-Length',str(end-start+1));self.send_header('Cache-Control','no-store')
                self.send_header('Referrer-Policy','no-referrer')
                if partial:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
                self.end_headers()
                if body:
                    try:
                        with path.open('rb') as source:
                            source.seek(start);remaining=end-start+1
                            while remaining:
                                chunk=source.read(min(1024*1024,remaining))
                                if not chunk:break
                                self.wfile.write(chunk);remaining-=len(chunk)
                    except ConnectionError:pass
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler);self.server.daemon_threads=True
        threading.Thread(target=self.server.serve_forever,daemon=True,name='cuerove-media').start()

    def register(self,path):
        path=Path(path).resolve();stat=path.stat();stamp=(stat.st_size,stat.st_mtime_ns)
        with self.lock:
            for token,record in self.files.items():
                if record['path']==path and record['stamp']==stamp and time.time()-record['created']<43200:return f'http://127.0.0.1:{self.server.server_port}/media/{token}.mp4'
            if len(self.files)>=256:self.files.pop(next(iter(self.files)))
            token=secrets.token_urlsafe(32);self.files[token]=dict(path=path,stamp=stamp,created=time.time())
        return f'http://127.0.0.1:{self.server.server_port}/media/{token}.mp4'

    def close(self):self.server.shutdown();self.server.server_close()
