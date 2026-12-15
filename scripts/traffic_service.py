"""Headless OV5647 traffic detector for the BLE-selected SENSOR session."""
import argparse
import logging
from pathlib import Path
import time

from control_client import BrokerLink
from traffic_preview import Preview

ROOT = Path(__file__).resolve().parents[1]
SOCKET = '/run/ai-robotics/control.sock'


class Encounters:
    """Require consecutive observations and observed absence before rearming."""
    def __init__(self):
        self.count = {}
        self.sent = set()
        self.absent = {}

    def observe(self, visible, now):
        for code in self.sent.copy():
            if code in visible:
                self.absent.pop(code, None)
            elif now - self.absent.setdefault(code, now) >= 1.5:
                self.sent.remove(code)
                self.absent.pop(code)
        self.count = {code: self.count.get(code, 0) + 1 for code in visible}
        return [code for code in visible if self.count[code] >= 3 and code not in self.sent]


def main():
    import yaml
    from camera_sources import LatestCamera
    from realtime_detection import Detector
    from traffic_classes import ITEMS

    parser = argparse.ArgumentParser()
    parser.add_argument('--weights', type=Path, required=True)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    cfg = yaml.safe_load((ROOT / 'configs/detection.yaml').read_text(encoding='utf-8-sig'))
    commands = {item['name']: item['serial_command'] for item in ITEMS}
    detector = Detector(args.weights, cfg['imgsz'], cfg['device'])
    if set(detector.names.values()) != set(commands):
        raise ValueError('Checkpoint phải có đủ 9 class biển báo và đèn')
    camera = LatestCamera('picamera2', {})
    link = BrokerLink(SOCKET, 'SENSOR')
    preview = Preview(camera, cfg['max_result_age_seconds'])
    session = None
    sequence = -1
    last_frame = time.monotonic()
    try:
        while True:
            link.poll()
            if not camera.thread.is_alive():
                raise RuntimeError(camera.status)
            if not link.camera_ready:
                if session is not None:
                    preview.clear()
                session = None
                last_frame = time.monotonic()
                time.sleep(.1)
                continue
            if session != link.epoch:
                preview.clear()
                session = link.epoch
                events = Encounters()
                last_frame = time.monotonic()
            frame, age, seq = camera.latest()
            now = time.monotonic()
            if frame is None or seq == sequence or age > cfg['max_result_age_seconds']:
                if now - last_frame > 5:
                    raise RuntimeError('Camera quá hạn')
                time.sleep(.02)
                continue
            sequence = seq
            last_frame = now
            result = detector.predict(frame, seq, now-age, max(.5, cfg['confidence']))
            now = time.monotonic()
            preview.publish(result)
            if now - result.captured_at > cfg['max_result_age_seconds']:
                events.count.clear()
                events.absent.clear()
                continue
            # One prevailing light and direction per image. STOP has priority.
            visible = {}
            for det in result.detections:
                code = commands[det.name]
                area = (det.xyxy[2]-det.xyxy[0]) * (det.xyxy[3]-det.xyxy[1])
                visible[code] = max(visible.get(code, 0), area)
            pending = events.observe(visible, now)
            for group in [('T',), ('TR','TY','TG'), ('L','R','F'), ('A','D')]:
                present = [code for code in group if code in visible]
                if not present:
                    continue
                code = max(present, key=visible.get)
                if code in pending:
                    try:
                        link.request(dict(source='SENSOR', epoch=session, command=code))
                    except (OSError, ValueError) as exc:
                        logging.warning('Yêu cầu bị từ chối: %s', exc)
                        break
                    events.sent.add(code)
                    logging.info('Nhận diện ổn định, bộ điều phối chấp nhận %s', code)
                if code == 'T':
                    break
    finally:
        preview.close()
        camera.release()


if __name__ == '__main__':
    main()
