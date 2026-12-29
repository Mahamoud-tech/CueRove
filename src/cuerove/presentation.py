"""Thumbnail files and safe, presentation-only timeline markup."""
from pathlib import Path
import html
import json
import math
import re
import cv2
from io import BytesIO


def highlighted_excerpt(text, query):
    parts = re.findall(r"[^\W_]+",query,re.UNICODE)
    if not parts:
        return html.escape(text)
    pattern = re.compile(r'(?<!\w)'+r'[\W_]+'.join(re.escape(p) for p in parts)+r'(?!\w)',re.IGNORECASE)
    output,offset = [],0
    for match in pattern.finditer(text):
        output.extend([html.escape(text[offset:match.start()]),'<mark>',html.escape(match.group()),'</mark>'])
        offset = match.end()
    output.append(html.escape(text[offset:]))
    return ''.join(output)


def load_reference_image(raw):
    from PIL import Image, UnidentifiedImageError
    if len(raw)>8*1024*1024:
        raise ValueError('Choose an image under 8 MB.')
    try:
        image = Image.open(BytesIO(raw), formats=('PNG', 'JPEG'))
    except UnidentifiedImageError as exc:
        raise ValueError('Use a real PNG or JPEG image, not a renamed file.') from exc
    with image:
        if image.format not in ('PNG','JPEG'):
            raise ValueError('Use a real PNG or JPEG image, not a renamed file.')
        if image.width*image.height>16_000_000:
            raise ValueError('Choose an image under 16 million pixels.')
        return image.convert('RGB')


def prepare_thumbnails(key, frames, ranges, root):
    root = Path(root)
    root.mkdir(parents=True,exist_ok=True)
    for i, video in enumerate(frames):
        target = root / f'{key}-{i}.jpg'
        if not target.exists():
            image = cv2.cvtColor(video[len(video)//2],cv2.COLOR_RGB2BGR)
            ok, encoded = cv2.imencode('.jpg',image,[cv2.IMWRITE_JPEG_QUALITY,75])
            if not ok:
                raise RuntimeError('Could not create a video preview.')
            target.write_bytes(encoded.tobytes())
    (root/f'{key}.json').write_text(json.dumps(ranges.tolist()),encoding='utf-8')


def thumbnail(entry, root, moment=None):
    root = Path(root)
    manifest = root / f'{entry.cache_key}.json'
    if not manifest.exists():
        return None
    try:
        ranges = json.loads(manifest.read_text(encoding='utf-8'))
        if not ranges or any(len(r)!=2 or not all(math.isfinite(v) for v in r) or r[1]<=r[0] for r in ranges):
            return None
    except (ValueError,TypeError,OSError):
        return None
    moment = entry.duration/4 if moment is None else moment
    index = min(range(len(ranges)),key=lambda i: abs(sum(ranges[i])/2-moment))
    path = root/f'{entry.cache_key}-{index}.jpg'
    return str(path) if path.exists() and path.stat().st_size and cv2.imread(str(path)) is not None else None


def timeline_markup(duration, hits, selected=None):
    if duration <= 0:
        return ''
    bars = []
    for hit in hits:
        start = max(0,min(duration,hit.start))
        end = max(start,min(duration,hit.end))
        selected_class = ' selected' if selected and hit.identity == selected.identity else ''
        label = html.escape(f'{hit.start:.1f}–{hit.end:.1f} seconds · {hit.kind}',quote=True)
        bars.append(f'<span class="timeline-hit{selected_class}" style="left:{100*start/duration:.4f}%;width:{100*(end-start)/duration:.4f}%" title="{label}"></span>')
    return '<div class="timeline-track" role="img" aria-label="Candidate ranges in this source video">'+''.join(bars)+'</div>'

