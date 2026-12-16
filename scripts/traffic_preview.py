"""Preview HTTP dùng kết quả mới nhất của traffic_service. Chạy CLI bằng user của service."""
import json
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
<img src="/stream.mjpg" width="640" height="480" alt="Camera preview">"""
PERIOD = 1 / 15


class Preview:
    def __init__(self, camera, max_age):
        self.camera = camera
        self.max_age = max_age
        self.active = False
        self.result_lock = threading.Lock()
        self.clear()
        self.done = threading.Event()
        self.thread = threading.Thread(target=self.serve, daemon=True)
        self.thread.start()

    def clear(self):
        with self.result_lock:
            self.result = None
            self.completed = None
            self.yolo_fps = 0.

    def publish(self, result):
        if self.active:
            now = time.monotonic()
            with self.result_lock:
                if self.completed is not None and now > self.completed:
                    self.yolo_fps = 1 / (now - self.completed)
                self.completed = now
                self.result = result

    def encode(self, frame):
        import cv2
        now = time.monotonic()
        with self.result_lock:
            result = self.result
            fps = self.yolo_fps if self.completed and now-self.completed <= self.max_age else 0.
        image = cv2.resize(frame, (640, 480), interpolation=cv2.INTER_AREA)
        h, w = frame.shape[:2]
        if result and now-result.captured_at <= self.max_age:
            for det in result.detections:
                x, y, r, b = det.xyxy
                origin = int(x*640/w), int(y*480/h)
                cv2.rectangle(image, origin, (int(r*640/w), int(b*480/h)), (0,255,0), 2)
                distance = '--' if det.distance_cm is None else f'{det.distance_cm:.0f}cm'
                state = 'CONFIRMED' if det.confirmed else 'WAITING'
                label = f'{det.name} {det.confidence:.0%} {distance} {state}'
                label_width = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, .5, 1)[0][0]
                label_x = max(0, min(origin[0], 637-label_width))
                cv2.putText(image, label,
                            (label_x, max(16, origin[1]-3)), cv2.FONT_HERSHEY_SIMPLEX,
                            .5, (0,255,0), 1, cv2.LINE_AA)
        cv2.putText(image, f'Camera FPS {self.camera.fps:.1f}   YOLO FPS {fps:.1f}',
                    (8,24), cv2.FONT_HERSHEY_SIMPLEX, .65, (0,180,255), 2, cv2.LINE_AA)
        ok, data = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 80])
        return data.tobytes() if ok else None

    def stream_session(self):
        # Clients share one encoded frame. Slow sockets skip frames independently.
        condition = threading.Condition()
        viewers = 0
        latest = None
        sequence = -1
        closed = False

        preview_owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                nonlocal viewers
                if self.path == '/':
                    self.send_response(200)
                    self.send_header('Content-Type', 'text/html')
                    self.end_headers()
                    self.wfile.write(PAGE)
                    return
                if self.path == '/calibration.json':
                    with preview_owner.result_lock:
                        result = preview_owner.result
                    if result is None or time.monotonic()-result.captured_at > preview_owner.max_age:
                        self.send_error(503)
                        return
                    data = json.dumps(dict(stamp=result.captured_at, width=result.width,
                        boxes=[dict(name=d.name, confidence=d.confidence,
                                    width_px=d.xyxy[2]-d.xyxy[0]) for d in result.detections])).encode()
                    self.send_response(200)
                    self.send_header('Content-Type','application/json')
                    self.send_header('Content-Length',str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return
                if self.path != '/stream.mjpg':
                    self.send_error(404)
                    return
                self.connection.settimeout(2)
                self.send_response(200)
                self.send_header('Content-Type', 'multipart/x-mixed-replace; boundary=frame')
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                with condition:
                    viewers += 1
                    seen = sequence
                try:
                    while True:
                        with condition:
                            condition.wait_for(lambda: closed or sequence != seen)
                            if closed:
                                return
                            seen, data = sequence, latest
                        self.wfile.write(b'--frame\r\nContent-Type: image/jpeg\r\nContent-Length: '
                                         + str(len(data)).encode() + b'\r\n\r\n')
                        self.wfile.write(data)
                        self.wfile.write(b'\r\n')
                except OSError:
                    pass
                finally:
                    with condition:
                        viewers -= 1

        with ThreadingHTTPServer(('', 8080), Handler) as server:
            self.active = True
            try:
                deadline = time.monotonic()
                while not self.done.is_set() and switch_path().is_file():
                    now = time.monotonic()
                    if now >= deadline:
                        deadline = now + PERIOD
                        with condition:
                            watching = viewers > 0
                        if watching:
                            frame, age, seq = self.camera.latest()
                            if frame is not None and age <= self.max_age and seq != sequence:
                                data = self.encode(frame)
                                if data is not None:
                                    with condition:
                                        sequence, latest = seq, data
                                        condition.notify_all()
                    server.timeout = max(0., deadline-time.monotonic())
                    server.handle_request()
            finally:
                self.active = False
                self.clear()
                with condition:
                    closed = True
                    condition.notify_all()

    def serve(self):
        while not self.done.is_set():
            if switch_path().is_file():
                try:
                    self.stream_session()
                except Exception:
                    logging.exception('Lỗi livestream cổng 8080')
                    self.done.wait(2)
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
        print('Đã yêu cầu bật preview tại cổng 8080. Chọn mode 1 để xem nhận diện.')
    else:
        switch_path().unlink(missing_ok=True)
        print('Đã yêu cầu tắt preview.')
