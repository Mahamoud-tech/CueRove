"""Conservative level preparation for recognition, never for source exports."""
import math
import numpy as np


def anchor_first_word(start,end,window_start,speech_start):
    """Avoid pinning a boundary-aligned first word to added leading context."""
    if start-window_start < .02 and window_start < speech_start < end:
        return speech_start
    return start


def context_windows(regions, sample_count, sample_rate=16000):
    """Keep nearby speech in bounded original-time windows, including pauses."""
    if sample_count < 0 or sample_rate <= 0:
        raise ValueError('Invalid audio timeline.')
    padding=round(.35*sample_rate)
    join_gap=round(1.2*sample_rate)
    max_span=30*sample_rate
    windows=[]
    for region in regions:
        start,end=int(region['start']),int(region['end'])
        if not 0 <= start < end <= sample_count:
            raise ValueError('Speech region falls outside the audio timeline.')
        if windows and start < windows[-1]['start']:
            raise ValueError('Speech regions must follow source time.')
        if windows and start-windows[-1]['end'] <= join_gap and end-windows[-1]['start']+2*padding <= max_span:
            windows[-1]['end']=max(windows[-1]['end'],end)
        else:
            windows.append(dict(start=start,end=end))
    padded=[]
    for i,window in enumerate(windows):
        start=max(0,window['start']-padding)
        end=min(sample_count,window['end']+padding)
        if padded and start < padded[-1]['end']:
            boundary=(windows[i-1]['end']+window['start'])//2
            padded[-1]['end']=boundary
            start=boundary
        # The detector already bounds continuous regions to 28 seconds. Reject
        # an unbounded region rather than silently cutting a spoken word.
        if end-start > max_span:
            raise ValueError('Speech region exceeds the decoding window.')
        padded.append(dict(start=start,end=end))
    return padded


def prepare_levels(samples):
    samples = np.asarray(samples,dtype=np.float32)
    if samples.ndim != 1 or not np.isfinite(samples).all():
        raise ValueError('Speech decoding returned invalid audio samples.')
    peak = float(np.max(np.abs(samples))) if samples.size else 0.
    if peak <= 1e-7:
        return samples,0.,True
    # Lift quiet recordings before VAD; do not attenuate normal recordings or
    # claim to improve signal-to-noise ratio. Cap amplification at 40 dB.
    gain = min(100.,.5/peak) if peak < .01 else 1.
    return samples*gain,20*math.log10(gain),False


def detect_regions(samples,detector,options,sample_rate=16000):
    """Trim only digital leading/trailing silence before VAD, preserving source time."""
    first=None;last=None;step=sample_rate*10
    for offset in range(0,len(samples),step):
        active=np.flatnonzero(np.abs(samples[offset:offset+step])>1e-7)
        if len(active):first=offset+int(active[0]);break
    if first is None:return []
    for end in range(len(samples),0,-step):
        start=max(0,end-step);active=np.flatnonzero(np.abs(samples[start:end])>1e-7)
        if len(active):last=start+int(active[-1])+1;break
    start=max(0,first-round(.35*sample_rate));end=min(len(samples),last+round(.35*sample_rate))
    return [dict(start=int(region['start'])+start,end=int(region['end'])+start) for region in detector(samples[start:end],options)]
