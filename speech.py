"""Versioned local speech transcripts and literal phrase retrieval."""
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile
import unicodedata
from media_source import source_digest,source_file,MAX_REFERENCE_SECONDS

from library import Hit

MODELS = {
    'Quality · large-v3': ('Systran/faster-whisper-large-v3', 'edaa852ec7e145841d8ffdb056a99866b5f0a478'),
    'Fast · turbo': ('dropbox-dash/faster-whisper-large-v3-turbo', '0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf'),
}
DECODING_MODES = {'Quality · large-v3':'context','Fast · turbo':'islands'}
ACTIVE_PROFILES=('Quality · large-v3',)
VERSION = 6


def read_cached(path, source_id):
    try:
        cached = json.loads(Path(path).read_text(encoding='utf-8'))
        if cached['source_id'] != source_id or cached['version'] != VERSION:
            return None
        if cached['status'] not in ('ready','no_audio','no_speech') or not isinstance(cached['segments'],list):
            return None
        if (not isinstance(cached['words'],list) or not math.isfinite(cached['duration'])
                or cached['duration'] <= 0 or (cached['status']=='ready' and not cached['words'])):
            return None
        gain = cached.get('recognition_gain_db',0.)
        if not math.isfinite(gain) or not 0 <= gain <= 40.01:
            return None
        for segment in cached['segments']:
            if (not isinstance(segment['text'],str) or not all(math.isfinite(segment[k]) for k in ('start','end'))
                    or not 0 <= segment['start'] < segment['end'] <= cached['duration']):
                return None
        for word in cached['words']:
            if (not isinstance(word['text'],str) or not all(math.isfinite(word[k]) for k in ('start','end'))
                    or not 0 <= word['start'] < word['end'] <= cached['duration']):
                return None
        return cached
    except (OSError,ValueError,KeyError,TypeError):
        return None


def tokens(text):
    normalized = unicodedata.normalize('NFC',text.casefold()).replace('’',"'")
    return [token.replace("'",'') for token in re.findall(r"[^\W_]+(?:'[^\W_]+)*", normalized, re.UNICODE)]


def cache_path(root, source_id, profile, language):
    signature = json.dumps([source_id, MODELS[profile], language, VERSION])
    return Path(root) / (hashlib.sha256(signature.encode()).hexdigest() + '.json')


def transcribe(raw, suffix, source_id, duration, root, profile, language=None):
    if profile not in ACTIVE_PROFILES:
        raise ValueError('The duplicate speech profile was retired. Use Quality · large-v3.')
    if not math.isfinite(duration) or not 0 < duration <= MAX_REFERENCE_SECONDS+.05:
        raise ValueError('Speech processing supports recordings up to sixty minutes.')
    if source_digest(raw) != source_id:
        raise ValueError('Speech source does not match this video.')
    target = cache_path(root, source_id, profile, language)
    cached = read_cached(target,source_id)
    if cached is not None:
        return cached
    base = Path(__file__).parent
    runtime = base / '.speech-venv/Scripts/python.exe'
    if not runtime.exists():
        raise RuntimeError('Run Setup-Speech.ps1 once to install the speech engine.')
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as folder,source_file(raw,suffix) as source:
        response = Path(folder) / 'transcript.json'
        request = Path(folder) / 'request.json'
        model, revision = MODELS[profile]
        request.write_text(json.dumps(dict(source=str(source), output=str(response),
            model=model, revision=revision, language=language, duration=duration,
            source_id=source_id,checkpoint=str(target.with_suffix('.partial.json')),
            window_mode=DECODING_MODES[profile])), encoding='utf-8')
        try:
            process = subprocess.run([str(runtime), str(base/'speech_worker.py'), str(request)],
                capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=3600)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError('Speech processing exceeded one hour. Try a shorter video.') from exc
        if process.returncode or not response.exists():
            raise RuntimeError('Speech processing failed: ' + process.stderr[-1500:])
        result = json.loads(response.read_text(encoding='utf-8'))
        result.update(source_id=source_id, version=VERSION)
        with tempfile.NamedTemporaryFile(mode='w',suffix='.tmp',dir=target.parent,encoding='utf-8',delete=False) as output:
            json.dump(result,output,ensure_ascii=False)
            temporary = Path(output.name)
        try:
            temporary.replace(target)
            target.with_suffix('.partial.json').unlink(missing_ok=True)
        finally:
            temporary.unlink(missing_ok=True)
        return result


def search_transcripts(entries, transcripts, query):
    wanted = tokens(query)
    if not wanted:
        raise ValueError('Enter a spoken word or phrase.')
    hits = []
    for entry in entries:
        transcript = transcripts.get(entry.source_id)
        if not transcript:
            continue
        words = transcript['words']
        flattened = [(token, i) for i, word in enumerate(words) for token in tokens(word['text'])]
        for start in range(len(flattened)-len(wanted)+1):
            part = flattened[start:start+len(wanted)]
            if [t for t,_ in part] != wanted:
                continue
            first, last = part[0][1], part[-1][1]
            selected = words[first:last+1]
            if any(b['start']-a['end'] > 1.5 for a,b in zip(selected,selected[1:])):
                continue
            snippet = ''.join(w['text'] for w in words[max(0,first-4):last+5]).strip()
            hits.append(Hit(entry.source_id,entry.name,query,snippet,'speech',0.,
                            selected[0]['start'],selected[-1]['end'],True))
    return list({hit.identity:hit for hit in sorted(hits,key=lambda h:(h.source_name,h.start))}.values())


def export_speech(hits, transcripts, query,matching='Exact words',semantic_model=None):
    return json.dumps(dict(query=query, human_verified=False, matches=[asdict(h) for h in hits],
        transcripts=transcripts,speech_matching=matching,semantic_model=semantic_model), ensure_ascii=False, indent=2)


def subtitle_time(seconds):
    milliseconds = round(seconds*1000)
    hours, milliseconds = divmod(milliseconds,3_600_000)
    minutes, milliseconds = divmod(milliseconds,60_000)
    seconds, milliseconds = divmod(milliseconds,1000)
    return f'{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}'


def export_subtitles(transcript):
    return '\n\n'.join(f"{i}\n{subtitle_time(s['start'])} --> {subtitle_time(s['end'])}\n{s['text'].strip()}"
        for i,s in enumerate(transcript.get('segments',[]),1)) + '\n'
