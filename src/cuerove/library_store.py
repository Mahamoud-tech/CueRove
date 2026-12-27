"""Disk-backed folder references, saved searches, bookmarks and one-worker preparation."""
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
import concurrent.futures,hashlib,json,sqlite3,threading,time,uuid
import cv2
from library import VideoEntry
from search_engine import VideoCache
from presentation import prepare_thumbnails
from media_source import source_digest,MAX_REFERENCE_BYTES,MAX_REFERENCE_SECONDS

LIBRARY_STORE_VERSION=4


class LibraryStore:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        self._verified_paths={};self._verify_lock=threading.RLock()
        with self.connect() as db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS sources(id TEXT PRIMARY KEY,name TEXT,path TEXT,size INTEGER,mtime INTEGER,collection TEXT,cache_key TEXT,duration REAL,status TEXT,error TEXT);
            CREATE TABLE IF NOT EXISTS queries(id INTEGER PRIMARY KEY,query TEXT,mode TEXT,created REAL,UNIQUE(query,mode));
            CREATE TABLE IF NOT EXISTS bookmarks(id TEXT PRIMARY KEY,hit TEXT,note TEXT,created REAL);
            CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,status TEXT,total INTEGER,done INTEGER,error TEXT,created REAL);
            CREATE TABLE IF NOT EXISTS folders(id TEXT PRIMARY KEY,path TEXT,collection TEXT,recursive INTEGER,refreshed REAL,summary TEXT);
            ''')
            columns={row[1] for row in db.execute('PRAGMA table_info(jobs)')}
            for name,definition in [('items',"TEXT NOT NULL DEFAULT '[]'"),('detail',"TEXT NOT NULL DEFAULT ''"),('progress','REAL NOT NULL DEFAULT 0')]:
                if name not in columns:db.execute(f'ALTER TABLE jobs ADD COLUMN {name} {definition}')

    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.path,timeout=20);db.row_factory=sqlite3.Row
        try:
            with db:yield db
        finally:db.close()

    def sources(self):
        with self.connect() as db:return [dict(r) for r in db.execute('SELECT * FROM sources ORDER BY collection,name')]

    def import_folder(self,folder,collection='',recursive=False):
        root=Path(folder).expanduser().resolve(strict=True)
        if not root.is_dir():raise ValueError('Choose a local video folder.')
        label=(collection.strip() or root.name)[:80]
        paths=root.rglob('*') if recursive else root.iterdir();added=0;skipped=0;unchanged=0;limited=False;seen=0
        previous={row['path']:row for row in self.sources()}
        for path in paths:
            seen+=1
            if seen>10000:limited=True;break
            if not path.is_file() or path.suffix.lower() not in {'.mp4','.mov','.avi','.mkv'}:continue
            resolved=path.resolve()
            if not resolved.is_relative_to(root):skipped+=1;continue
            stat=resolved.stat()
            old=previous.get(str(resolved))
            if old and old['size']==stat.st_size and old['mtime']==stat.st_mtime_ns and old['status']!='error':
                with self.connect() as db:db.execute('UPDATE sources SET collection=? WHERE id=?',(label,old['id']))
                unchanged+=1;continue
            if not 0<stat.st_size<=MAX_REFERENCE_BYTES:
                if old:self.mark(old['id'],None,'The source is empty or exceeds the video-size limit.')
                skipped+=1;continue
            if added>=200:limited=True;break
            capture=cv2.VideoCapture(str(resolved))
            try:
                fps=capture.get(cv2.CAP_PROP_FPS);count=capture.get(cv2.CAP_PROP_FRAME_COUNT)
                duration=count/fps if fps>0 else 0
            finally:capture.release()
            if not 0<duration<=MAX_REFERENCE_SECONDS:
                if old:self.mark(old['id'],None,'The source is unreadable or exceeds sixty minutes.')
                skipped+=1;continue
            with resolved.open('rb') as source:identity=hashlib.file_digest(source,'sha256').hexdigest()
            with self.connect() as db:
                db.execute("UPDATE sources SET status='error',cache_key=NULL,error='The original file changed. Prepare its new version.' WHERE path=? AND id<>?",(str(resolved),identity))
                db.execute('''INSERT INTO sources VALUES(?,?,?,?,?,?,NULL,?,'pending','')
                    ON CONFLICT(id) DO UPDATE SET name=excluded.name,path=excluded.path,size=excluded.size,mtime=excluded.mtime,collection=excluded.collection''',
                    (identity,resolved.name,str(resolved),stat.st_size,stat.st_mtime_ns,label,duration))
            added+=1
        for old in previous.values():
            original=Path(old['path'])
            belongs=original.is_relative_to(root) if recursive else original.parent==root
            if belongs and not original.is_file():self.mark(old['id'],None,'Original file is unavailable. Restore it or refresh its new folder.')
        summary=dict(added=added,skipped=skipped,unchanged=unchanged,limit=200,limit_reached=limited)
        identity=hashlib.sha256(json.dumps([str(root),label,bool(recursive)]).encode()).hexdigest()
        with self.connect() as db:db.execute('INSERT OR REPLACE INTO folders VALUES(?,?,?,?,?,?)',(identity,str(root),label,int(recursive),time.time(),json.dumps(summary)))
        return summary

    def folders(self):
        with self.connect() as db:return [dict(r) for r in db.execute('SELECT * FROM folders ORDER BY collection,path')]

    def refresh_folder(self,identity):
        row=next((row for row in self.folders() if row['id']==identity),None)
        if row is None:raise ValueError('This folder is no longer saved.')
        return self.import_folder(row['path'],row['collection'],bool(row['recursive']))

    def read_source(self,identity):
        return self.source_path(identity).read_bytes()

    def source_path(self,identity):
        with self.connect() as db:row=db.execute('SELECT * FROM sources WHERE id=?',(identity,)).fetchone()
        if row is None:raise ValueError('This source is no longer in the saved library.')
        path=Path(row['path']);stat=path.stat()
        if stat.st_size>MAX_REFERENCE_BYTES:raise ValueError('The source file now exceeds the video-size limit.')
        stamp=(str(path),stat.st_size,stat.st_mtime_ns)
        with self._verify_lock:
            if self._verified_paths.get(identity)!=stamp:
                if source_digest(path)!=identity:raise ValueError('The original file changed. Add the folder again before searching it.')
                after=path.stat()
                if (after.st_size,after.st_mtime_ns)!=(stat.st_size,stat.st_mtime_ns):raise ValueError('The recording changed while it was being checked. Try again.')
                self._verified_paths[identity]=stamp
        return path

    def mark(self,identity,key,error=''):
        with self.connect() as db:db.execute('UPDATE sources SET cache_key=?,status=?,error=? WHERE id=?',(key,'error' if error else 'ready',error[:500],identity))

    def save_query(self,query,mode):
        if not query.strip() or len(query)>500:raise ValueError('Enter a search before saving it.')
        with self.connect() as db:db.execute('INSERT OR REPLACE INTO queries(query,mode,created) VALUES(?,?,?)',(query.strip(),mode,time.time()))

    def queries(self):
        with self.connect() as db:return [dict(r) for r in db.execute('SELECT * FROM queries ORDER BY created DESC LIMIT 30')]

    def bookmark(self,hit,note=''):
        with self.connect() as db:db.execute('INSERT OR REPLACE INTO bookmarks VALUES(?,?,?,?)',(hit.identity,json.dumps(asdict(hit)),note[:2000],time.time()))

    def bookmarks(self):
        with self.connect() as db:return [dict(r) for r in db.execute('SELECT * FROM bookmarks ORDER BY created DESC LIMIT 100')]

    def remove_bookmark(self,identity):
        with self.connect() as db:db.execute('DELETE FROM bookmarks WHERE id=?',(identity,))

    def export_bookmarks(self):return json.dumps(self.bookmarks(),indent=2)


class PreparationQueue:
    def __init__(self,store,data):
        self.store=store;self.data=Path(data);self.executor=concurrent.futures.ThreadPoolExecutor(max_workers=1,thread_name_prefix='cuerove-prepare')
        self.lock=threading.Lock();self.futures={};self.cancelled=set()
        with self.store.connect() as db:db.execute("UPDATE jobs SET status='interrupted' WHERE status IN ('queued','running')")

    def start(self,identities):
        identities=list(dict.fromkeys(identities))
        if not identities:raise ValueError('Choose videos to prepare.')
        with self.lock:
            if any(not f.done() for f in self.futures.values()):raise ValueError('A preparation job is already running. Wait or cancel it first.')
            job=uuid.uuid4().hex
            with self.store.connect() as db:db.execute('INSERT INTO jobs(id,status,total,done,error,created,items) VALUES(?,?,?,?,?,?,?)',(job,'queued',len(identities),0,'',time.time(),json.dumps(identities)))
            self.futures[job]=self.executor.submit(self._run,job,identities)
        return job

    def cancel(self,job):
        with self.lock:self.cancelled.add(job)

    def resume(self,job):
        with self.store.connect() as db:row=db.execute('SELECT * FROM jobs WHERE id=?',(job,)).fetchone()
        if row is None or row['status'] not in {'interrupted','cancelled','completed_with_errors'}:raise ValueError('Choose an interrupted or stopped preparation job.')
        identities=json.loads(row['items']);ready={r['id'] for r in self.store.sources() if r['status']=='ready'}
        pending=[identity for identity in identities if identity not in ready]
        if not pending:raise ValueError('These videos are already prepared.')
        return self.start(pending)

    def _run(self,job,identities):
        errors=[]
        with self.store.connect() as db:db.execute("UPDATE jobs SET status='running' WHERE id=?",(job,))
        for index,identity in enumerate(identities):
            with self.lock:cancelled=job in self.cancelled
            if cancelled:
                with self.store.connect() as db:db.execute("UPDATE jobs SET status='cancelled' WHERE id=?",(job,))
                return
            try:
                row=next(row for row in self.store.sources() if row['id']==identity)
                path=self.store.source_path(identity)
                def progress(value):
                    with self.store.connect() as db:db.execute('UPDATE jobs SET progress=?,detail=? WHERE id=?',((index+value)/len(identities),f"Preparing {row['name']} · {round(value*100)}%",job))
                def cancelled():
                    with self.lock:return job in self.cancelled
                key,(frames,ranges)=VideoCache(self.data/'samples').prepare_path(path,identity,2,progress,cancelled)
                prepare_thumbnails(key,frames,ranges,self.data/'previews');self.store.mark(identity,key)
                del frames,ranges
            except Exception as exc:
                from large_video import PreparationCancelled
                if isinstance(exc,PreparationCancelled):
                    with self.store.connect() as db:
                        db.execute("UPDATE jobs SET status='cancelled',detail='Paused; completed blocks are kept' WHERE id=?",(job,))
                        db.execute("UPDATE sources SET status='pending',error='' WHERE id=?",(identity,))
                    return
                errors.append(str(exc));self.store.mark(identity,None,str(exc))
            with self.store.connect() as db:db.execute('UPDATE jobs SET done=?,error=? WHERE id=?',(index+1,'; '.join(errors)[-1000:],job))
        with self.store.connect() as db:db.execute('UPDATE jobs SET status=? WHERE id=?',('completed_with_errors' if errors else 'completed',job))

    def jobs(self):
        with self.store.connect() as db:return [dict(r) for r in db.execute('SELECT * FROM jobs ORDER BY created DESC LIMIT 5')]

    def entry(self,row):return VideoEntry(row['id'],row['name'],row['cache_key'],row['duration'])
