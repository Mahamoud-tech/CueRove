"""Optional real-speech regression; downloads a credited NASA radio clip."""
from pathlib import Path
import argparse
import hashlib
import json
import tempfile
import urllib.request

import cv2

from library import VideoEntry
from media_tools import export_clip
from speech import MODELS, search_transcripts, transcribe

FIXTURE_URL='https://science.nasa.gov/wp-content/uploads/2024/04/sounds-of-mars-one-small-step-earth.mp4'
FIXTURE_SHA256='e6f58570b9439167e6f4d9719289001e7931492e0c6cdcc2afbba885e106c269'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile',choices=['quality','fast'],default='quality')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        path=root/'nasa-radio.mp4'
        urllib.request.urlretrieve(FIXTURE_URL,path)
        raw=path.read_bytes()
        identity=hashlib.sha256(raw).hexdigest()
        if identity!=FIXTURE_SHA256:
            raise RuntimeError('The reference fixture changed; review the source before updating the test.')
        capture=cv2.VideoCapture(str(path))
        try:
            fps=capture.get(cv2.CAP_PROP_FPS)
            if fps<=0: raise RuntimeError('Cannot read the reference video duration.')
            duration=capture.get(cv2.CAP_PROP_FRAME_COUNT)/fps
        finally: capture.release()
        profile=list(MODELS)[0 if args.profile=='quality' else 1]
        transcript=transcribe(raw,'.mp4',identity,duration,root/'transcripts',profile,'en')
        entry=VideoEntry(identity,path.name,'',duration)
        records={identity:transcript}
        # Expected text belongs only to the test. It is never passed as a
        # recognition prompt, vocabulary hint or transcript correction.
        query='giant leap for mankind' if args.profile=='quality' else 'one small step'
        hits=search_transcripts([entry],records,query)
        if not hits: raise AssertionError('The radio phrase was not recovered.')
        if search_transcripts([entry],records,'red bicycle'):
            raise AssertionError('An absent phrase produced a match.')
        hit=hits[0]
        lower,upper=(4.5,8.5) if args.profile=='quality' else (0.,3.)
        if not lower<=hit.start<hit.end<=upper:
            raise AssertionError('The recovered phrase falls outside its broad source-time region.')
        exported=export_clip(raw,'.mp4',identity,max(0,hit.start-.35),min(duration,hit.end+.5),root/'clips')
        if not Path(exported).exists(): raise AssertionError('Clip export was not created.')
        print(json.dumps(dict(profile=profile,query=query,phrase_start=hit.start,phrase_end=hit.end,
            absent_phrase_rejected=True,clip_exported=True,credit='NASA/JPL-Caltech'),indent=2))


if __name__=='__main__':
    main()
