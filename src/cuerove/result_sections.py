"""Visual result views separate original-query ranking from looser suggestions.

The first three are a display shortlist, not a calibrated confidence threshold.
No view proves that the requested object or action is present.
"""
import math


def image_search(result):
    return result.get('query')=='Reference image' and not result.get('nearest') and not result.get('direct')


def visual_sections(result,ratings=None,shortlist=3):
    ratings=ratings or {}
    views={key:[] for key in ('text','best','more','related','similar','wrong')}
    seen=set()
    def unique(hits):
        rows=[]
        for hit in sorted(hits,key=lambda h:(-h.score,h.source_name,h.start)):
            if not math.isfinite(hit.score) or hit.identity in seen:continue
            seen.add(hit.identity)
            if ratings.get(hit.identity)=='Wrong':views['wrong'].append(hit)
            else:rows.append(hit)
        return rows
    views['text']=unique(result.get('text_matches',[]))
    checked=result.get('checked') and not result.get('advisory_check')
    if image_search(result):
        candidates=unique(result.get('similar',[]))
    else:
        candidates=unique(result.get('direct',[]) if checked else result.get('nearest') or result.get('direct',[]))
    candidates.sort(key=lambda h:(ratings.get(h.identity)!='Correct',-h.score,h.source_name,h.start))
    views['best']=candidates[:shortlist]
    views['more']=candidates[shortlist:]
    if checked:
        accepted={(h.source_id,h.start,h.end) for h in candidates}
        views['more'].extend(unique([h for h in result.get('nearest',[]) if (h.source_id,h.start,h.end) not in accepted]))
    views['related']=unique(result.get('related',[]))
    if not image_search(result):views['similar']=unique(result.get('similar',[]))
    return views
