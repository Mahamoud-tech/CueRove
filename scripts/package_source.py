"""Create a flat, manifest-verified source package for the Windows installer."""
from pathlib import Path
import argparse
import hashlib
import json
import zipfile


def package(repository, output):
    repository=Path(repository).resolve()
    runtime=repository/'src/cuerove'
    entries={}
    for path in sorted(runtime.iterdir()):
        if path.is_file() and (path.suffix in {'.py','.ps1','.cs','.css'} or 'requirements' in path.name):
            entries[path.name]=path
    for name in ['assets/cuerove.ico','assets/cuerove.png','assets/cuerove-wordmark.png','.streamlit/config.toml']:
        entries[name]=runtime/name
    for name in ['README.md','LICENSE','NOTICES.md','SECURITY.md','CONTRIBUTING.md']:
        entries[name]=repository/name
    for folder in ['docs','licenses']:
        for path in sorted((repository/folder).rglob('*')):
            if path.is_file() and path.suffix.lower() in {'.md','.txt','.png','.jpg','.jpeg'}:
                entries[path.relative_to(repository).as_posix()]=path
    if not all(path.is_file() for path in entries.values()):
        raise ValueError('The source checkout is incomplete.')
    manifest=[]
    output=Path(output).resolve()
    if output in entries.values():raise ValueError('Choose an output outside the source files.')
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_DEFLATED) as archive:
        for name,path in sorted(entries.items()):
            value=path.read_bytes()
            if name=='README.md':
                value=value.replace(b'src/cuerove/assets/',b'assets/')
            manifest.append({'file':name,'bytes':len(value),'sha256':hashlib.sha256(value).hexdigest()})
            archive.writestr('cuerove/'+name,value)
        archive.writestr('cuerove/SOURCE-MANIFEST.json',json.dumps(manifest,indent=2)+'\n')
    return {'archive':str(output),'files':len(manifest)+1,'bytes':output.stat().st_size}


if __name__=='__main__':
    repository=Path(__file__).resolve().parents[1]
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=repository/'dist/CueRove-Source.zip')
    arguments=parser.parse_args()
    print(json.dumps(package(repository,arguments.output),indent=2))
