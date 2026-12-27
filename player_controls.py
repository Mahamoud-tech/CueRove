"""Source-clock seeking beyond the native widget's whole-second time fields."""
import hashlib
import json
import math


def seek_script(selector,start,end,revision=0):
    config=json.dumps(dict(selector=selector,start=float(start),end=None if end is None else float(end),revision=revision),allow_nan=False)
    return '<script>(() => { const config='+config+''';
        const video=document.querySelector(config.selector);
        if (!video) return;
        if (video.cueTimelineCleanup) { video.cueTimelineCleanup(); video.cueTimelineCleanup=null; }
        if (video.cueRoveReady) video.removeEventListener('loadedmetadata',video.cueRoveReady);
        if (video.cueRoveStop) video.removeEventListener('timeupdate',video.cueRoveStop);
        video.cueRoveReady=() => { video.currentTime=config.start; };
        video.cueRoveStop=() => {
            if (config.end !== null && video.currentTime >= config.end) {
                video.pause();
                if (Math.abs(video.currentTime-config.end) > 0.03) video.currentTime=config.end;
            }
        };
        video.addEventListener('timeupdate',video.cueRoveStop);
        if (video.readyState >= 1) requestAnimationFrame(video.cueRoveReady);
        else video.addEventListener('loadedmetadata',video.cueRoveReady,{once:true});
    })();</script>'''


def full_recording_controls(selector,start,end,duration):
    """A full-source seek bar with a persistent selected-range highlight."""
    if not all(math.isfinite(t) for t in (start,end,duration)) or not 0<=start<end<=duration:
        raise ValueError('Selected moment is outside the recording.')
    from media_tools import clip_timecode
    identity='recording-'+hashlib.sha256(f'{selector}:{start}:{end}'.encode()).hexdigest()[:16]
    config=json.dumps(dict(id=identity,selector=selector,start=float(start),end=float(end),duration=float(duration)),allow_nan=False)
    config=config.replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    left=100*start/duration;width=100*(end-start)/duration
    return f'''<section id="{identity}" class="recording-controls" aria-label="Full recording timeline">
        <div class="recording-heading"><strong>Full recording</strong>
            <span class="recording-selection" id="{identity}-selection">Selected moment {clip_timecode(start)} – {clip_timecode(end)}</span></div>
        <div class="recording-track"><div class="recording-track-base"></div>
            <div class="recording-highlight" style="left:{left:.6f}%;width:{width:.6f}%" aria-hidden="true"></div>
            <input class="recording-seek" type="range" min="0" max="{duration}" step="0.05" value="{start}"
                aria-label="Playback position in full recording" aria-describedby="{identity}-selection">
        </div>
        <div class="recording-clock-row"><output class="recording-clock" aria-live="off">{clip_timecode(start)} / {clip_timecode(duration)}</output>
            <span class="recording-state" aria-live="polite">Within selected moment</span></div>
        <div class="recording-actions"><button type="button" class="recording-jump">Jump to moment</button>
            <button type="button" class="recording-start">Watch from start</button></div>
        <p class="recording-note">Drag or click the timeline to explore. The highlighted range stays selected for download.</p>
    </section><script>(() => {{ const config={config};''' + '''
        function setup(attempts) {
            const root=document.getElementById(config.id);
            const video=document.querySelector(config.selector);
            if (!root || !video) {
                if (attempts>0) requestAnimationFrame(() => setup(attempts-1));
                return;
            }
            if (video.cueTimelineCleanup) video.cueTimelineCleanup();
            const slider=root.querySelector('.recording-seek');
            const output=root.querySelector('.recording-clock');
            const state=root.querySelector('.recording-state');
            function clock(seconds) {
                const tenths=Math.floor(Math.max(0,seconds)*10+0.00001);
                const minutes=Math.floor(tenths/600);
                const whole=Math.floor(tenths/10)%60;
                return String(minutes).padStart(2,'0')+':'+String(whole).padStart(2,'0')+'.'+tenths%10;
            }
            function sync() {
                const now=Math.min(config.duration,Math.max(0,video.currentTime));
                slider.value=now;
                slider.setAttribute('aria-valuetext',clock(now)+' of '+clock(config.duration));
                output.textContent=clock(now)+' / '+clock(config.duration);
                const within=now>=config.start && now<=config.end;
                root.classList.toggle('within-selection',within);
                const label=within?'Within selected moment':'Watching full recording';
                if (state.textContent!==label) state.textContent=label;
            }
            slider.addEventListener('input',() => { video.currentTime=Number(slider.value); sync(); });
            root.querySelector('.recording-jump').addEventListener('click',() => { video.currentTime=config.start; sync(); });
            root.querySelector('.recording-start').addEventListener('click',() => {
                video.currentTime=0;
                video.play().catch(() => {});
                sync();
            });
            video.addEventListener('timeupdate',sync);
            video.addEventListener('loadedmetadata',sync);
            video.cueTimelineCleanup=() => {
                video.removeEventListener('timeupdate',sync);
                video.removeEventListener('loadedmetadata',sync);
            };
            sync();
        }
        setup(30);
    })();</script>'''
