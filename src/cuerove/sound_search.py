"""Local environmental-sound retrieval using one pinned compact CLAP checkpoint."""
from pathlib import Path
import os,subprocess,tempfile,threading
import numpy as np
from library import Hit
from search_engine import Match,select_matches,windows
from media_source import source_digest,source_file,MAX_REFERENCE_SECONDS

MODEL_ID='laion/clap-htsat-unfused'
REVISION='8fa0f1c6d0433df6e97c127f64b2a1d6c0dcda8a'


class SoundEncoder:
    model_id=MODEL_ID
    revision=REVISION
    def __init__(self):
        from transformers import ClapModel,ClapProcessor
        from model_paths import model_dir
        local=model_dir('sound-models')/'clap-htsat-unfused'
        source,options=(str(local),{'local_files_only':True}) if (local/'cueseek-provenance.json').exists() else (MODEL_ID,{'revision':REVISION})
        self.processor=ClapProcessor.from_pretrained(source,**options)
        self.model=ClapModel.from_pretrained(source,**options,use_safetensors=False,weights_only=True).eval()
        self.lock=threading.RLock()

    def encode(self,text=None,audio=None):
        import torch
        with self.lock,torch.inference_mode():
            if text is not None:
                if len(self.processor.tokenizer(text)['input_ids'])>77:raise ValueError('Use a shorter sound description.')
                inputs=self.processor(text=[text],return_tensors='pt',padding=True)
                output=self.model.get_text_features(**inputs)
            else:
                inputs=self.processor(audio=[audio],sampling_rate=48000,return_tensors='pt')
                output=self.model.get_audio_features(**inputs)
            output=getattr(output,'pooler_output',output)
            result=torch.nn.functional.normalize(output.float(),dim=-1).numpy()[0]
        if result.shape!=(512,) or not np.isfinite(result).all():raise RuntimeError('Invalid sound embedding.')
        return result


def index_path(root,source_id):
    if len(source_id)!=64 or any(c not in '0123456789abcdef' for c in source_id):raise ValueError('Invalid audio source identity.')
    return Path(root)/(source_id+'-'+REVISION+'-v1.npz')


def read_index(root,source_id):
    try:
        with np.load(index_path(root,source_id),allow_pickle=False) as data:
            vectors=data['vectors'];ranges=data['ranges']
        if vectors.ndim!=2 or vectors.shape[1]!=512 or ranges.shape!=(len(vectors),2) or not len(ranges):return None
        if not np.isfinite(vectors).all() or not np.isfinite(ranges).all() or not np.allclose(np.linalg.norm(vectors,axis=1),1,atol=1e-3):return None
        if np.any(ranges[:,0]<0) or np.any(ranges[:,1]<=ranges[:,0]) or np.any(ranges[:,1]>MAX_REFERENCE_SECONDS+.05):return None
        return vectors,ranges
    except (ValueError,OSError,KeyError,EOFError):return None


def prepare_sound(raw,suffix,source_id,duration,root,encoder,progress=None):
    if source_digest(raw)!=source_id:raise ValueError('Sound preparation does not match the source.')
    if not 0<duration<=MAX_REFERENCE_SECONDS+.05:raise ValueError('Sound preparation supports recordings up to sixty minutes.')
    cached=read_index(root,source_id)
    if cached is not None:return cached
    import imageio_ffmpeg
    with tempfile.TemporaryDirectory(prefix='cuerove-sound-') as folder,source_file(raw,suffix) as source:
        pcm=Path(folder)/'audio.pcm'
        process=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-nostdin','-copyts','-start_at_zero','-i',str(source),
            '-map','0:a:0','-t',str(duration),'-af','aresample=48000:async=1:first_pts=0','-ac','1','-f','f32le',str(pcm)],capture_output=True,timeout=600)
        if process.returncode:raise ValueError('This video has no readable audio track. Use Visual search for silent recordings.')
        if not pcm.exists() or not pcm.stat().st_size:raise ValueError('No audible sound was found in this recording.')
        samples=np.memmap(pcm,dtype='<f4',mode='r');ranges=np.asarray(list(windows(min(duration,len(samples)/48000),6,3)),dtype=np.float64)
        vectors=[];kept=[];audible=False
        try:
            for offset in range(0,len(samples),480000):
                portion=samples[offset:offset+480000]
                if not np.isfinite(portion).all():raise ValueError('Invalid audio samples.')
                audible=audible or bool(np.any(np.abs(portion)>1e-6))
            if not audible:raise ValueError('No audible sound was found in this recording.')
            for i,(start,end) in enumerate(ranges):
                segment=np.array(samples[int(start*48000):max(int(start*48000)+1,int(end*48000))])
                if not np.isfinite(segment).all():raise ValueError('Invalid audio samples.')
                if not np.any(np.abs(segment)>1e-6):
                    if progress:progress((i+1)/len(ranges))
                    continue
                audible=audible or bool(np.any(np.abs(segment)>1e-6))
                vectors.append(encoder.encode(audio=segment))
                kept.append((start,end))
                if progress:progress((i+1)/len(ranges))
        finally:samples._mmap.close()
        if not audible:raise ValueError('No audible sound was found in this recording.')
    ranges=np.asarray(kept,dtype=np.float64);vectors=np.asarray(vectors,dtype=np.float32);root=Path(root);root.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(dir=root,suffix='.npz');os.close(fd)
    try:np.savez_compressed(name,vectors=vectors,ranges=ranges);os.replace(name,index_path(root,source_id))
    finally:Path(name).unlink(missing_ok=True)
    return vectors,ranges


def search_sounds(entries,query,encoder,root,limit=12):
    if not query.strip():raise ValueError('Describe the sound you want to find.')
    vector=encoder.encode(text=query);hits=[]
    for entry in entries:
        cached=read_index(root,entry.source_id)
        if cached is None:continue
        vectors,ranges=cached
        ranked=[Match(float(score),float(a),float(b),i) for i,((a,b),score) in enumerate(zip(ranges,vectors@vector))]
        hits.extend(Hit(entry.source_id,entry.name,query,query,'sound',m.score,m.start,m.end) for m in select_matches(ranked,limit))
    return sorted(hits,key=lambda h:(-h.score,h.source_name,h.start))[:limit]
