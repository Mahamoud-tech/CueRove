"""Require speech evidence near a ranked visual candidate in the same source."""
import math
from library import Hit


def require_conditions(visual,speech,query,tolerance=0.,limit=12):
    if not math.isfinite(tolerance) or not 0<=tolerance<=10:raise ValueError('Choose a tolerance from zero to ten seconds.')
    rows=[];seen=set()
    for rank,hit in enumerate(visual):
        for spoken in speech:
            if hit.source_id!=spoken.source_id:continue
            gap=max(hit.start,spoken.start)-min(hit.end,spoken.end)
            if gap>tolerance or (tolerance==0 and gap>=0):continue
            key=(hit.source_id,hit.start,hit.end,spoken.start,spoken.end)
            if key in seen:continue
            seen.add(key)
            rows.append(Hit(hit.source_id,hit.source_name,query,'Visual candidate + recognized speech: '+spoken.description,'both_conditions',1/(61+rank),min(hit.start,spoken.start),max(hit.end,spoken.end)))
    return sorted(rows,key=lambda h:(-h.score,h.source_name,h.start))[:limit]
