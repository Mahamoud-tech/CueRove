"""Cross-video retrieval and optional source-based timestamp refinement."""
from dataclasses import asdict, dataclass, replace
from pathlib import Path
import hashlib
import json
import tempfile

from query_language import plan_query
from search_engine import MODEL_ID, MODEL_REVISION, group_intervals, sample_video, select_matches, fuse_rankings


@dataclass(frozen=True)
class VideoEntry:
    source_id: str
    name: str
    cache_key: str
    duration: float


@dataclass(frozen=True)
class Hit:
    source_id: str
    source_name: str
    query: str
    description: str
    kind: str
    score: float
    start: float
    end: float
    refined: bool = False

    @property
    def identity(self):
        content = [self.source_id, self.query, self.description, self.kind,
                   round(float(self.start), 6), round(float(self.end), 6)]
        return hashlib.sha256(json.dumps(content).encode()).hexdigest()


def make_hits(entry, matches, query, description, kind):
    return [Hit(entry.source_id, entry.name, query, description, kind,
                float(match.score), float(match.start), float(match.end)) for match in matches]


def check_interval(verifier, frames, query, match):
    """Bracket a successful shot retry by adjacent samples, in original source time."""
    if not callable(getattr(type(verifier),'check_with_evidence',None)):
        keep,answer=verifier.check(frames,query)
        return keep,answer,match,None
    evidence=verifier.check_with_evidence(frames,query)
    match=replace(match,support=evidence.get('support'))
    span=evidence['frame_span']
    if evidence['accepted'] and span is not None:
        first,last=span
        intervals=len(frames)-1
        # A cut lies somewhere between samples. Keep one adjacent sample of
        # context instead of claiming an exact cut or exact action onset.
        start=max(0,first-1)/intervals
        end=min(intervals,last+1)/intervals
        duration=match.end-match.start
        match=replace(match,start=match.start+duration*start,end=match.start+duration*end)
    return evidence['accepted'],evidence['answer'],match,span


def check_source_interval(verifier,frames,query,match,entry,detail_provider=None):
    views=detail_provider(entry,match.start,match.end,query) if detail_provider else None
    if views:
        inspected=[]
        for view in views[:3]:
            if not 0<=view.start<view.end<=entry.duration+.05:
                raise ValueError('Face evidence is outside the source recording.')
            original=replace(match,start=view.start,end=min(view.end,entry.duration))
            keep,answer,checked,span=check_interval(verifier,view.frames,query,original)
            inspected.append(dict(start=view.start,end=view.end,box=list(view.box),frame_size=view.frame_size,
                                  accepted=bool(keep),answer=answer,model_support=checked.support))
            if keep:
                return keep,answer,checked,span,dict(view='face detail',face_views=inspected)
        return False,inspected[-1]['answer'],match,None,dict(view='face detail',face_views=inspected)
    keep,answer,checked,span=check_interval(verifier,frames,query,match)
    return keep,answer,checked,span,dict(view='standard samples',face_views=[])


def supported_intervals(matches, verifier, section_count):
    """Weak isolated responses need stronger evidence; brief strong matches remain valid."""
    if getattr(verifier,'profile',None)!='quality':
        return matches
    from verification import ISOLATED_MIN_SUPPORT,QUALITY_MIN_SUPPORT,CONTEXT_MIN_SUPPORT
    viable=[m for m in matches if m.support is None or m.support>=CONTEXT_MIN_SUPPORT]
    seeds=[m for m in viable if m.support is None or m.support>=QUALITY_MIN_SUPPORT]
    def overlaps(a,b):
        return a.section!=b.section and min(a.end,b.end)-max(a.start,b.start)>.1
    retained=[m for m in seeds if section_count<=1 or m.support is None or m.support>=ISOLATED_MIN_SUPPORT
              or any(overlaps(m,n) for n in viable)]
    # Context may extend one accepted seed, but cannot relay acceptance indefinitely.
    return [m for m in viable if m in retained or any(overlaps(m,n) for n in retained)]


def mark_temporal_checks(checks, source_id, kind, kept):
    sections={match.section for match in kept}
    for check in checks:
        if check['source_id']==source_id and check['type']==kind:
            retained=check['accepted'] and check['section'] in sections
            check['retained_after_temporal_check']=retained
            check['rejection_reason']='insufficient temporal support' if check['accepted'] and not retained else None


