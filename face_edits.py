"""Persistent, reversible user face-group corrections; never change embeddings."""
from pathlib import Path
import hashlib,sqlite3
from contextlib import closing


def member_id(member):return hashlib.sha256(f"{member['source_id']}:{member['number']}:{member['start']:.6f}".encode()).hexdigest()


class FaceEdits:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute('CREATE TABLE IF NOT EXISTS memberships(member TEXT PRIMARY KEY,group_id TEXT)')
            db.execute('CREATE TABLE IF NOT EXISTS labels(group_id TEXT PRIMARY KEY,label TEXT)')
    def assign(self,members,group_id,label=None):
        if not members:raise ValueError('Select at least one appearance.')
        if not isinstance(group_id,str) or not group_id or len(group_id)>128:raise ValueError('Invalid face group.')
        with closing(sqlite3.connect(self.path)) as db,db:
            db.executemany('INSERT OR REPLACE INTO memberships VALUES(?,?)',[(member_id(m),group_id) for m in members])
            if label is not None:db.execute('INSERT OR REPLACE INTO labels VALUES(?,?)',(group_id,str(label).strip()[:80]))
    def reset(self,members):
        with closing(sqlite3.connect(self.path)) as db,db:db.executemany('DELETE FROM memberships WHERE member=?',[(member_id(m),) for m in members])
    def apply(self,groups):
        with closing(sqlite3.connect(self.path)) as db,db:overrides=dict(db.execute('SELECT * FROM memberships'));labels=dict(db.execute('SELECT * FROM labels'))
        out={}
        for group in groups:
            default='auto-'+hashlib.sha256('|'.join(sorted(member_id(m) for m in group['members'])).encode()).hexdigest()
            for member in group['members']:
                identity=overrides.get(member_id(member),default)
                out.setdefault(identity,dict(id=identity,label=labels.get(identity,''),members=[]))['members'].append(member)
        result=list(out.values())
        for group in result:group['source_count']=len({m['source_id'] for m in group['members']})
        return sorted(result,key=lambda g:(-len(g['members']),g['id']))
