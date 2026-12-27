"""Small, local English transcript embeddings; ranked suggestions, not literal matches."""
from pathlib import Path
import hashlib,json,os,tempfile,threading
import numpy as np
from library import Hit
from search_engine import Match,select_matches

MODEL_ID='sentence-transformers/all-MiniLM-L6-v2'
REVISION='1110a243fdf4706b3f48f1d95db1a4f5529b4d41'


class TextEncoder:
    model_id=MODEL_ID
    revision=REVISION
    def __init__(self):
        from transformers import AutoModel,AutoTokenizer
        from model_paths import model_dir
        local=model_dir('text-models')/'minilm-l6-v2'
        source,options=(str(local),{'local_files_only':True}) if (local/'cueseek-provenance.json').exists() else (MODEL_ID,{'revision':REVISION})
        self.tokenizer=AutoTokenizer.from_pretrained(source,**options)
        self.model=AutoModel.from_pretrained(source,**options,use_safetensors=True).eval()
        self.lock=threading.RLock()

    def encode(self,texts,query=False):
        import torch
        if query and any(len(self.tokenizer(t)['input_ids'])>256 for t in texts):
            raise ValueError('Shorten this description for meaning search.')
        rows=[]
        with self.lock,torch.inference_mode():
            for offset in range(0,len(texts),16):
                inputs=self.tokenizer(list(texts[offset:offset+16]),padding=True,truncation=True,max_length=256,return_tensors='pt')
                output=self.model(**inputs).last_hidden_state
                mask=inputs['attention_mask'].unsqueeze(-1).to(output.dtype)
                vectors=(output*mask).sum(1)/mask.sum(1).clamp(min=1)
                rows.extend(torch.nn.functional.normalize(vectors.float(),dim=1).numpy())
        result=np.asarray(rows,dtype=np.float32)
        if result.shape!=(len(texts),384) or not np.isfinite(result).all():raise RuntimeError('Invalid transcript embeddings.')
        return result


def transcript_windows(record):
    segments=record.get('segments',[]);rows=[]
    for index,segment in enumerate(segments):
        if not segment['text'].strip():continue
        rows.append((float(segment['start']),float(segment['end']),segment['text'].strip()))
        if index+1<len(segments):
            following=segments[index+1]
            if 0<=following['start']-segment['end']<=2 and following['end']-segment['start']<=30:
                rows.append((float(segment['start']),float(following['end']),segment['text'].strip()+' '+following['text'].strip()))
    return rows


def meaning_search(entries,records,query,encoder,root,limit=12):
    query=query.strip()
    if not query:raise ValueError('Describe the speech you want to find.')
    query_vector=encoder.encode([query],query=True)[0]
    root=Path(root);root.mkdir(parents=True,exist_ok=True);hits=[]
    for entry in entries:
        record=records.get(entry.source_id,{})
        if record.get('language') not in (None,'en'):continue
        rows=transcript_windows(record)
        if not rows:continue
        signature=hashlib.sha256(json.dumps([entry.source_id,REVISION,rows],ensure_ascii=False).encode()).hexdigest()
        path=root/(signature+'.npy');vectors=None
        if path.exists():
            try:
                cached=np.load(path,allow_pickle=False)
                if cached.shape==(len(rows),384) and np.isfinite(cached).all() and np.allclose(np.linalg.norm(cached,axis=1),1,atol=1e-3):vectors=cached
            except (ValueError,OSError,EOFError):pass
        if vectors is None:
            vectors=encoder.encode([row[2] for row in rows])
            fd,name=tempfile.mkstemp(dir=root,suffix='.npy');os.close(fd)
            try:np.save(name,vectors,allow_pickle=False);os.replace(name,path)
            finally:Path(name).unlink(missing_ok=True)
        ranked=[Match(float(score),rows[i][0],rows[i][1],i) for i,score in enumerate(vectors@query_vector)]
        hits.extend(Hit(entry.source_id,entry.name,query,rows[m.section][2],'semantic_speech',m.score,m.start,m.end)
                    for m in select_matches(ranked,limit))
    return sorted(hits,key=lambda h:(-h.score,h.source_name,h.start))[:limit]


def combine_rankings(visual,speech,query,limit=12):
    """Fuse ranks across different score scales, keeping evidence labels distinct."""
    rows=[];used=set()
    for rank,hit in enumerate(visual):
        candidates=[(i,other) for i,other in enumerate(speech) if other.source_id==hit.source_id and min(hit.end,other.end)>max(hit.start,other.start)]
        if candidates:
            i,other=min(candidates,key=lambda pair:pair[0]);used.add(i)
            rows.append(Hit(hit.source_id,hit.source_name,query,'Visual suggestion; transcript: '+other.description,'combined',1/(61+rank)+1/(61+i),
                            max(hit.start,other.start),min(hit.end,other.end)))
        else:rows.append(Hit(hit.source_id,hit.source_name,query,hit.description,'unconfirmed',1/(61+rank),hit.start,hit.end))
    rows.extend(Hit(h.source_id,h.source_name,query,h.description,h.kind,1/(61+i),h.start,h.end) for i,h in enumerate(speech) if i not in used)
    return sorted(rows,key=lambda h:(-h.score,h.source_name,h.start))[:limit]
