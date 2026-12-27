"""Bounded multi-clip export, always cut from the matching original sources."""
from pathlib import Path
import io,json,math,re,zipfile
from media_tools import export_clip

MAX_MOMENTS=10
MAX_SECONDS=120
MAX_BUNDLE_BYTES=100_000_000


def validate_moments(moments):
    if not 1<=len(moments)<=MAX_MOMENTS:raise ValueError('Choose one to ten bookmarked moments.')
    total=0.
    for hit,note in moments:
        if not all(math.isfinite(t) for t in (hit.start,hit.end)) or not 0<=hit.start<hit.end:
            raise ValueError('A bookmark has an invalid time range.')
        if not re.fullmatch(r'[a-f0-9]{64}',hit.source_id):raise ValueError('A bookmark has an invalid source reference.')
        total+=hit.end-hit.start
    if total>MAX_SECONDS:raise ValueError('Choose at most two minutes of clips per download.')
    return total


def export_moment_bundle(moments,source_reader,output_dir):
    """Reader returns original bytes and suffix; no source paths enter the manifest."""
    validate_moments(moments)
    stream=io.BytesIO();manifest=[];total=0
    with zipfile.ZipFile(stream,'w',compression=zipfile.ZIP_STORED) as archive:
        for index,(hit,note) in enumerate(moments,1):
            raw,suffix=source_reader(hit.source_id)
            clip=export_clip(raw,suffix,hit.source_id,hit.start,hit.end,output_dir)
            total+=clip.stat().st_size
            if total>MAX_BUNDLE_BYTES:raise ValueError('These clips exceed the 100 MB download limit. Choose fewer or shorter moments.')
            base=re.sub(r'[^\w-]+','_',Path(hit.source_name).stem)[:60] or 'moment'
            filename=f'{index:02d}_{base}.mp4'
            archive.write(clip,filename)
            manifest.append(dict(file=filename,source_name=Path(hit.source_name.replace('\\','/')).name,start_seconds=hit.start,end_seconds=hit.end,
                                 note=str(note)[:2000],search=hit.query,match_type=hit.kind,human_verified=False))
        archive.writestr('moments.json',json.dumps({'app':'CueRove','clips':manifest,'note':'Bookmarks are user selections, not verified action labels.'},indent=2,ensure_ascii=False))
    return stream.getvalue()
