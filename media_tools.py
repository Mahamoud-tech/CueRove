"""Local clip exports and small presentation helpers."""
from pathlib import Path
import hashlib
import math
import subprocess
import tempfile
import re,threading
from media_source import source_digest,source_file


_playback_codecs={}
_playback_lock=threading.RLock()


def browser_video(raw, suffix, source_id, duration, output_dir):
    """Keep browser-compatible MP4 direct; normalize unsupported codecs/containers."""
    if suffix.lower() not in {'.mp4','.avi','.mov','.mkv'}:
        raise ValueError('Unsupported source video format.')
    if suffix.lower()=='.mp4':
        with _playback_lock:
            compatible=_playback_codecs.get(source_id)
            if compatible is None:
                import imageio_ffmpeg
                with source_file(raw,suffix) as path:
                    try:probe=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-i',str(path)],capture_output=True,timeout=20,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    except subprocess.TimeoutExpired as exc:raise RuntimeError('Playback inspection timed out. Try an H.264 MP4.') from exc
                info=probe.stderr.decode(errors='replace');audio=re.findall(r'Audio:\s*(\w+)',info)
                compatible=bool(re.search(r'Video:\s*h264\b',info)) and all(codec in {'aac','mp3'} for codec in audio)
                if len(_playback_codecs)>=256:_playback_codecs.pop(next(iter(_playback_codecs)))
                _playback_codecs[source_id]=compatible
        if compatible:return raw
    return export_clip(raw,suffix,source_id,0.,duration,output_dir)


def export_clip(raw, suffix, source_id, start, end, output_dir):
    if source_digest(raw) != source_id:
        raise ValueError('The source upload does not match this result.')
    if not all(math.isfinite(x) for x in (start,end)) or not 0 <= start < end:
        raise ValueError('Choose a valid start and end time.')
    import imageio_ffmpeg
    import cv2
    root = Path(output_dir)
    root.mkdir(parents=True,exist_ok=True)
    key = hashlib.sha256(f'{source_id}:{start:.6f}:{end:.6f}:h264-cfr-v3'.encode()).hexdigest()
    target = root / f'{key}.mp4'
    if target.exists():
        cached = cv2.VideoCapture(str(target))
        try:
            fps = cached.get(cv2.CAP_PROP_FPS)
            count = cached.get(cv2.CAP_PROP_FRAME_COUNT)
            ok,_ = cached.read()
            if (ok and math.isfinite(fps) and fps > 0 and math.isfinite(count) and count > 0
                    and abs(count/fps-(end-start)) <= max(.2,2/fps)):
                return target
        finally:
            cached.release()
        target.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as folder,source_file(raw,suffix) as source:
        output = Path(folder)/'clip.mp4'
        cap = cv2.VideoCapture(str(source))
        try:
            fps, count = cap.get(cv2.CAP_PROP_FPS), cap.get(cv2.CAP_PROP_FRAME_COUNT)
            if not math.isfinite(fps) or not math.isfinite(count) or fps <= 0 or count < 1 or end > count/fps + 0.05:
                raise ValueError('Clip range is outside the source video.')
        finally:
            cap.release()
        # Re-encode instead of keyframe-only stream copying to honour the selected cut.
        # An input seek to zero can discard initial packed B-frames in older AVI
        # files. Read from the beginning directly when the requested cut starts there.
        command = [imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner','-loglevel','error',
                   '-nostdin','-y']
        accurate_seek=suffix.lower()=='.avi'
        if start>0 and not accurate_seek:
            command += ['-ss',str(start)]
        command += ['-i',str(source)]
        if start>0 and accurate_seek:
            command += ['-ss',str(start)]
        command += ['-t',str(end-start),
                   '-map','0:v:0','-map','0:a:0?','-c:v','libx264','-preset','veryfast',
                   '-crf','23','-fps_mode','cfr','-vf','scale=trunc(iw/2)*2:trunc(ih/2)*2',
                   '-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',str(output)]
        try:
            subprocess.run(command,check=True,capture_output=True,timeout=240)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError('Clip export timed out. Try a shorter range.') from exc
        except subprocess.CalledProcessError as exc:
            raise RuntimeError('Could not encode this source as MP4.') from exc
        if not output.exists() or not output.stat().st_size:
            raise RuntimeError('The encoder returned an empty clip.')
        output.replace(target)
    return target


def timecode(seconds):
    minutes, seconds = divmod(round(max(0,float(seconds)),1),60)
    return f'{int(minutes):02d}:{seconds:04.1f}'


def clip_timecode(seconds):
    """Readable editable source time, truncated so the ending stays in bounds."""
    milliseconds=math.floor(max(0,float(seconds))*1000+1e-6)
    minutes,remainder=divmod(milliseconds,60000)
    whole,fraction=divmod(remainder,1000)
    decimal=f'{fraction:03d}'.rstrip('0') or '0'
    return f'{minutes:02d}:{whole:02d}.{decimal}'


def parse_clip_time(text):
    """Accept minutes:seconds or plain seconds without treating decimals as dates."""
    try:
        parts=text.strip().split(':')
        if len(parts)==1:
            value=float(parts[0])
        elif len(parts)==2 and parts[0].isdigit() and 0<=float(parts[1])<60:
            value=int(parts[0])*60+float(parts[1])
        else:raise ValueError
        if not math.isfinite(value) or value<0:raise ValueError
        return value
    except (ValueError,TypeError):
        raise ValueError('Enter minutes:seconds, such as 00:09.5 for 9.5 seconds.') from None