def search_library(entries, cache, model, verifier, query, alternative="", progress=None,
                   descriptions=None, allow_fallback=True, detail_provider=None,
                   candidate_limit=None,advisory=False):
    if not entries:
        raise ValueError("Prepare at least one video before searching.")
    plan = plan_query(query)
    checker = ({'model':getattr(verifier,'model_id',None),'revision':getattr(verifier,'revision',None),
                'profile':getattr(verifier,'profile',None)} if verifier else None)
    phrases = list(dict.fromkeys(descriptions if descriptions is not None else [plan.canonical]))
    if not phrases or len(phrases) > 3 or any(not p.strip() for p in phrases):
        raise ValueError('Select one to three search descriptions.')
    # Fuse each query's ranking over the entire library. Per-video fusion would
    # make the best section of every source tie regardless of its raw relevance.
    ranked_sources = {}
    if len(phrases) > 1:
        from search_engine import Match
        global_rankings = [[] for _ in phrases]
        identities = {}
        offset = 0
        for entry in entries:
            frames,ranges = cache.load(entry.cache_key)
            raw = (model.rank_queries(frames,ranges,phrases) if hasattr(model,'rank_queries')
                   else [model.search(frames,ranges,phrase) for phrase in phrases])
            for query_index,ranking in enumerate(raw):
                for match in ranking:
                    identity = offset + match.section
                    identities[identity] = (entry.source_id,match.section)
                    global_rankings[query_index].append(replace(match,section=identity))
            offset += len(frames)
        for match in fuse_rankings(global_rankings):
            source_id,section = identities[match.section]
            ranked_sources.setdefault(source_id,[]).append(replace(match,section=section))
    # Retrieve first, then spend optional checking only on a bounded, library-wide
    # shortlist. Preserve candidates even if an advisory checker rejects them.
    if candidate_limit is not None:
        if not isinstance(candidate_limit,int) or not 1<=candidate_limit<=50:
            raise ValueError('Choose between one and fifty candidates.')
        if len(phrases)==1:
            for entry_index,entry in enumerate(entries):
                frames,ranges=cache.load(entry.cache_key)
                from search_engine import SearchModel
                callback=(lambda value:progress(value,f'Encoding {entry.name} · {round(value*100)}%')) if progress else None
                ranked_sources[entry.source_id]=(model.search(frames,ranges,phrases[0],progress=callback) if isinstance(model,SearchModel) else model.search(frames,ranges,phrases[0]))
        pool=[(entry.source_id,match) for entry in entries for match in ranked_sources[entry.source_id]]
        chosen=[]
        for source_id,match in sorted(pool,key=lambda item:(-item[1].score,item[0],item[1].start)):
            if any(source_id==other_id and max(0,min(match.end,other.end)-max(match.start,other.start))/
                   (max(match.end,other.end)-min(match.start,other.start))>=.3 for other_id,other in chosen):
                continue
            chosen.append((source_id,match))
            if len(chosen)==candidate_limit:break
        allowed={(source_id,match.section) for source_id,match in chosen}
    else:
        allowed=None
    direct, nearest, checks = [], [], []
    for video_index, entry in enumerate(entries):
        frames, ranges = cache.load(entry.cache_key)
        if len(phrases) == 1 and candidate_limit is None:
            ranked = model.search(frames, ranges, phrases[0])
        else:
            ranked = ranked_sources[entry.source_id]
        if allowed is not None:
            ranked=[match for match in ranked if (entry.source_id,match.section) in allowed]
        nearest.extend(make_hits(entry, select_matches(ranked, candidate_limit or 3), plan.original, plan.canonical, "unconfirmed"))
        accepted = []
        evidence = {}
        for i, match in enumerate(sorted(ranked, key=lambda x: x.start)):
            for phrase in phrases:
                keep, answer, checked_match, span,view = check_source_interval(verifier,frames[match.section],phrase,match,entry,detail_provider) if verifier else (True,"Unchecked",match,None,{})
                checks.append({"source_id": entry.source_id, "source": entry.name,
                                 'section':int(match.section),'checker':checker,
                               "start": float(match.start), "end": float(match.end),
                               "description": phrase, "answer": answer, "type": "direct",
                               "accepted":bool(keep),"frame_span":span,
                                 'model_support':checked_match.support,
                                 **view,
                               "evidence_start":float(checked_match.start) if keep and verifier else None,
                               "evidence_end":float(checked_match.end) if keep and verifier else None})
                if keep:
                    accepted.append(checked_match)
                    evidence[match.section] = phrase
                    break
            if progress:
                progress((video_index + (i+1)/len(ranked))/len(entries), f"Checking {entry.name}")
        if not advisory:
            accepted=supported_intervals(accepted,verifier,len(ranges))
        mark_temporal_checks(checks,entry.source_id,'direct',accepted)
        occurrences = group_intervals(accepted) if verifier else select_matches(accepted, candidate_limit or 10)
        for occurrence in occurrences:
            direct.extend(make_hits(entry, [occurrence], plan.original, evidence[occurrence.section],
                                    "direct" if verifier else "unconfirmed"))
    related = []
    # Fallback is a library-wide decision, not a separate change of meaning per file.
    if verifier and not direct and allow_fallback and not advisory:
        alternatives = list(dict.fromkeys(([alternative.strip()] if alternative.strip() else []) + list(plan.related)))
        for description in alternatives:
            for video_index, entry in enumerate(entries):
                frames, ranges = cache.load(entry.cache_key)
                accepted = []
                from search_engine import Match
                for i, (video, interval) in enumerate(zip(frames, ranges)):
                    original=Match(0.0,float(interval[0]),float(interval[1]),i)
                    keep, answer, checked_match, span,view = check_source_interval(verifier,video,description,original,entry,detail_provider)
                    checks.append({"source_id": entry.source_id, "source": entry.name,
                                     'section':int(i),'checker':checker,
                                   "start": float(interval[0]), "end": float(interval[1]),
                                   "description": description, "answer": answer, "type": "related",
                                   "accepted":bool(keep),"frame_span":span,
                                     'model_support':checked_match.support,
                                     **view,
                                   "evidence_start":float(checked_match.start) if keep else None,
                                   "evidence_end":float(checked_match.end) if keep else None})
                    if keep:
                        accepted.append(checked_match)
                    if progress:
                        progress((video_index + (i+1)/len(ranges))/len(entries), f"Related check: {entry.name}")
                accepted=supported_intervals(accepted,verifier,len(ranges))
                mark_temporal_checks(checks,entry.source_id,'related',accepted)
                related.extend(make_hits(entry, group_intervals(accepted), plan.original, description, "related"))
            if related:
                break
    return {"query": plan.original, "canonical": plan.canonical, "phrases": phrases, "checked": verifier is not None,
            'retrieval_model':getattr(model,'model_id',MODEL_ID),'retrieval_revision':getattr(model,'revision',MODEL_REVISION),
            'advisory_check':bool(advisory and verifier),'candidate_limit':candidate_limit,
            'visual_checker':checker,
            "direct": sorted(direct, key=lambda x: (-x.score, x.source_name, x.start)),
            "related": sorted(related, key=lambda x: (x.source_name, x.start)),
            "nearest": sorted(nearest, key=lambda x: (-x.score, x.source_name, x.start)), "checks": checks}


