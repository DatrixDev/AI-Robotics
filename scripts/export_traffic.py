"""Export riêng từng kích thước, qua bản sao checkpoint trong thư mục tạm."""
import os
import shutil
import tempfile
from pathlib import Path
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[1]
if __name__ == '__main__':
    for size in (320, 416, 640):
        dest = ROOT / f'models/traffic_{size}_ncnn_model'
        if dest.exists():
            raise SystemExit(f'Đích đã tồn tại: {dest}')
        with tempfile.TemporaryDirectory() as tmp:
            before = Path.cwd()
            try:
                os.chdir(tmp)
                shutil.copyfile(ROOT/'models/traffic_signs_9classes.pt', 'traffic.pt')
                out = YOLO('traffic.pt').export(format='ncnn', imgsz=size, device='cpu', half=False, batch=1)
                shutil.copytree(out, dest)
            finally:
                os.chdir(before)
