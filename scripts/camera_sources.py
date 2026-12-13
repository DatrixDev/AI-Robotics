"""Camera sources with one latest frame and bounded network reads."""
from __future__ import annotations
import threading,time,urllib.request,urllib.parse,re
import cv2
import numpy as np
from camera_selection import select_camera,open_camera


def add_source_args(parser):
    parser.add_argument('--source',choices=['mjpeg','usb','picamera2'],default=None)
    parser.add_argument('--url',help='MJPEG endpoint or server HTML page')


def pi_camera(config):
    from picamera2 import Picamera2
    camera=Picamera2()
    modes=camera.sensor_modes
    matches=[m for m in modes if tuple(m['size'])==(1296,972) and m['bit_depth']==10]
    if not matches:
        camera.close();raise RuntimeError(f'OV5647 mode 1296x972 10-bit unavailable: {modes}')
    duration=round(1e6/46.34)
    settings=dict(main={'size':(1296,972),'format':'RGB888'},controls={'FrameDurationLimits':(duration,duration)},buffer_count=4,queue=False)
    try:
        cfg=camera.create_video_configuration(sensor={'output_size':(1296,972),'bit_depth':10},**settings)
    except TypeError:
        cfg=camera.create_video_configuration(raw={'size':(1296,972),'format':matches[0]['format']},**settings)
    camera.configure(cfg);camera.start()
    return camera


def resolve_stream(url,timeout=3):
    candidates=[url]
    with urllib.request.urlopen(url,timeout=timeout) as response:
        content=response.headers.get('Content-Type','').lower()
        if 'multipart/' in content or 'image/jpeg' in content:return url
        page=response.read(131072).decode('utf-8',errors='replace')
        candidates=[urllib.parse.urljoin(url,x) for x in re.findall(r'(?:src|href)=[\"\']([^\"\']+)',page)]
    for candidate in candidates:
        try:
            with urllib.request.urlopen(candidate,timeout=timeout) as response:
                if 'multipart/' in response.headers.get('Content-Type','').lower():return candidate
        except (OSError,ValueError):continue
    raise RuntimeError('No MJPEG endpoint found; pass --url with the actual stream endpoint')


class LatestCamera:
    def __init__(self,kind,config,index=None,max_index=9,url=None):
        self.kind=kind;self.config=config;self.url=url or config.get('url');self.frame=None
        self.sequence=0;self.consumed=0;self.stamp=0.;self.fps=0.;self.status='Connecting';self.stop=threading.Event();self.lock=threading.Lock();self.resource=None
        if kind=='usb':
            backend={'any':cv2.CAP_ANY,'dshow':cv2.CAP_DSHOW,'msmf':cv2.CAP_MSMF}[config.get('backend','any')]
            if index is None:index,self.resource=select_camera(backend,config['requested_width'],config['requested_height'],max_index)
            else:self.resource=open_camera(index,backend,config['requested_width'],config['requested_height'])
        elif kind=='picamera2':self.resource=pi_camera(config)
        self.thread=threading.Thread(target=self._run,daemon=True);self.thread.start()
    def publish(self,frame):
        if frame is None or frame.ndim != 3 or frame.shape[2] != 3 or not frame.size or not np.any(frame):
            return
        now=time.perf_counter()
        with self.lock:
            if self.stamp:self.fps=.9*self.fps+.1/max(now-self.stamp,1e-6)
            self.frame=frame;self.stamp=now;self.sequence+=1;self.status='Connected'
    def _run(self):
        while not self.stop.is_set():
            try:
                if self.kind=='mjpeg':
                    endpoint=resolve_stream(self.url)
                    with urllib.request.urlopen(endpoint,timeout=3) as response:
                        self.resource=response;buffer=b''
                        while not self.stop.is_set():
                            chunk=response.read(4096)
                            if not chunk:raise OSError('Stream ended')
                            buffer+=chunk
                            if len(buffer)>8_000_000:raise OSError('Invalid MJPEG stream')
                            while True:
                                start=buffer.find(b'\xff\xd8');end=buffer.find(b'\xff\xd9',max(start,0))
                                if start<0 or end<0:break
                                frame=cv2.imdecode(np.frombuffer(buffer[start:end+2],np.uint8),cv2.IMREAD_COLOR);buffer=buffer[end+2:]
                                if frame is not None:self.publish(frame)
                else:
                    while not self.stop.is_set():
                        if self.kind=='picamera2':frame=self.resource.capture_array('main')
                        else:
                            ok,frame=self.resource.read()
                            if not ok:raise OSError('Camera read failed')
                        self.publish(frame)
            except Exception as exc:
                self.status=f'Disconnected: {exc}'
                if self.kind!='mjpeg':return
                self.stop.wait(1)
    def read(self):
        with self.lock:
            if self.sequence==self.consumed or time.perf_counter()-self.stamp>3:return False,None
            self.consumed=self.sequence;return True,self.frame.copy()
    def latest(self):
        """Return retained raw frame, age and sequence without consuming it."""
        with self.lock:
            age=time.perf_counter()-self.stamp if self.stamp else float('inf')
            return (self.frame.copy() if self.frame is not None else None),age,self.sequence

    def release(self):
        self.stop.set()
        if self.kind=='mjpeg' and self.resource:self.resource.close()
        self.thread.join(4)
        if self.kind=='usb' and self.resource:self.resource.release()
        if self.kind=='picamera2' and self.resource:self.resource.stop();self.resource.close()


def open_source(args,config):
    return LatestCamera(args.source or config.get('source','mjpeg'),config,args.camera_index,args.max_camera_index,args.url)
