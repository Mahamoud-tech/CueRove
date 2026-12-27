"""Final Cut Pro 7 interchange sequence referencing verified local originals."""
from pathlib import Path
import math,subprocess,re
import xml.etree.ElementTree as ET
import cv2
from moment_bundle import validate_moments


def editorial_sequence(moments,source_reader,fps=30):
    validate_moments(moments)
    if fps not in (24,25,30,50,60):raise ValueError('Choose a supported sequence frame rate.')
    root=ET.Element('xmeml',version='5');sequence=ET.SubElement(root,'sequence',id='cuerove-selects');ET.SubElement(sequence,'name').text='CueRove selects'
    def rate(parent,value):
        r=ET.SubElement(parent,'rate')
        ntsc=abs(value-round(value)*1000/1001)<.01
        ET.SubElement(r,'timebase').text=str(round(value));ET.SubElement(r,'ntsc').text='TRUE' if ntsc else 'FALSE'
    rate(sequence,fps);media=ET.SubElement(sequence,'media');video=ET.SubElement(media,'video');track=ET.SubElement(video,'track');audio=ET.SubElement(media,'audio');audio_track=ET.SubElement(audio,'track');cursor=0
    for i,(hit,note) in enumerate(moments,1):
        path=Path(source_reader(hit.source_id)).resolve(strict=True)
        cap=cv2.VideoCapture(str(path))
        try:source_fps=cap.get(cv2.CAP_PROP_FPS);count=cap.get(cv2.CAP_PROP_FRAME_COUNT);width=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));height=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        finally:cap.release()
        if not math.isfinite(source_fps) or source_fps<=0 or hit.end>count/source_fps+.05:raise ValueError('The selected range is outside its source.')
        length=max(1,round((hit.end-hit.start)*fps));source_in=round(hit.start*source_fps);source_out=round(hit.end*source_fps)
        import imageio_ffmpeg
        probe=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-i',str(path)],capture_output=True,timeout=20,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        has_audio=b'Audio:' in probe.stderr
        audio_line=next((line for line in probe.stderr.decode(errors='replace').splitlines() if 'Audio:' in line),'')
        sample_rate=re.search(r'(\d+) Hz',audio_line)
        for target,kind in ([(track,'video'),(audio_track,'audio')] if has_audio else [(track,'video')]):
            clip=ET.SubElement(target,'clipitem',id=f'{kind}-{i}');ET.SubElement(clip,'name').text=Path(hit.source_name).name
            for key,value in [('duration',round(count)),('start',cursor),('end',cursor+length),('in',source_in),('out',source_out)]:ET.SubElement(clip,key).text=str(value)
            rate(clip,source_fps);file=ET.SubElement(clip,'file',id=f'source-{kind}-{i}');ET.SubElement(file,'name').text=path.name;ET.SubElement(file,'pathurl').text=path.as_uri();ET.SubElement(file,'duration').text=str(round(count));rate(file,source_fps)
            source_media=ET.SubElement(file,'media');v=ET.SubElement(source_media,'video');character=ET.SubElement(v,'samplecharacteristics');ET.SubElement(character,'width').text=str(width);ET.SubElement(character,'height').text=str(height);rate(character,source_fps)
            if has_audio:
                a=ET.SubElement(source_media,'audio')
                if 'stereo' in audio_line:ET.SubElement(a,'channelcount').text='2'
                elif 'mono' in audio_line:ET.SubElement(a,'channelcount').text='1'
                if sample_rate:
                    sample=ET.SubElement(a,'samplecharacteristics');ET.SubElement(sample,'samplerate').text=sample_rate.group(1)
            link=ET.SubElement(clip,'sourcetrack');ET.SubElement(link,'mediatype').text=kind;ET.SubElement(link,'trackindex').text='1'
            ET.SubElement(clip,'comments').text=str(note)[:2000]
        cursor+=length
    ET.SubElement(sequence,'duration').text=str(cursor)
    return b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n'+ET.tostring(root,encoding='utf-8')
