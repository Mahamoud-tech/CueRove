"""Keep setup running with file logs when its progress window is closed."""
from pathlib import Path
import json,subprocess,sys

if __name__=='__main__':
    root=Path(__file__).resolve().parent
    with (root/'setup.log').open('ab') as output,(root/'setup-errors.log').open('ab') as errors:
        child=subprocess.Popen([sys.executable,str(root/'setup_worker.py')],cwd=root,stdin=subprocess.DEVNULL,stdout=output,stderr=errors,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    print(json.dumps(dict(pid=child.pid)),flush=True)
