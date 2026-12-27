"""Pinned Qwen video/text embeddings using native Transformers implementations."""
from pathlib import Path
import threading
import numpy as np
from model_runtime import active_model, register_model

MODEL_ID = 'Qwen/Qwen3-VL-Embedding-2B'
MODEL_REVISION = '9f2f7e710d6d81056aa5c0a4f04764fec6bb7bda'
EMBEDDING_VERSION = 1
INSTRUCTION = "Represent the user's input."


def last_token_pool(hidden, mask):
    """Pool the final non-padding token, as specified by the publisher."""
    import torch
    indices = mask.shape[1] - mask.flip(1).argmax(1) - 1
    vectors = hidden[torch.arange(hidden.shape[0], device=hidden.device), indices]
    return torch.nn.functional.normalize(vectors.float(), dim=-1)


class QwenEmbeddings:
    model_id=MODEL_ID
    revision=MODEL_REVISION
    embedding_version=EMBEDDING_VERSION
    def __init__(self, device):
        import torch
        from transformers import AutoProcessor, Qwen3VLModel
        if device not in {'cpu', 'cuda'} or device == 'cuda' and not torch.cuda.is_available():
            raise ValueError('Choose an available CPU or CUDA device.')
        self.device = device
        self.lock = threading.RLock()
        local = Path(__file__).parent / 'data/retrieval-models/qwen3-vl-embedding-2b'
        if (local / 'cueseek-provenance.json').exists():
            import json
            info = json.loads((local / 'cueseek-provenance.json').read_text())
            if info.get('revision') != MODEL_REVISION or not info.get('verified'):
                raise ValueError('The local search model has the wrong revision.')
            location, options = str(local), {'local_files_only': True}
        else:
            location, options = MODEL_ID, {'revision': MODEL_REVISION}
        self.processor = AutoProcessor.from_pretrained(location, **options, padding_side='right')
        self.model = Qwen3VLModel.from_pretrained(
            location, **options, dtype=torch.bfloat16, attn_implementation='sdpa',
            use_safetensors=True,
        ).eval()
        self.dimension = self.model.config.text_config.hidden_size
        register_model(self)

    def _encode(self, content, video=None, duration=1.):
        import torch
        conversation = [
            {'role': 'system', 'content': [{'type': 'text', 'text': INSTRUCTION}]},
            {'role': 'user', 'content': content},
        ]
        prompt = self.processor.apply_chat_template(conversation, tokenize=False, add_generation_prompt=True)
        options = {}
        if video is not None:
            from transformers.video_utils import VideoMetadata
            options = dict(videos=[video], do_sample_frames=False,
                video_metadata=[VideoMetadata(total_num_frames=len(video),
                    fps=(len(video)-1)/max(float(duration), .001), frames_indices=list(range(len(video))))],
                videos_kwargs={'size': {'shortest_edge': 128*128, 'longest_edge': 256*256},
                               'cap_pixels_per_frame': True})
        inputs = self.processor(text=[prompt], return_tensors='pt', padding=True, **options)
        if inputs['input_ids'].shape[1] > 4096:
            raise ValueError('This search description or video section is too long.')
        with self.lock, active_model(self), torch.inference_mode():
            inputs = {key: value.to(self.device) for key, value in inputs.items()}
            output = self.model(**inputs, use_cache=False)
            vectors = last_token_pool(output.last_hidden_state, inputs['attention_mask'])
            result = vectors[0].cpu().numpy()
        if result.shape != (self.dimension,) or not np.isfinite(result).all():
            raise RuntimeError('The search model returned an invalid embedding.')
        return result

    def text_vectors(self, queries):
        return np.stack([self._encode([{'type': 'text', 'text': query}]) for query in queries])

    def video_vectors(self, frames, ranges=None, progress=None):
        vectors = []
        for index, video in enumerate(frames):
            duration = float(ranges[index, 1]-ranges[index, 0]) if ranges is not None else 1.
            video = np.asarray(video)
            if video.dtype != np.uint8 or video.ndim != 4 or video.shape[-1] != 3 or not 2 <= len(video) <= 16:
                raise ValueError('Expected two to sixteen ordered RGB source frames.')
            vectors.append(self._encode([{'type': 'video'}], video=video, duration=duration))
            if progress:
                progress((index+1)/len(frames))
        return np.asarray(vectors, dtype=np.float32)
