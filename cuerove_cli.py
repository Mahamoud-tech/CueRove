"""Small client for CueRove's opt-in local API. No models loaded in this process."""
from pathlib import Path
import argparse,json,urllib.request


def main():
    parser=argparse.ArgumentParser(description='CueRove local automation client')
    parser.add_argument('command',choices=['library','jobs','bookmarks','search','prepare','clip'])
    parser.add_argument('--query');parser.add_argument('--mode',default='visual',choices=['visual','speech','meaning','sound','combined'])
    parser.add_argument('--source',action='append',default=[]);parser.add_argument('--start',type=float);parser.add_argument('--end',type=float)
    parser.add_argument('--port',type=int,default=8510);args=parser.parse_args()
    token=(Path(__file__).parent/'data/api-token.txt').read_text().strip()
    data=None
    if args.command=='search':data=dict(query=args.query,mode=args.mode,source_ids=args.source)
    elif args.command=='prepare':data=dict(source_ids=args.source)
    elif args.command=='clip':
        if len(args.source)!=1:parser.error('Clip needs exactly one --source')
        data=dict(source_id=args.source[0],start=args.start,end=args.end)
    request=urllib.request.Request(f'http://127.0.0.1:{args.port}/'+args.command,data=json.dumps(data).encode() if data is not None else None,
                                   headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
    with urllib.request.urlopen(request,timeout=600) as response:print(json.dumps(json.load(response),indent=2))


if __name__=='__main__':main()