def refine_hit(raw, suffix, entry, hit, verifier, progress=None, detail_provider=None):
    """Recheck overlapping two-second clips at one-second steps in source time."""
    if entry.source_id != hit.source_id or hashlib.sha256(raw).hexdigest() != entry.source_id:
        raise ValueError("This upload does not match the result's source video.")
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory) / ("source" + suffix)
        source.write_bytes(raw)
        frames, ranges = sample_video(source, length=2, start=max(0, hit.start-2),
                                      end=min(entry.duration, hit.end+2), stride=1)
    from search_engine import Match
    accepted = []
    for i, (video, interval) in enumerate(zip(frames, ranges)):
        keep, _, checked_match, _,_ = check_source_interval(verifier,video,hit.description,
            Match(hit.score,float(interval[0]),float(interval[1]),i),entry,detail_provider)
        if keep:
            accepted.append(checked_match)
        if progress:
            progress((i+1)/len(ranges), "Checking finer source intervals…")
    accepted=supported_intervals(accepted,verifier,len(ranges))
    return [replace(hit, start=m.start, end=m.end, refined=True) for m in group_intervals(accepted)]


def export_library_result(result):
    return json.dumps({"query": result["query"], "interpreted_query": result["canonical"],
                       "model": result.get('retrieval_model','legacy/unspecified'),
                       "revision": result.get('retrieval_revision','unspecified'),
                       "human_verified": False, "model_checked": result["checked"],
                       "visual_checker": result.get('visual_checker'),
                       'retrieval_models':result.get('retrieval_models'),
                       'advisory_check':result.get('advisory_check',False),
                       'candidate_limit':result.get('candidate_limit'),
                       'related_visual_checker':result.get('related_visual_checker'),
                       "search_descriptions": result.get('phrases',[]),
                       "direct": [asdict(hit) for hit in result["direct"]],
                       "related": [asdict(hit) for hit in result["related"]],
                       "similar": [asdict(hit) for hit in result.get('similar',[])],
                       "candidates": [asdict(hit) for hit in result.get('nearest',[])],
                       "similar_reference": result.get('similar_reference'),
                       "checks": result["checks"]}, indent=2)


def broaden_library(result, entries, cache, model, verifier, descriptions, progress=None, detail_provider=None,
                    candidate_limit=None,advisory=False):
    if verifier is None and not advisory:
        raise ValueError('Broader suggestions require visual checking.')
    descriptions = list(dict.fromkeys(p.strip() for p in descriptions if p.strip()))
    if not descriptions or len(descriptions) > 3:
        raise ValueError('Choose one to three related descriptions.')
    expanded = search_library(entries, cache, model, verifier, result['query'], progress=progress,
                              descriptions=descriptions, allow_fallback=False,detail_provider=detail_provider,
                              candidate_limit=candidate_limit,advisory=advisory)
    updated = dict(result)
    updated['related'] = [replace(hit, kind='related') for hit in expanded['nearest' if advisory else 'direct']]
    updated['related_visual_checker']=expanded.get('visual_checker')
    updated['checks'] = list(result['checks']) + [dict(row,type='related') for row in expanded['checks']]
    return updated
