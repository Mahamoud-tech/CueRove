"""Isolated faster-whisper process; never changes the visual runtime."""
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import hashlib,os

import av
import imageio_ffmpeg
from faster_whisper import WhisperModel
from huggingface_hub import snapshot_download
from speech_audio import anchor_first_word, context_windows, prepare_levels,detect_regions


def run(request):
    window_mode=request.get('window_mode','context')
    if window_mode not in ('context','islands'):
        raise ValueError('Unknown speech window mode.')
    metadata = dict(model=request['model'], revision=request['revision'], words=[], segments=[],
                    language=None, status='no_audio', duration=request['duration'],window_mode=window_mode)
    with av.open(request['source']) as container:
        if not container.streams.audio:
            return metadata
    with tempfile.TemporaryDirectory() as directory:
        audio = Path(directory)/'audio.wav'
        # Preserve leading silence and stream offsets relative to the source timeline.
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-nostdin','-y',
            '-copyts','-start_at_zero','-i',request['source'],'-map','0:a:0',
            '-af','aresample=16000:async=1:first_pts=0','-ac','1','-t',str(request['duration']),
            str(audio)],check=True,capture_output=True,timeout=600)
        from faster_whisper.audio import decode_audio
        samples = decode_audio(str(audio), sampling_rate=16000)
        samples, gain_db, silent = prepare_levels(samples)
        metadata['recognition_gain_db'] = round(gain_db,2)
        if silent:
            metadata['status'] = 'no_speech'
            return metadata
        from faster_whisper.vad import VadOptions, get_speech_timestamps
        regions = detect_regions(samples,get_speech_timestamps,VadOptions(min_silence_duration_ms=500,
            max_speech_duration_s=28. if window_mode=='context' else float('inf')))
        if not regions:
            metadata['status'] = 'no_speech'
            return metadata
        from model_paths import model_dir
        local = model_dir('speech-models')/request['revision']
        model_path = str(local) if (local/'model.bin').exists() else snapshot_download(request['model'],revision=request['revision'],
            allow_patterns=['*.json','model.bin','vocabulary.*'])
        model = WhisperModel(model_path,device='cpu',compute_type='int8',cpu_threads=6)
        # Retain short pauses and surrounding audio so a sentence is not decoded
        # as unrelated fragments. Never concatenate or remove source-time gaps.
        windows=context_windows(regions,len(samples)) if window_mode=='context' else regions
        metadata['speech_windows']=[dict(start=w['start']/16000,end=w['end']/16000) for w in windows]
        checkpoint=Path(request['checkpoint']) if request.get('checkpoint') else None
        signature=hashlib.sha256(json.dumps([request.get('source_id'),request['model'],request['revision'],request['language'],request['duration'],window_mode]).encode()).hexdigest()
        completed=0
        if checkpoint and checkpoint.exists():
            try:
                previous=json.loads(checkpoint.read_text(encoding='utf-8'))
                if previous['signature']==signature and previous['metadata']['speech_windows']==metadata['speech_windows'] and 0<=previous['completed']<=len(windows):
                    metadata=previous['metadata'];completed=previous['completed']
            except (OSError,ValueError,KeyError,TypeError):pass
        for region_index, region in enumerate(windows):
            if region_index<completed:continue
            offset = region['start']/16000
            region_end = min(request['duration'],region['end']/16000)
            speech_start=min(r['start'] for r in regions if r['end']>region['start'] and r['start']<region['end'])/16000
            first_word=True
            segments, info = model.transcribe(samples[region['start']:region['end']],
                language=request['language'], task='transcribe',beam_size=5,
                word_timestamps=True,vad_filter=False,condition_on_previous_text=False,temperature=0.)
            metadata['language'] = info.language if metadata['language'] is None else metadata['language']
            for segment in segments:
                start, end = max(offset,offset+segment.start), min(region_end,offset+segment.end)
                if math.isfinite(start) and math.isfinite(end) and start < end:
                    metadata['segments'].append(dict(start=start,end=end,text=segment.text))
                for word in segment.words or []:
                    start, end = max(offset,offset+word.start), min(region_end,offset+word.end)
                    if first_word:
                        start=anchor_first_word(start,end,offset,speech_start)
                    if math.isfinite(start) and math.isfinite(end) and start < end:
                        metadata['words'].append(dict(text=word.word,start=start,end=end,
                            probability=word.probability,region=region_index))
                        first_word=False
            if checkpoint:
                fd,name=tempfile.mkstemp(dir=checkpoint.parent,suffix='.partial');os.close(fd)
                try:
                    Path(name).write_text(json.dumps(dict(signature=signature,completed=region_index+1,metadata=metadata),ensure_ascii=False),encoding='utf-8')
                    os.replace(name,checkpoint)
                finally:Path(name).unlink(missing_ok=True)
        metadata['status'] = 'ready' if metadata['words'] else 'no_speech'
    return metadata


if __name__ == '__main__':
    request = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    Path(request['output']).write_text(json.dumps(run(request),ensure_ascii=False),encoding='utf-8')
