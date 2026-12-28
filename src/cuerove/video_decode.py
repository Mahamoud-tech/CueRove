"""Timestamp-based frame reads for containers with unreliable frame-number indexes."""
from bisect import bisect_left
import math
from pathlib import Path
import re
import subprocess
import tempfile
import numpy as np


def decode_timestamps(path, times, framing='crop', edge=224, _recover_tail=True):
    import imageio_ffmpeg
    if framing not in {'crop','fit'}:
        raise ValueError('Unsupported frame view.')
    if isinstance(edge,bool) or not isinstance(edge,int) or not 224<=edge<=1024:
        raise ValueError('Unsupported frame resolution.')
    times=list(times)
    if not times or len(times)>4800 or any(not math.isfinite(t) or not 0<=t<=3600 for t in times):
        raise ValueError('Invalid frame timestamps.')
    if len(times)*edge*edge>4800*224*224:
        raise ValueError('Requested frames exceed the decoding memory budget.')
    unique=sorted(set(times))
    # Container frame counts and timestamps can differ by a fraction of a
    # millisecond. Accept that rounding only; larger gaps must still fail.
    epsilon=0.001
    terms=[f'isnan(prev_selected_t)*gte(t+{epsilon},{unique[0]:.9f})']
    terms += [f'gte(t+{epsilon},{t:.9f})*lt(prev_selected_t+{epsilon},{t:.9f})' for t in unique[1:]]
    # A balanced expression avoids a deep left-recursive tree on long videos.
    while len(terms)>1:
        terms=[f'({terms[i]}+{terms[i+1]})' if i+1<len(terms) else terms[i]
            for i in range(0,len(terms),2)]
    if framing=='crop':
        transform=f'scale={edge}:{edge}:force_original_aspect_ratio=increase:flags=bilinear,format=rgb24,crop={edge}:{edge}:trunc((iw-{edge})/2):trunc((ih-{edge})/2)'
    else:
        transform=f'scale={edge}:{edge}:force_original_aspect_ratio=decrease:flags=bilinear,format=rgb24,pad={edge}:{edge}:trunc((ow-iw)/2):trunc((oh-ih)/2)'
    with tempfile.TemporaryDirectory(prefix='cuerove-frame-times-') as folder:
        script=Path(folder)/'select.ffscript'
        script.write_text("select='"+terms[0]+"',"+transform+',showinfo',encoding='utf-8')
        command=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','info','-nostdin',
            '-i',str(path),'-map','0:v:0','-an','-filter_script:v',str(script),
            '-frames:v',str(len(unique)),'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
        try:
            result=subprocess.run(command,capture_output=True,timeout=240,
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        except (subprocess.TimeoutExpired,OSError) as exc:
            raise ValueError('Could not decode the requested source frames.') from exc
    def recover_tail():
        if not _recover_tail or not Path(path).is_file():return None
        duration=decoded_duration(path)
        import cv2
        cap=cv2.VideoCapture(str(path))
        try:fps=cap.get(cv2.CAP_PROP_FPS)
        finally:cap.release()
        # A time within the final frame is valid; a time beyond the decoded
        # endpoint is not evidence for that frame. Allow only timestamp rounding.
        if not math.isfinite(fps) or fps<=0 or max(times)>duration+epsilon:return None
        last=max(0.,duration-1/fps)
        adjusted=[min(t,last) for t in times]
        if adjusted==times:return None
        return decode_timestamps(path,adjusted,framing,edge,_recover_tail=False)
    frame_size=edge*edge*3
    if not result.returncode and not result.stdout and _recover_tail:
        recovered=recover_tail()
        if recovered is not None:return recovered
    if result.returncode or not result.stdout or len(result.stdout)%frame_size or len(result.stdout)>len(unique)*frame_size:
        raise ValueError('Video decoding failed. Try a standard MP4.')
    logs=result.stderr.decode('utf-8',errors='replace')
    time_base=re.search(r'config in time_base:\s*(\d+)/(\d+)',logs)
    pts=[int(x) for x in re.findall(r'\bn:\s*\d+\s+pts:\s*(-?\d+)\s+pts_time:',logs)]
    frames=np.frombuffer(result.stdout,dtype=np.uint8).reshape(-1,edge,edge,3)
    if time_base is None or len(pts)!=len(frames):
        raise ValueError('The decoder did not return usable frame timestamps.')
    numerator,denominator=map(int,time_base.groups())
    if numerator<=0 or denominator<=0:
        raise ValueError('Invalid decoder time base.')
    actual=[p*numerator/denominator for p in pts]
    if any(b<a for a,b in zip(actual,actual[1:])):
        raise ValueError('The decoder returned unordered frames.')
    indices=[bisect_left(actual,t-epsilon) for t in times]
    if any(i>=len(frames) for i in indices):
        recovered=recover_tail()
        if recovered is not None:return recovered
        raise ValueError('A requested source timestamp could not be decoded.')
    return np.stack([frames[i] for i in indices])


def decode_frame_at(path, seconds):
    return decode_timestamps(path,[seconds])[0]


def decoded_duration(path):
    """Measure a damaged header's endpoint with a bounded, video-only decode."""
    import subprocess,imageio_ffmpeg
    try:
        result=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-nostdin','-i',str(path),
            '-map','0:v:0','-an','-progress','pipe:1','-f','null','-'],capture_output=True,text=True,timeout=240,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    except (subprocess.TimeoutExpired,OSError) as exc:
        raise ValueError('Automatic video recovery could not finish. Try a shorter H.264 MP4 export.') from exc
    values=[int(line.split('=',1)[1])/1e6 for line in result.stdout.splitlines()
            if line.startswith('out_time_us=') and line.split('=',1)[1].isdigit()]
    if result.returncode or not values or max(values)<=0:
        raise ValueError('This video has an unreadable stream. Export a new H.264 MP4 from the original.')
    return max(values)

