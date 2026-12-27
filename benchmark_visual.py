"""Optional real-model visual benchmark. Dataset media stays outside the source tree."""
import argparse
import hashlib
import json
from pathlib import Path
import time

from search_engine import sample_video
from verification import VisualVerifier,choose_checker_profile


def binary_summary(rows):
    return {
        'checks': len(rows),
        'true_positive': sum(bool(r['expected'] and r['accepted']) for r in rows),
        'false_negative': sum(bool(r['expected'] and not r['accepted']) for r in rows),
        'false_positive': sum(bool(not r['expected'] and r['accepted']) for r in rows),
        'true_negative': sum(bool(not r['expected'] and not r['accepted']) for r in rows),
    }


def run(manifest, media_root, output, split='held-out', device='cpu', profile='quality'):
    cases = json.loads(Path(manifest).read_text(encoding='utf-8'))
    root = Path(media_root).resolve()
    selected = [c for c in cases if split == 'all' or c['split'] == split]
    if not selected:
        raise ValueError('No videos selected for this split.')
    # Verify the complete selected collection before loading a model or recording results.
    for case in selected:
        source = (root/case['file']).resolve()
        source.relative_to(root)
        if hashlib.sha256(source.read_bytes()).hexdigest() != case['sha256']:
            raise ValueError('Source checksum mismatch: ' + case['id'])
    checkers={}
    started = time.perf_counter()
    rows = []
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    for case in selected:
        source = root/case['file']
        first, last = case['source_frames'][0]
        start, end = (first-1)/case['fps'], last/case['fps']
        frames, _ = sample_video(source, length=end-start, start=start, end=end)
        for query in case['queries']:
            routed=choose_checker_profile(query['text'],profile)
            if routed not in checkers:
                checkers[routed]=VisualVerifier(device,profile=routed)
            checker=checkers[routed]
            check_started=time.perf_counter()
            accepted, answer = checker.check(frames[0], query['text'])
            rows.append(dict(id=case['id'], action=case['action'], split=case['split'],
                start=start, end=end, query=query['text'], expected=query['expected'],
                accepted=accepted, answer=answer, type=query['type'],seconds=time.perf_counter()-check_started))
            rows[-1].update(checker_model=checker.model_id,checker_revision=checker.revision,checker_profile=routed)
        models={key:dict(model=value.model_id,revision=value.revision) for key,value in checkers.items()}
        report = dict(model=checker.model_id if len(models)==1 else 'automatic-quality',
            revision=checker.revision if len(models)==1 else None,models=models, device=device,profile=profile,
            videos=len({r['id'] for r in rows}), seconds=time.perf_counter()-started,
            summary=binary_summary(rows), cases=rows,
            scope='First published action interval in each selected source, inspected with eight full-frame samples. Project split only; model pretraining overlap is unknown. No general accuracy claim.')
        output.write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(case['id'], report['summary'], flush=True)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', default=str(Path(__file__).parent/'docs/action-benchmark-cases.json'))
    parser.add_argument('--media-root', required=True, help='Local dataset folder containing videos/. No media is downloaded.')
    parser.add_argument('--output', required=True)
    parser.add_argument('--split', choices=['development', 'held-out', 'final-held-out', 'all'], default='held-out')
    parser.add_argument('--device', choices=['cpu', 'cuda'], default='cpu')
    parser.add_argument('--profile', choices=['quality','fast'], default='quality')
    parser.add_argument('--cpu-threads', type=int, default=4)
    args = parser.parse_args()
    if args.cpu_threads < 1:
        parser.error('--cpu-threads must be positive.')
    import torch
    torch.set_num_threads(args.cpu_threads)
    run(args.manifest, args.media_root, args.output, args.split, args.device,args.profile)
