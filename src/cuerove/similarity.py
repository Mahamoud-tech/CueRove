"""Visual resemblance search. Similarity is not verification of an action."""
from pathlib import Path
import os
import tempfile
import numpy as np
from library import Hit
from search_engine import MODEL_REVISION


def cached_vectors(entry, cache, model, root):
    root = Path(root)
    root.mkdir(parents=True,exist_ok=True)
    revision=getattr(model,'revision',MODEL_REVISION)
    path = root / f'{entry.cache_key}-{revision}.npy'
    frames, ranges = cache.load(entry.cache_key)
    if path.exists():
        try:
            vectors = np.load(path,allow_pickle=False)
            dimension = model.embedding_dim if hasattr(model,'embedding_dim') else model.model.config.projection_dim
            if (vectors.shape != (len(frames), dimension) or
                    not np.isfinite(vectors).all() or
                    not np.allclose(np.linalg.norm(vectors,axis=1),1,atol=1e-3)):
                raise ValueError('Invalid visual index')
            return vectors,ranges
        except (ValueError,OSError,EOFError,TypeError):
            path.unlink(missing_ok=True)
    vectors = model.video_vectors(frames,ranges=ranges) if hasattr(model,'embedding_dim') else model.video_vectors(frames)
    fd, name = tempfile.mkstemp(suffix='.npy',dir=root)
    os.close(fd)
    try:
        np.save(name,vectors,allow_pickle=False)
        os.replace(name,path)
    finally:
        Path(name).unlink(missing_ok=True)
    return vectors,ranges


def find_similar(entries,cache,model,root,reference_hit=None,reference_image=None,progress=None):
    if not entries:
        raise ValueError('Prepare at least one video before visual search.')
    if (reference_hit is None) == (reference_image is None):
        raise ValueError('Choose one reference moment or image.')
    if reference_hit:
        entry = next(e for e in entries if e.source_id == reference_hit.source_id)
        vectors,ranges = cached_vectors(entry,cache,model,root)
        middle = (reference_hit.start+reference_hit.end)/2
        index = min(range(len(ranges)),key=lambda i: abs(float(ranges[i].mean())-middle))
        reference = vectors[index]
        label = f'More like {entry.name} at {middle:.1f}s'
    else:
        from face_detail import fit_frame
        from search_engine import SAMPLE_EDGE,SAMPLE_FRAMES
        image = fit_frame(np.asarray(reference_image.convert('RGB')),SAMPLE_EDGE)
        reference = model.video_vectors([np.stack([image]*SAMPLE_FRAMES)])[0]
        label = 'Similar to reference image'
    hits = []
    from search_engine import Match, select_matches
    for i, entry in enumerate(entries):
        vectors,ranges = cached_vectors(entry,cache,model,root)
        scores = vectors @ reference
        matches = []
        for section,((start,end),score) in enumerate(zip(ranges,scores)):
            if reference_hit and entry.source_id == reference_hit.source_id:
                overlap = max(0,min(end,reference_hit.end)-max(start,reference_hit.start))
                if overlap / max(1e-6,end-start) >= 0.5:
                    continue
            matches.append(Match(float(score),float(start),float(end),section))
        hits.extend(Hit(entry.source_id,entry.name,label,label,'similar',m.score,m.start,m.end)
                    for m in select_matches(matches,5))
        if progress:
            progress((i+1)/len(entries),'Finding visually similar moments…')
    return sorted(hits,key=lambda h:(-h.score,h.source_name,h.start))
