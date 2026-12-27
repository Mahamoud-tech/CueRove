"""First-run model storage choice; source checkouts retain their existing paths."""
from pathlib import Path
import json,os

ROOT=Path(__file__).parent


def model_home():
    override=os.environ.get('CUEROVE_MODEL_HOME') or os.environ.get('CUESEEK_MODEL_HOME')
    if override:return Path(override).expanduser().resolve()
    config=ROOT/'model-location.json'
    if config.exists():
        value=json.loads(config.read_text(encoding='utf-8')).get('model_home')
        if not isinstance(value,str) or not value.strip():raise ValueError('Choose a valid model storage folder in first-run setup.')
        return Path(value).expanduser().resolve()
    return ROOT/'data'


def model_dir(name):
    if name not in {'retrieval-models','speech-models','text-models','sound-models','face-models','answer-models'}:raise ValueError('Unknown model category.')
    choices=ROOT/'first-run.json'
    if choices.exists():
        feature={'retrieval-models':'visual','speech-models':'speech','text-models':'meaning','sound-models':'sound','face-models':'faces','answer-models':'explore'}[name]
        if feature not in json.loads(choices.read_text(encoding='utf-8'))['features']:raise RuntimeError('This feature is not installed. Open first-run setup to add it.')
    return model_home()/name
