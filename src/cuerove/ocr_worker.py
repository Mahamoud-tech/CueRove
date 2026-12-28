"""Optional isolated OCR, bounded source-clock samples and persistent checkpoints."""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
from video_decode import decode_timestamps


def main():
    parser=argparse.ArgumentParser();parser.add_argument('source');parser.add_argument('identity');parser.add_argument('duration',type=float);parser.add_argument('output');args=parser.parse_args()
    if not 0<args.duration<=600:raise ValueError('Screen text currently supports recordings up to ten minutes.')
    with Path(args.source).open('rb') as source:
        if hashlib.file_digest(source,'sha256').hexdigest()!=args.identity:raise ValueError('The source changed.')
    from rapidocr import RapidOCR
    import rapidocr
    models=Path(rapidocr.__file__).parent/'models'
    names=['PP-OCRv6_det_small.onnx','PP-OCRv6_rec_small.onnx','ch_ppocr_mobile_v2.0_cls_mobile.onnx']
    if not all((models/name).is_file() for name in names):raise RuntimeError('Repair screen-text setup; local OCR weights are missing.')
    engine=RapidOCR(params={'Det.model_path':str(models/names[0]),'Rec.model_path':str(models/names[1]),'Cls.model_path':str(models/names[2]),'Global.log_level':'error','EngineConfig.onnxruntime.intra_op_num_threads':2,'EngineConfig.onnxruntime.inter_op_num_threads':1})
    path=Path(args.output);partial=path.with_suffix('.partial.json');rows=[];done=0
    if partial.exists():
        record=json.loads(partial.read_text())
        if record.get('source_id')==args.identity and record.get('version')==2:rows=record['rows'];done=record['done']
    import cv2
    cap=cv2.VideoCapture(args.source)
    width=cap.get(cv2.CAP_PROP_FRAME_WIDTH);height=cap.get(cv2.CAP_PROP_FRAME_HEIGHT);cap.release()
    times=np.arange(0,max(.001,args.duration-.1),1.).tolist()
    for offset in range(done,len(times),8):
        selected=times[offset:offset+8];frames=decode_timestamps(args.source,selected,framing='fit',edge=1024)
        for timestamp,frame in zip(selected,frames):
            # Remove fit padding before detection: square padding shrinks wide signs.
            h=round(1024*height/max(width,height));w=round(1024*width/max(width,height))
            y=(1024-h)//2;x=(1024-w)//2
            picture=frame[y:y+h,x:x+w,::-1].copy()
            output=engine(cv2.resize(picture,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC))
            texts=getattr(output,'txts',None);scores=getattr(output,'scores',None)
            if texts:
                for text,score in zip(texts,scores):
                    if float(score)>=.55:rows.append(dict(start=float(timestamp),end=min(args.duration,timestamp+1.),text=str(text),score=float(score)))
        data=dict(version=2,source_id=args.identity,done=offset+len(selected),rows=rows);temp=partial.with_suffix('.tmp');temp.write_text(json.dumps(data));temp.replace(partial)
    result=dict(source_id=args.identity,duration=args.duration,version=2,rows=rows,sampling_seconds=1,model='RapidOCR 3.10.1 / PP-OCRv6 small',note='Text recognized in frames sampled every second. Ranges are browsing windows, not exact text onset/offset.')
    temp=path.with_suffix('.tmp');temp.write_text(json.dumps(result,indent=2));temp.replace(path)


if __name__=='__main__':main()
