"""Build a pinned, redistributable Windows Python runtime from the PSF NuGet package."""
from pathlib import Path,PurePosixPath
import argparse,base64,hashlib,json,urllib.request,zipfile

VERSION='3.13.17'
URL=f'https://api.nuget.org/v3-flatcontainer/python/{VERSION}/python.{VERSION}.nupkg'
PACKAGE_SHA512='DmZ5KLtPGVc8bNiPZRM7LgeyQ6XHFvM1tWqma7nsb4IyglbSLDop4joCdqxcam14YhH+q1JIkK0eVmKRlsaynA=='


def build(output,package=None):
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    raw=Path(package).read_bytes() if package else urllib.request.urlopen(URL,timeout=120).read()
    if base64.b64encode(hashlib.sha512(raw).digest()).decode()!=PACKAGE_SHA512:raise ValueError('The pinned Python package checksum did not match.')
    import io
    with zipfile.ZipFile(io.BytesIO(raw)) as source,zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as target:
        for entry in source.infolist():
            if entry.is_dir() or not entry.filename.startswith('tools/'):continue
            name=PurePosixPath(entry.filename).relative_to('tools')
            if '..' in name.parts or name.is_absolute() or ':' in str(name) or '\\' in str(name):raise ValueError('Unsafe Python package member.')
            target.writestr(str(name),source.read(entry))
        target.writestr('cueseek-runtime.json',json.dumps(dict(version=VERSION,source=URL,package_sha512=PACKAGE_SHA512)))
    result=dict(version=VERSION,architecture='Windows x64',sha256=hashlib.sha256(output.read_bytes()).hexdigest(),bytes=output.stat().st_size,source=URL)
    output.with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=Path(__file__).parent.parent/'runtime/CueRove-Python.zip');parser.add_argument('--package',type=Path)
    args=parser.parse_args();print(json.dumps(build(args.output,args.package)))
