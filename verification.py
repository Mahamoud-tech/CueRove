"""Independent visual check of candidate intervals using a small local VLM."""
import threading
import re
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from query_language import facial_detail_query
from model_runtime import active_model,register_model

MODEL_ID = "HuggingFaceTB/SmolVLM2-2.2B-Instruct"
MODEL_REVISION = "be92141c8d0ceb98596a923c308ac2bbb4a7c466"
FAST_MODEL_ID = "HuggingFaceTB/SmolVLM2-500M-Video-Instruct"
FAST_MODEL_REVISION = "4cde9d208e19519c36917aa170fffc7e381aa0ad"
QUALITY_MIN_SUPPORT = .7
CONTEXT_MIN_SUPPORT = .6
ISOLATED_MIN_SUPPORT = .9
MOTION_MIN_SUPPORT = {'waving':.55}


def motion_family(query):
    prefix=r'(?:(?:(?:a |the )?person|someone)\s+)?'
    if re.fullmatch(prefix+r'wav(?:e|es|ing)(?:\s+(?:their\s+)?(?:arms?|hands?))?',query.strip(),re.I):
        return 'waving'
    return None


def choose_checker_profile(descriptions, preference='quality'):
    if preference=='fast':
        return 'fast'
    phrases=[descriptions] if isinstance(descriptions,str) else list(descriptions)
    if phrases and all(facial_detail_query(text) for text in phrases):
        return 'face'
    return 'motion' if phrases and all(motion_family(text) for text in phrases) else 'quality'


def answer_token_ids(tokenizer):
    groups=[]
    for variants in [('Yes',' Yes','yes',' yes'),('No',' No','no',' no')]:
        choices=[tokenizer.encode(text,add_special_tokens=False) for text in variants]
        groups.append(sorted({tokens[0] for tokens in choices if len(tokens)==1}))
    if not all(groups) or set(groups[0]) & set(groups[1]):
        raise ValueError('The checker tokenizer has no distinct Yes/No tokens.')
    return groups


def answer_support(logits, groups):
    """A binary token preference, not a calibrated probability of correctness."""
    import torch
    pair=torch.stack([torch.logsumexp(logits[ids].float(),dim=0) for ids in groups])
    if not torch.isfinite(pair).all():
        raise ValueError('The checker returned invalid answer scores.')
    return float(torch.softmax(pair,dim=0)[0].cpu())


def model_location(profile):
    if profile in {'fast','motion','face'}:
        return FAST_MODEL_ID, FAST_MODEL_REVISION
    if profile != 'quality':
        raise ValueError('Choose Quality or Fast action checking.')
    registry = Path(__file__).parent/'data/visual-models/quality-location.json'
    if registry.exists():
        metadata=json.loads(registry.read_text(encoding='utf-8'))
        path=Path(metadata['path'])
        if (metadata.get('model_id')!=MODEL_ID or metadata.get('revision')!=MODEL_REVISION
                or not (path/'config.json').is_file()
                or not (path/'model.safetensors.index.json').is_file()):
            raise ValueError('The configured Quality checkpoint is incomplete or has the wrong revision.')
        return str(path), None
    return MODEL_ID, MODEL_REVISION


def affirmative_answer(answer):
    """Unexpected or qualified output is not affirmative visual evidence."""
    return re.fullmatch(r'\s*yes[.!]?\s*',answer,re.I) is not None


