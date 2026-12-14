"""Phase 5: preserve the OpenCV camera viewer, move inference off the GUI thread."""
from __future__ import annotations
import argparse
from dataclasses import asdict
import json
import logging
from pathlib import Path
import time
import cv2
import yaml
from camera_sources import add_source_args, open_source
from realtime_detection import Detector, InferenceWorker

ROOT=Path(__file__).resolve().parents[1]
LOGGER=logging.getLogger('yolo_camera')


def draw(frame,result):
    output=frame.copy()
    for d in result.detections:
        x1,y1,x2,y2=map(round,d.xyxy);cx,cy=d.center_xy
        cv2.rectangle(output,(x1,y1),(x2,y2),(0,255,0),2)
        cv2.circle(output,(round(cx),round(cy)),4,(0,255,255),-1)
        cv2.putText(output,f'{d.name} {d.confidence:.2f} ({cx:.1f}, {cy:.1f})',(x1,max(20,y1-8)),cv2.FONT_HERSHEY_SIMPLEX,.55,(0,255,0),2)
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,default=ROOT/'configs/camera.yaml')
    parser.add_argument('--detection-config',type=Path,default=ROOT/'configs/detection.yaml')
    parser.add_argument('--weights',type=Path)
    parser.add_argument('--confidence',type=float)
    parser.add_argument('--imgsz',type=int)
    parser.add_argument('--device')
    parser.add_argument('--camera-index',type=int)
    parser.add_argument('--max-camera-index',type=int,default=9)
    parser.add_argument('--backend',choices=['any','dshow','msmf'])
    parser.add_argument('--no-flip',action='store_true')
    parser.add_argument('--image',type=Path,help='Single-image checkpoint test, no camera')
    parser.add_argument('--output',type=Path,default=ROOT/'outputs/phase5')
    add_source_args(parser)
    args=parser.parse_args()
    logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
    camera=worker=None
    try:
        config=yaml.safe_load(args.config.read_text(encoding='utf-8-sig'))
        settings=yaml.safe_load(args.detection_config.read_text(encoding='utf-8-sig'))
        weights=args.weights or ROOT/settings['weights']
        confidence=args.confidence if args.confidence is not None else float(settings['confidence'])
        imgsz=args.imgsz or int(settings['imgsz']);device=args.device or settings['device']
        max_age=float(settings['max_result_age_seconds'])
        if not 0 < confidence <= 1 or imgsz<=0 or max_age<=0:raise ValueError('Invalid detection settings')
        has_model=weights.is_file()
        if not has_model:LOGGER.warning("No traffic checkpoint: preview only (%s)",weights)
        def factory():
            detector=Detector(weights,imgsz,device)
            LOGGER.info('YOLOv10 metadata=%s device=%s',detector.names,detector.device)
            return detector
        if args.image:
            frame=cv2.imread(str(args.image))
            if frame is None:raise ValueError(f'Cannot decode {args.image}')
            detector=factory();result=detector.predict(frame,0,time.perf_counter(),confidence)
            args.output.mkdir(parents=True,exist_ok=True)
            stem=f'detection_{time.time_ns()}'
            (args.output/(stem+'.json')).write_text(json.dumps(asdict(result),indent=2),encoding='utf-8')
            if not cv2.imwrite(str(args.output/(stem+'.jpg')),draw(frame,result)):raise OSError('Cannot write preview')
            LOGGER.info('Inference %.1f ms; %d detections; %s',result.inference_ms,len(result.detections),args.output/stem)
            return 0
        camera=open_source(args,config)
        flip=bool(config.get('flip_horizontal',False)) and not args.no_flip
        worker=InferenceWorker(factory,confidence) if has_model else None
        title='YOLOv10 C270 - q/Esc to quit'
        cv2.namedWindow(title,cv2.WINDOW_NORMAL)
        cv2.createTrackbar('Confidence %',title,round(confidence*100),100,lambda _:None)
        enabled=has_model;last=None;frame_id=0;fps=0.;previous=time.perf_counter();ai_fps=0.;last_completion=None
        submitted_sequence=-1
        while True:
            frame,frame_age,sequence=camera.latest()
            if frame is None:
                canvas=__import__('numpy').full((480,640,3),40,dtype='uint8')
                cv2.putText(canvas,camera.status[:80],(10,40),cv2.FONT_HERSHEY_SIMPLEX,.5,(0,255,255),1)
                cv2.imshow(title,canvas)
                if cv2.waitKey(30)&255 in (27,ord('q')):break
                continue
            if flip:frame=cv2.flip(frame,1)
            now=time.perf_counter();frame_id+=1
            threshold=max(1,cv2.getTrackbarPos('Confidence %',title))/100
            if threshold!=confidence:
                confidence=threshold;last=None;submitted_sequence=-1
            if worker:worker.configure(enabled,confidence)
            if worker and frame_age<=max_age and sequence!=submitted_sequence:
                worker.submit(frame,sequence,now-frame_age)
                submitted_sequence=sequence
            packet=worker.poll() if worker else None
            if packet:
                last=packet
                completed=packet[1].completed_at
                if last_completion is not None:ai_fps=1/max(completed-last_completion,1e-9)
                last_completion=completed
            if worker and worker.error:raise RuntimeError(worker.error)
            # Display boxes only on their own inference frame, never on a newer frame.
            if enabled and last and now-last[1].captured_at<=max_age:
                display=draw(*last);status=f'AI ON | age {(now-last[1].captured_at)*1000:.0f}ms | inference {last[1].inference_ms:.0f}ms'
            else:
                display=frame.copy();status=('AI OFF' if has_model else 'No traffic model - preview only') if not enabled else ('Loading model...' if not worker.ready else 'Waiting for fresh result...')
            if frame_age>max_age:
                last=None;status=f'Camera stale {frame_age:.1f}s - waiting for stream'
            fps=.9*fps+.1/max(now-previous,1e-9);previous=now
            cv2.putText(display,f'{status} | conf {confidence:.2f}',(10,25),cv2.FONT_HERSHEY_SIMPLEX,.55,(0,255,255),2)
            cv2.putText(display,f'Camera {camera.fps:.1f} FPS {frame.shape[1]}x{frame.shape[0]} | GUI {fps:.1f} | AI FPS {ai_fps if enabled else 0:.1f} | A: toggle AI | Q: quit',(10,50),cv2.FONT_HERSHEY_SIMPLEX,.55,(0,255,255),2)
            cv2.imshow(title,display)
            key=cv2.waitKey(15)&255
            if key in (27,ord('q')) or cv2.getWindowProperty(title,cv2.WND_PROP_VISIBLE)<1:break
            if key in (ord('a'),ord('A')):
                enabled=(not enabled) if has_model else False;last=None;last_completion=None;ai_fps=0;submitted_sequence=-1
                if worker:worker.configure(enabled,confidence)
        return 0
    except KeyboardInterrupt:
        return 0
    except Exception:
        LOGGER.exception('Detection stopped')
        return 1
    finally:
        if camera is not None:camera.release()
        if worker is not None and not worker.close():LOGGER.warning('Inference still finishing; worker is daemonized')
        cv2.destroyAllWindows()

if __name__=='__main__':raise SystemExit(main())
