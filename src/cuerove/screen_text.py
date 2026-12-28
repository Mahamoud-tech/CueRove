"""Timestamped literal screen-text search with an optional isolated OCR runtime."""
from pathlib import Path
import json,subprocess,threading
from media_source import source_file
from library import Hit

ROOT=Path(__file__).parent
_lock=threading.RLock()


def read_index(root,identity):
    path=Path(root)/(identity+'-ocr1.json')
    try:
        value=json.loads(path.read_text())
        return value if value.get('source_id')==identity and value.get('version')==2 and isinstance(value.get('rows'),list) else None
    except (OSError,ValueError):return None


def prepare(raw,suffix,identity,duration,root):
    choices=ROOT/'first-run.json'
    if choices.exists() and 'ocr' not in json.loads(choices.read_text())['features']:raise RuntimeError('Open CueRove setup and select Screen text to enable this feature.')
    cached=read_index(root,identity)
    if cached:return cached
    if not 0<duration<=600:raise ValueError('Screen text currently supports recordings up to ten minutes.')
    python=ROOT/'.ocr-venv/Scripts/python.exe'
    if not python.exists():raise RuntimeError('Screen-text search is optional. Open CueRove setup and select Screen text.')
    root=Path(root);root.mkdir(parents=True,exist_ok=True);path=root/(identity+'-ocr1.json')
    with _lock,source_file(raw,suffix) as source:
        result=subprocess.run([str(python),str(ROOT/'ocr_worker.py'),str(source),identity,str(duration),str(path)],capture_output=True,text=True,timeout=3600,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if result.returncode:raise RuntimeError('Screen-text preparation failed. Check setup or try a shorter standard MP4. '+result.stderr[-300:])
    return read_index(root,identity)


def search(entries,records,query):
    import re,unicodedata
    def tokens(value):return re.findall(r'[^\W_]+',unicodedata.normalize('NFKC',value).casefold())
    quoted=re.search(r'["\“]([^"\”]+)["\”]',query)
    literal=quoted.group(1) if quoted else re.sub(r'^.*?\b(?:says|reads|reading|labelled|labeled|plate(?: number)?)\s+', '',query,flags=re.I)
    words=tokens(literal)
    def matches(text):
        found=tokens(text)
        if all(word in found for word in words):return True
        # Plate formatting often inserts spaces or dashes; never fuzzy-correct characters.
        compact=''.join(words)
        return any(c.isdigit() for c in compact) and compact==''.join(found)
    if not words:raise ValueError('Enter text to find on screen.')
    hits=[]
    for entry in entries:
        for row in records.get(entry.source_id,{}).get('rows',[]):
            if matches(row['text']):
                hit=Hit(entry.source_id,entry.name,query,row['text'],'screen_text',row['score'],row['start'],row['end'])
                if hits and hits[-1].source_id==hit.source_id and hits[-1].description==hit.description and hit.start<=hits[-1].end+.01:
                    from dataclasses import replace
                    hits[-1]=replace(hits[-1],end=hit.end)
                else:hits.append(hit)
    return sorted(hits,key=lambda h:(-h.score,h.source_name,h.start))[:30]
