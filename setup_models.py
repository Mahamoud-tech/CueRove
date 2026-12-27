"""Pinned, single-format model downloads into the chosen storage folder."""
import hashlib,json
from model_paths import model_dir

SPECS={
 'explore':('HuggingFaceTB/SmolVLM2-500M-Video-Instruct','4cde9d208e19519c36917aa170fffc7e381aa0ad','answer-models','smolvlm2-500m','model.safetensors'),
 'visual':('google/videoprism-lvt-base-f16r288','fb6de9f0eb7bc285be86bdca1cf7daa3e3ef51ff','retrieval-models','videoprism-base','model.safetensors'),
 'speech':('Systran/faster-whisper-large-v3','edaa852ec7e145841d8ffdb056a99866b5f0a478','speech-models','edaa852ec7e145841d8ffdb056a99866b5f0a478','model.bin'),
 'meaning':('sentence-transformers/all-MiniLM-L6-v2','1110a243fdf4706b3f48f1d95db1a4f5529b4d41','text-models','minilm-l6-v2','model.safetensors'),
 'sound':('laion/clap-htsat-unfused','8fa0f1c6d0433df6e97c127f64b2a1d6c0dcda8a','sound-models','clap-htsat-unfused','pytorch_model.bin')}


def install_models(features):
    from huggingface_hub import HfApi,hf_hub_download
    from fnmatch import fnmatch
    for feature in features:
        if feature not in SPECS:continue
        repo,revision,category,leaf,weight=SPECS[feature];root=model_dir(category)/leaf;root.mkdir(parents=True,exist_ok=True)
        info=HfApi().model_info(repo,revision=revision,files_metadata=True)
        allowed=[item for item in info.siblings if '/' not in item.rfilename and (item.rfilename==weight or any(fnmatch(item.rfilename,pattern) for pattern in ['*.json','vocab*','merges.txt','*.model','LICENSE*','NOTICE*']))]
        for item in allowed:
            filename=item.rfilename;target=root/filename;expected=getattr(item.lfs,'sha256',None) if item.lfs else None
            valid=target.is_file() and target.stat().st_size==item.size
            if valid and expected:
                with target.open('rb') as source:valid=hashlib.file_digest(source,'sha256').hexdigest()==expected
            if not valid:hf_hub_download(repo,filename,revision=revision,local_dir=root)
            if expected:
                with target.open('rb') as source:
                    if hashlib.file_digest(source,'sha256').hexdigest()!=expected:raise ValueError('A model download failed its checksum check.')
        provenance=root/'cueseek-provenance.json'
        if not provenance.exists():provenance.write_text(json.dumps(dict(model=repo,revision=revision,verified=True),indent=2))
    if 'faces' in features:
        from people_groups import FaceEncoder
        FaceEncoder(model_dir('face-models'))


if __name__=='__main__':
    import sys
    install_models(sys.argv[1].split(','))
