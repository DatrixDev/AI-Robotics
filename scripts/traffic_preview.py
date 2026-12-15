"""Preview HTTP dùng kết quả mới nhất của traffic_service. Chạy CLI bằng user của service."""
import argparse
import logging
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def switch_path():
    return Path('/dev/shm') / f'ai-robotics-preview-{os.getuid()}.on'


PAGE = b"""<!doctype html><meta charset=utf-8><title>AI-Robotics preview</title>
<img id="view" width="640" height="480" alt="Waiting for YOLO in mode 1">
<script>
const img=document.querySelector('img');
function next(){img.src='/frame.jpg?t='+Date.now()}
img.onload=()=>setTimeout(next,200);
img.onerror=()=>setTimeout(next,500);
next()
</script>"""


class Preview:
    def __init__(self):
        self.active = False
        self.latest = None
        self.lock = threading.Lock()
        self.jpeg_lock = threading.Lock()
        self.cached = None
        self.encoded_at = 0
        self.done = threading.Event()
        self.thread = threading.Thread(target=self.serve, daemon=True)
        self.thread.start()

    def publish(self, frame, result, fps):
        if self.active:
            with self.lock:
                self.latest = frame, result, fps

    def jpeg(self):
        import cv2
        with self.jpeg_lock:
            with self.lock:
                sample = self.latest
            if not self.active or sample is None:
                return None
            now = time.monotonic()
            if now - sample[1].captured_at > 2:
                return None
            if now - self.encoded_at < .2:
                return self.cached
            frame, result, fps = sample
            image = cv2.resize(frame, (640, 480), interpolation=cv2.INTER_AREA)
            h, w = frame.shape[:2]
            for det in result.detections:
                x, y, r, b = det.xyxy
                origin = int(x*640/w), int(y*480/h)
                cv2.rectangle(image, origin, (int(r*640/w), int(b*480/h)), (0,255,0), 2)
                cv2.putText(image, f'{det.name} {det.confidence:.0%}',
                            (origin[0], max(16, origin[1]-3)), cv2.FONT_HERSHEY_SIMPLEX,
                            .5, (0,255,0), 1, cv2.LINE_AA)
            cv2.putText(image, f'Camera {fps:.1f} FPS', (8,24), cv2.FONT_HERSHEY_SIMPLEX,
                        .65, (0,180,255), 2, cv2.LINE_AA)
            ok, data = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 80])
            self.cached = data.tobytes() if ok else None
            self.encoded_at = time.monotonic()
            return self.cached

    def serve(self):
        preview = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                path = self.path.partition('?')[0]
                if path not in ('/', '/frame.jpg'):
                    self.send_error(404)
                    return
                data = PAGE if path == '/' else preview.jpeg()
                if data is None:
                    self.send_error(503, 'Waiting for fresh YOLO frame')
                    return
                self.send_response(200)
                self.send_header('Content-Type', 'text/html' if path == '/' else 'image/jpeg')
                self.send_header('Cache-Control', 'no-store')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        while not self.done.is_set():
            if switch_path().is_file():
                try:
                    with ThreadingHTTPServer(('', 8080), Handler) as server:
                        server.timeout = .1
                        self.active = True
                        while not self.done.is_set() and switch_path().is_file():
                            server.handle_request()
                except OSError as exc:
                    logging.warning('Preview 8080: %s', exc)
                    self.done.wait(2)
                finally:
                    self.active = False
                    with self.jpeg_lock, self.lock:
                        self.latest = self.cached = None
                        self.encoded_at = 0
            self.done.wait(.1)

    def close(self):
        self.done.set()
        self.thread.join()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--start', action='store_true')
    group.add_argument('--stop', action='store_true')
    args = parser.parse_args()
    if args.start:
        switch_path().touch(mode=0o600, exist_ok=True)
        print('Đã yêu cầu bật preview tại cổng 8080. Chọn mode 1 để có ảnh.')
    else:
        switch_path().unlink(missing_ok=True)
        print('Đã yêu cầu tắt preview.')
