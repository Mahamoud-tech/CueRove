"""Start the local server with persistent file logs and no terminal window."""
from pathlib import Path
import json,subprocess,sys

if __name__=='__main__':
    root=Path(__file__).resolve().parent;port=int(sys.argv[1])
    if not 8501<=port<=8520:raise ValueError('Invalid local application port.')
    runtime=root/'.runtime';runtime.mkdir(exist_ok=True)
    with (runtime/'server.log').open('ab') as output,(runtime/'server-errors.log').open('ab') as errors:
        child=subprocess.Popen([sys.executable,'-m','streamlit','run',str(root/'app.py'),'--server.address','127.0.0.1','--server.port',str(port),'--browser.gatherUsageStats','false','--server.headless','true'],cwd=root,stdin=subprocess.DEVNULL,stdout=output,stderr=errors,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    print(json.dumps(dict(pid=child.pid)),flush=True)
