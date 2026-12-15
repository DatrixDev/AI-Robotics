"""YOLOv10 adapter and bounded asynchronous inference. Pixel coordinates only."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from threading import Condition, Thread
import math
import time
from typing import Any, Callable

from traffic_classes import NAMES as SYSTEM_CLASSES

@dataclass(frozen=True)
class Detection:
    model_class_id: int
    system_class_id: int
    name: str
    confidence: float
    xyxy: tuple[float, float, float, float]
    center_xy: tuple[float, float]
    distance_cm: float | None = None
    confirmed: bool = False

@dataclass(frozen=True)
class DetectionFrame:
    frame_id: int
    captured_at: float  # monotonic seconds, after camera read and orientation transform
    completed_at: float
    width: int
    height: int
    inference_ms: float
    detections: tuple[Detection, ...]
    coordinate_space: str = 'display_image_pixels'


def validate_names(names: Any) -> dict[int, str]:
    result = dict(enumerate(names)) if isinstance(names, list) else dict(names)
    if not result or set(result) != set(range(len(result))) or len(set(result.values())) != len(result) or not set(result.values()).issubset(SYSTEM_CLASSES):
        raise ValueError(f'Checkpoint contains invalid traffic class metadata; metadata={result}')
    return result


def convert_boxes(data: Any, names: dict[int, str], width: int, height: int) -> tuple[Detection, ...]:
    detections = []
    for row in data:
        x1,y1,x2,y2,confidence,cid = map(float,row[:6])
        if not all(math.isfinite(v) for v in (x1,y1,x2,y2,confidence,cid)):
            raise ValueError('Non-finite model output')
        if cid != int(cid) or int(cid) not in names or not 0 <= confidence <= 1:
            raise ValueError('Invalid detection class/confidence')
        if not (0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height):
            raise ValueError('Invalid detection coordinates')
        name = names[int(cid)]
        detections.append(Detection(int(cid),SYSTEM_CLASSES.index(name),name,confidence,(x1,y1,x2,y2),((x1+x2)/2,(y1+y2)/2)))
    return tuple(detections)


class Detector:
    def __init__(self, weights: Path, imgsz: int = 640, device: str = 'auto'):
        import torch
        from ultralytics import YOLO
        if weights.is_dir():
            import yaml
            meta = yaml.safe_load((weights/'metadata.yaml').read_text(encoding='utf-8'))
            if list(meta['imgsz']) != [imgsz, imgsz]:
                raise ValueError('NCNN export size mismatch')
            self.device = 'cpu'
            self.model = YOLO(str(weights), task='detect')
            self.names = validate_names(meta['names'])
        else:
            if not weights.is_file():
                raise FileNotFoundError(weights)
            self.device = (0 if torch.cuda.is_available() else 'cpu') if device == 'auto' else device
            self.model = YOLO(str(weights))
            head = self.model.model.model[-1]
            if type(head).__name__ != 'v10Detect':
                raise ValueError(f'Expected YOLOv10 v10Detect, found {type(head).__name__}')
            self.names = validate_names(self.model.names)
        self.imgsz = imgsz

    def predict(self, frame: Any, frame_id: int, captured_at: float, confidence: float) -> DetectionFrame:
        start = time.perf_counter()
        result = self.model.predict(frame,imgsz=self.imgsz,conf=confidence,device=self.device,verbose=False)[0]
        data = result.boxes.data.cpu().tolist() if result.boxes is not None else []
        h,w = frame.shape[:2]
        detections = convert_boxes(data,self.names,w,h)
        end = time.perf_counter()
        return DetectionFrame(frame_id,captured_at,end,w,h,(end-start)*1000,detections)


class InferenceWorker:
    """One model owner, one pending frame. Control changes invalidate in-flight results."""
    def __init__(self, factory: Callable[[], Any], confidence: float = .3):
        self.condition = Condition()
        self.factory = factory
        self.confidence = confidence
        self.enabled = True
        self.generation = 0
        self.pending = None
        self.result = None
        self.error: str | None = None
        self.ready = False
        self.stopping = False
        self.thread = Thread(target=self._run,name='yolov10-inference',daemon=True)
        self.thread.start()

    def configure(self, enabled: bool, confidence: float) -> None:
        if not 0 < confidence <= 1:
            raise ValueError('Confidence must be in (0,1]')
        with self.condition:
            if (enabled,confidence) != (self.enabled,self.confidence):
                self.enabled,self.confidence=enabled,confidence
                self.generation+=1;self.pending=None;self.result=None
                self.condition.notify_all()

    def submit(self, frame: Any, frame_id: int, captured_at: float) -> None:
        with self.condition:
            if self.enabled and not self.stopping and not self.error:
                self.pending=(frame.copy(),frame_id,captured_at,self.generation,self.confidence)
                self.condition.notify()

    def poll(self):
        with self.condition:
            result,self.result=self.result,None
            return result

    def _run(self):
        try:
            detector=self.factory()
            with self.condition:self.ready=True
            while True:
                with self.condition:
                    self.condition.wait_for(lambda:self.stopping or self.pending is not None)
                    if self.stopping:return
                    frame,fid,stamp,generation,confidence=self.pending
                    self.pending=None
                result=detector.predict(frame,fid,stamp,confidence)
                with self.condition:
                    if not self.stopping and self.enabled and generation==self.generation:
                        self.result=(frame,result)
        except Exception as exc:
            with self.condition:
                self.error=f'{type(exc).__name__}: {exc}';self.pending=None;self.result=None

    def close(self, timeout: float = 5) -> bool:
        with self.condition:
            self.stopping=True;self.pending=None;self.result=None;self.condition.notify_all()
        self.thread.join(timeout)
        return not self.thread.is_alive()