def scene_views(frames):
    """Additional ordered views within strong sampled color discontinuities."""
    histograms=[]
    for frame in frames:
        hsv=cv2.cvtColor(frame,cv2.COLOR_RGB2HSV)
        hist=cv2.calcHist([hsv],[0,1],None,[16,16],[0,180,0,256])
        hist/=max(float(hist.sum()),1.)
        histograms.append(hist)
    distances=[cv2.compareHist(a,b,cv2.HISTCMP_BHATTACHARYYA) for a,b in zip(histograms,histograms[1:])]
    threshold=max(.35,4*float(np.median(distances)))
    cuts=[i+1 for i,distance in enumerate(distances) if distance>threshold]
    if not cuts:return []
    boundaries=[0]+cuts+[len(frames)]
    return [(start,(start+end-1)//2,end-1) for start,end in zip(boundaries,boundaries[1:]) if end-start>=3]


class VisualVerifier:
    def __init__(self, device="cpu", profile='quality'):
        import torch
        if device not in {"cpu", "cuda"}:
            raise ValueError("Unsupported processing device.")
        if device == "cuda" and not torch.cuda.is_available():
            raise ValueError("CUDA is unavailable. Choose CPU.")
        if profile not in {'quality','fast','motion','face'}:
            raise ValueError('Choose Quality or Fast action checking.')
        import os
        if os.environ.get('CUESEEK_ENABLE_LEGACY_CHECKER')!='1':
            raise RuntimeError('The legacy visual checker is retired. Normal CueRove search does not require it.')
        self.device = device
        self.profile = profile
        location,revision=model_location(profile)
        self.model_id = MODEL_ID if profile=='quality' else FAST_MODEL_ID
        self.revision = MODEL_REVISION if profile=='quality' else FAST_MODEL_REVISION
        self.dtype = torch.bfloat16 if profile=='quality' or (profile=='face' and device=='cuda') else torch.float32
        source = {'revision':revision} if revision else {'local_files_only':True}
        from transformers import AutoProcessor, AutoModelForImageTextToText
        self.processor = AutoProcessor.from_pretrained(location, **source)
        if profile in {'quality','motion','face'}:
            self.answer_ids=answer_token_ids(self.processor.tokenizer)
        # These inputs are already small crops. Default 2048px tiling wastes CPU
        # and adds no detail; one 512px view per frame keeps checks bounded.
        self.processor.image_processor.do_image_splitting = False
        self.processor.image_processor.size = {"longest_edge": 384 if profile=='quality' else 512}
        self.model = AutoModelForImageTextToText.from_pretrained(
            location, **source, dtype=self.dtype, use_safetensors=True, attn_implementation="sdpa"
        ).eval()
        register_model(self)
        self.lock = threading.Lock()

    def _check_view(self, frames, query, indices, return_support=False):
        import torch
        if getattr(self,'profile','fast')=='motion' and motion_family(query) is None:
            raise ValueError('This description needs the general Quality checker.')
        if getattr(self,'profile','fast')=='face' and not facial_detail_query(query):
            raise ValueError('This description needs the general Quality checker.')
        images = [Image.fromarray(frames[i]) for i in indices]
        content = [{"type": "image"} for _ in images]
        content.append({"type": "text", "text": (
            f"These are {'three' if len(images)==3 else len(images)} ordered frames from one video interval. "
            f"Is the following action clearly visible: {query}? "
            "Answer only Yes or No. Say No if the action is absent or unclear."
        )})
        prompt = self.processor.apply_chat_template(
            [{"role": "user", "content": content}], add_generation_prompt=True
        )
        inputs = self.processor(text=prompt, images=images, return_tensors="pt")
        profile=getattr(self,'profile','fast')
        quality = profile in {'quality','motion','face'}
        with self.lock, active_model(self), torch.inference_mode():
            inputs = {key: value.to(device=self.device,dtype=self.dtype)
                      if profile!='fast' and value.is_floating_point() else value.to(self.device)
                      for key, value in inputs.items()}
            generation = {'use_cache':True,'return_dict_in_generate':True,'output_scores':True} if quality else {}
            output = self.model.generate(**inputs, **generation, max_new_tokens=4, do_sample=False)
        sequences=output.sequences if quality else output
        support=answer_support(output.scores[0][0],self.answer_ids) if quality else None
        answer = self.processor.batch_decode(sequences[:, inputs["input_ids"].shape[1]:], skip_special_tokens=True)[0].strip()
        minimum=MOTION_MIN_SUPPORT[motion_family(query)] if profile=='motion' else CONTEXT_MIN_SUPPORT
        accepted=affirmative_answer(answer) and (support is None or support>=minimum)
        if affirmative_answer(answer) and not accepted:
            answer+=f' [weak Yes/No preference: {support:.3f}]'
        return (accepted,answer,support) if return_support else (accepted,answer)

    def check(self,frames,query):
        evidence=self.check_with_evidence(frames,query)
        support=evidence.get('support')
        profile=getattr(self,'profile','fast')
        minimum=(MOTION_MIN_SUPPORT[motion_family(query)] if profile=='motion' else
                 CONTEXT_MIN_SUPPORT if profile=='face' else QUALITY_MIN_SUPPORT)
        keep=evidence['accepted'] and (support is None or support>=minimum)
        return keep,evidence['answer']

    def check_with_evidence(self,frames,query):
        """Retain which sampled span passed; a shot retry does not check the whole clip."""
        if getattr(self,'profile','fast')=='quality':
            indices=tuple(np.linspace(0,len(frames)-1,min(8,len(frames))).round().astype(int))
            accepted,answer,support=self._check_view(frames,query,indices,return_support=True)
            return dict(accepted=accepted,answer=answer,support=support,
                        frame_span=(0,len(frames)-1) if accepted else None)
        if getattr(self,'profile','fast')=='motion':
            accepted,answer,support=self._check_view(frames,query,(0,(len(frames)-1)//2,len(frames)-1),return_support=True)
            return dict(accepted=accepted,answer=answer,support=support,
                        frame_span=(0,len(frames)-1) if accepted else None)
        if getattr(self,'profile','fast')=='face':
            indices=(0,(len(frames)-1)//2,len(frames)-1)
            accepted,answer,support=self._check_view(frames,query,indices,return_support=True)
            return dict(accepted=accepted,answer=answer,support=support,
                        frame_span=(0,len(frames)-1) if accepted else None)
        accepted,answer=self._check_view(frames,query,(0,(len(frames)-1)//2,len(frames)-1))
        if accepted:
            return dict(accepted=True,answer=answer,frame_span=(0,len(frames)-1))
        for indices in scene_views(frames):
            accepted,scene_answer=self._check_view(frames,query,indices)
            if accepted:
                return dict(accepted=True,answer=scene_answer+' [within-scene samples '+','.join(map(str,indices))+']',
                    frame_span=(indices[0],indices[-1]))
        return dict(accepted=False,answer=answer,frame_span=None)
