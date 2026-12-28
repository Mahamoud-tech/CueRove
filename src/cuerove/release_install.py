"""User-scoped source installer. Owns listed application files, never original videos."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,zipfile,sys

FEATURES={'visual','speech','meaning','sound','faces','mcp','explore','ocr'}


def install(package,destination,model_home,features):
    destination=Path(destination).expanduser().resolve();model_home=Path(model_home).expanduser().resolve()
    marker=destination/'.cueseek-install.json'
    if destination==Path(destination.anchor) or len(destination.parts)<3:raise ValueError('Choose a dedicated CueRove application folder.')
    if model_home==destination or model_home.is_relative_to(destination):raise ValueError('Choose a model folder outside the application folder so it survives removal.')
    features=set(features)|{'visual'}
    if not features<=FEATURES:raise ValueError('Unknown installation features.')
    if destination.exists() and any(destination.iterdir()) and not marker.is_file():raise ValueError('The application folder is not empty and is not an existing CueRove installation.')
    if marker.exists() and json.loads(marker.read_text()).get('application') not in {'CueRove','CueSeek'}:raise ValueError('This folder does not belong to CueRove.')
    with zipfile.ZipFile(package) as archive:
        if sum(item.file_size for item in archive.infolist())>50_000_000:raise ValueError('The source package exceeds the installation budget.')
        package_root='cuerove' if 'cuerove/SOURCE-MANIFEST.json' in archive.namelist() else 'cueseek'
        manifest=json.loads(archive.read(package_root+'/SOURCE-MANIFEST.json'))
        expected={row['file']:row for row in manifest};expected['SOURCE-MANIFEST.json']=None
        contents={}
        for item in archive.infolist():
            name=PurePosixPath(item.filename)
            if item.is_dir():continue
            if not name.parts or name.parts[0]!=package_root:raise ValueError('Unexpected package root.')
            relative=PurePosixPath(*name.parts[1:])
            if '..' in relative.parts or relative.is_absolute() or ':' in str(relative) or '\\' in str(relative):raise ValueError('Unsafe package path.')
            if any(part in {'data','.venv','.speech-venv','.mcp-venv','.ocr-venv','.python','.git','work'} for part in relative.parts):raise ValueError('Private/runtime files cannot be installed from the source package.')
            if str(relative) not in expected:raise ValueError('An application file is missing from the source manifest.')
            value=archive.read(item);record=expected[str(relative)]
            if record and (len(value)!=record['bytes'] or hashlib.sha256(value).hexdigest()!=record['sha256']):raise ValueError('The source package did not pass its integrity check.')
            contents[str(relative)]=value
        if set(contents)!=set(expected):raise ValueError('Incomplete application package.')
    destination.mkdir(parents=True,exist_ok=True);model_home.mkdir(parents=True,exist_ok=True)
    for relative,value in contents.items():
        target=destination/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(value)
    (destination/'model-location.json').write_text(json.dumps({'model_home':str(model_home)},indent=2))
    (destination/'first-run.json').write_text(json.dumps(dict(features=sorted(features),status='pending',model_home=str(model_home),python_executable=getattr(sys,'_base_executable',sys.executable)),indent=2))
    marker.write_text(json.dumps(dict(application='CueRove',version='0.2.0-preview.3',owned_files=sorted(contents),model_home=str(model_home)),indent=2))
    return dict(application=str(destination),model_home=str(model_home),features=sorted(features),files=len(contents))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--package',required=True,type=Path);parser.add_argument('--destination',required=True,type=Path);parser.add_argument('--model-home',required=True,type=Path);parser.add_argument('--features',default='visual,speech,meaning,sound,faces')
    args=parser.parse_args();print(json.dumps(install(args.package,args.destination,args.model_home,args.features.split(','))))


if __name__=='__main__':main()
