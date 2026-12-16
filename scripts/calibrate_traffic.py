"""Lấy mẫu box YOLO qua preview hiện có; camera và model do service sở hữu."""
import argparse
import json
import statistics
import time
import urllib.request
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--class-name',default='stop')
    args=parser.parse_args()
    samples=[]
    last=None
    deadline=time.monotonic()+90
    while len(samples)<20 and time.monotonic()<deadline:
        with urllib.request.urlopen('http://localhost:8080/calibration.json',timeout=3) as response:
            sample=json.load(response)
        if sample['stamp']!=last:
            last=sample['stamp']
            matches=[d for d in sample['boxes'] if d['name']==args.class_name and d['confidence']>=.7]
            if len(matches)==1:
                d=matches[0]
                samples.append((d['width_px'],sample['width']))
                print(f'Mẫu {len(samples)}/20',flush=True)
        time.sleep(.2)
    if len(samples)<20:
        raise SystemExit('Chưa đủ mẫu, giữ biển thẳng trước camera ở 50 cm rồi thử lại.')
    cfg_path=ROOT/'configs/traffic_runtime.yaml'
    cfg=yaml.safe_load(cfg_path.read_text(encoding='utf-8-sig'))
    width=cfg['classes'].get(args.class_name,{}).get('width_cm',cfg['sign_width_cm'])
    cfg['focal_px']=statistics.median(w*1296/fw*40/width for w,fw in samples)
    backup=cfg_path.with_name(f'traffic_runtime_before_calibration_{time.time_ns()}.yaml')
    backup.write_bytes(cfg_path.read_bytes())
    cfg_path.write_text(yaml.safe_dump(cfg,sort_keys=False),encoding='utf8')
    print(f"Đã đo focal_px={cfg['focal_px']:.2f}. Restart traffic service để áp dụng.")
