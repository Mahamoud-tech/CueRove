"""Native, pinned VideoPrism video/text retrieval; no conversational verifier."""
import threading
import numpy as np
from model_runtime import active_model,register_model

MODEL_ID='google/videoprism-lvt-base-f16r288'
MODEL_REVISION='fb6de9f0eb7bc285be86bdca1cf7daa3e3ef51ff'
EMBEDDING_VERSION=1


class VideoPrismEmbeddings:
    model_id=MODEL_ID
    revision=MODEL_REVISION
    embedding_version=EMBEDDING_VERSION

    def __init__(self,device):
        import torch
        from transformers import VideoPrismClipModel,VideoPrismProcessor
        if device not in {'cpu','cuda'} or device=='cuda' and not torch.cuda.is_available():
            raise ValueError('Choose an available CPU or CUDA device.')
        self.device=device
        self.lock=threading.RLock()
        from model_paths import model_dir
        local=model_dir('retrieval-models')/'videoprism-base'
        if (local/'cueseek-provenance.json').exists():
            import json
            info=json.loads((local/'cueseek-provenance.json').read_text())
            if info.get('revision')!=MODEL_REVISION or not info.get('verified'):
                raise ValueError('The local VideoPrism checkpoint has the wrong revision.')
            location,options=str(local),{'local_files_only':True}
        else:
            location,options=MODEL_ID,{'revision':MODEL_REVISION}
        self.processor=VideoPrismProcessor.from_pretrained(location,**options)
        self.model=VideoPrismClipModel.from_pretrained(location,**options,use_safetensors=True,
            dtype=torch.float32,attn_implementation='eager').eval()
        self.dimension=self.model.config.text_config.hidden_size
        register_model(self)

    def _encode(self,**kwargs):
        import torch
        with self.lock,active_model(self),torch.inference_mode():
            inputs=self.processor(return_tensors='pt',**kwargs)
            inputs={key:value.to(self.device) for key,value in inputs.items()}
            output=(self.model.get_video_features(**inputs) if 'videos' in kwargs
                    else self.model.get_text_features(**inputs))
            vectors=getattr(output,'pooler_output',output)
            vectors=torch.nn.functional.normalize(vectors.flatten(start_dim=1).float(),dim=-1)
            result=vectors.cpu().numpy()
        if result.ndim!=2 or result.shape[1]!=self.dimension or not np.isfinite(result).all():
            raise RuntimeError('VideoPrism returned an invalid embedding.')
        return result

    def text_vectors(self,queries):
        from query_language import visual_model_text
        queries=[visual_model_text(query) for query in queries]
        # Explicit failure instead of silently dropping an object's/negation's tokens.
        for query in queries:
            if len(self.processor.tokenizer(query,add_special_tokens=True)['input_ids'])>64:
                raise ValueError('This description is too long for visual search. Shorten it to the main action and objects.')
        return self._encode(text=list(queries),padding='max_length',max_length=64,truncation=False)

    def video_vectors(self,frames,ranges=None,progress=None):
        vectors=[]
        for index,video in enumerate(frames):
            video=np.asarray(video)
            if video.dtype!=np.uint8 or video.ndim!=4 or video.shape[-1]!=3 or not 2<=len(video)<=32:
                raise ValueError('Expected ordered RGB source frames.')
            # Older cached 8-frame samples are resampled only for compatibility;
            # the current sampler supplies 16 genuinely observed source frames.
            indices=np.linspace(0,len(video)-1,16).round().astype(int)
            vectors.append(self._encode(videos=[video[indices]],do_sample_frames=False)[0])
            if progress:progress((index+1)/len(frames))
        return np.asarray(vectors,dtype=np.float32)
