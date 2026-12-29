"""Resumable first-run dependencies/models; progress is read by the Windows setup window."""
from pathlib import Path
import argparse,json,os,subprocess,sys,time


def cpu_runtime_requirements(requirements):
    """Use the application pins rather than an independent installer version."""
    selected={}
    for line in requirements.splitlines():
        line=line.strip()
        if not line or line.startswith('#') or '==' not in line:continue
        name,version=line.split('==',1)
        if name not in {'torch','torchvision'}:continue
        if name in selected or not version or any(c.isspace() for c in version):
            raise ValueError('Pin one exact version of torch and torchvision in requirements.txt.')
        selected[name]=line
    if set(selected)!={'torch','torchvision'}:
        raise ValueError('Pin one exact version of torch and torchvision in requirements.txt.')
    return [selected['torch'],selected['torchvision']]


def prepare_cpu_runtime(python,requirements,run,progress):
    pins=cpu_runtime_requirements(requirements)
    if environment_ready(python,'\n'.join(pins),cpu=True):return
    progress('running','Installing the CPU runtime. This first step may take several minutes…')
    run([python,'-m','pip','install','--no-cache-dir',*pins,'--index-url','https://download.pytorch.org/whl/cpu'])


def environment_ready(python,requirements,cpu=False):
    """Check pins and hash-pinned wheels without network access."""
    if not Path(python).is_file():return False
    pins=[];wheels=[]
    from urllib.parse import urlsplit,unquote
    import re
    for line in requirements.splitlines():
        line=line.strip()
        if not line or line.startswith('#'):continue
        if ' @ ' in line:
            name,url=line.split(' @ ',1)
            parts=urlsplit(url)
            match=re.fullmatch(r'sha256=([0-9a-f]{64})',parts.fragment)
            filename=unquote(parts.path.rsplit('/',1)[-1])
            fields=filename.split('-')
            if parts.scheme!='https' or not match or not filename.endswith('.whl') or len(fields)!=5:return False
            wheels.append([name,fields[1],url.split('#',1)[0],match.group(1)])
        elif '==' in line:pins.append(line.split('==',1))
        else:return False
    code="""import importlib.metadata as m,json,sys
pins,wheels=json.loads(sys.argv[1])
try:
    ok=all(m.version(n).split("+")[0]==v for n,v in pins)
    for name,version,url,digest in wheels:
        dist=m.distribution(name)
        origin=json.loads(dist.read_text("direct_url.json") or "{}")
        hashes=origin.get("archive_info",{}).get("hashes",{})
        ok=ok and dist.version==version and origin.get("url")==url and hashes.get("sha256")==digest
    ok=ok and (not int(sys.argv[2]) or m.version("torch").endswith("+cpu"))
except (m.PackageNotFoundError,ValueError,TypeError):
    ok=False
raise SystemExit(0 if ok else 1)
"""
    result=subprocess.run([str(python),'-I','-c',code,json.dumps([pins,wheels]),str(int(cpu))],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    return result.returncode==0


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');args=parser.parse_args()
    root=Path(__file__).parent;config_path=root/'first-run.json';state_path=root/'setup-state.json'
    lock=(root/'setup.lock').open('a+b')
    if os.name=='nt':
        import msvcrt
        if lock.tell()==0:lock.write(b'0');lock.flush()
        lock.seek(0)
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:raise RuntimeError('Another first-run setup is already working. Reopen its progress window.') from None
    config=json.loads(config_path.read_text());features=config['features'];started=time.time()
    def state(status,detail):
        temporary=root/'setup-state.tmp'
        temporary.write_text(json.dumps(dict(status=status,detail=detail,pid=os.getpid(),started=started)),encoding='utf-8');os.replace(temporary,state_path)
    def run(command):subprocess.run([str(value) for value in command],check=True,cwd=root,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if args.check:
        assert (root/'model-location.json').is_file() and (root/'requirements.txt').is_file()
        state('checked','Installation configuration is valid. Dependencies and models have not been installed.');return
    try:
        python=root/'.venv/Scripts/python.exe'
        state('running','Preparing the application runtime…')
        if not python.exists():run([sys.executable,'-m','venv',root/'.venv'])
        prepare_cpu_runtime(python,(root/'requirements.txt').read_text(),run,state)
        if not environment_ready(python,(root/'requirements.txt').read_text()):
            state('running','Installing application dependencies…')
            run([python,'-m','pip','install','--no-cache-dir','-r',root/'requirements.txt'])
        if 'speech' in features:
            state('running','Preparing speech recognition…');speech=root/'.speech-venv/Scripts/python.exe'
            if not speech.exists():run([sys.executable,'-m','venv',root/'.speech-venv'])
            if not environment_ready(speech,(root/'speech-requirements.txt').read_text()):run([speech,'-m','pip','install','--no-cache-dir','-r',root/'speech-requirements.txt'])
        if 'mcp' in features:
            state('running','Preparing the optional MCP connection…');mcp=root/'.mcp-venv/Scripts/python.exe'
            if not mcp.exists():run([sys.executable,'-m','venv',root/'.mcp-venv'])
            if not environment_ready(mcp,(root/'requirements-mcp.txt').read_text()):run([mcp,'-m','pip','install','--no-cache-dir','-r',root/'requirements-mcp.txt'])
        if 'ocr' in features:
            state('running','Preparing optional screen-text search…');ocr=root/'.ocr-venv/Scripts/python.exe'
            if not ocr.exists():run([sys.executable,'-m','venv',root/'.ocr-venv'])
            if not environment_ready(ocr,(root/'requirements-ocr.txt').read_text()):run([ocr,'-m','pip','install','--no-cache-dir','-r',root/'requirements-ocr.txt'])
            run([ocr,'-m','pip','check'])
        state('running','Checking and downloading selected models. Completed downloads are reused if setup is reopened…')
        run([python,root/'setup_models.py',','.join(features)])
        run([python,'-m','pip','check'])
        config['status']='ready';config_path.write_text(json.dumps(config,indent=2));state('ready','CueRove is ready to launch.')
    except Exception:
        state('error','Setup did not finish. Check your connection and free space, then choose Resume setup. Completed downloads are retained.');raise


if __name__=='__main__':main()
