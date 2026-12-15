"""CPU benchmark, cùng tập test YOLO đã export; không mở camera hoặc UART."""
import argparse
import csv
import hashlib
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

from traffic_runtime import ROOT, cpu_budget, model_path


def save_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def temperature():
    sensor = Path('/sys/class/thermal/thermal_zone0/temp')
    return float(sensor.read_text()) / 1000 if sensor.is_file() else None


def measure(args, data, output):
    cpu_budget(args.threads)
    import cv2
    import psutil
    from realtime_detection import Detector
    from traffic_classes import NAMES
    process = psutil.Process()
    detector = Detector(model_path(args.backend, args.size, ROOT/'models/traffic_signs_9classes.pt'),
                        args.size, 'cpu')
    files = sorted((data.parent/'images/test').glob('*'))
    # Warm-up outside timed section. Decode outside timed calls.
    def predict(frame):
        return detector.predict(frame, 0, time.monotonic(), .7)
    predict(cv2.imread(str(files[0])))
    latencies, rss, temperatures = [], [], []
    cpu = 0.
    for path in files:
        frame = cv2.imread(str(path))
        start_cpu = time.process_time()
        start = time.perf_counter()
        predict(frame)
        latencies.append(time.perf_counter()-start)
        cpu += time.process_time()-start_cpu
        rss.append(process.memory_info().rss/2**20)
        temp = temperature()
        if temp is not None:
            temperatures.append(temp)
    metrics = detector.model.val(data=str(data), split='test', imgsz=args.size, device='cpu',
                                 workers=0, batch=1, rect=False, plots=True, conf=.001,
                                 project=str(output.parent), name=output.name, exist_ok=True)
    rows = []
    for index, class_id in enumerate(metrics.box.ap_class_index):
        p,r,ap50,ap = metrics.box.class_result(index)
        rows.append(dict(name=NAMES[class_id], precision=p, recall=r, f1=metrics.box.f1[index],
                         map50=ap50, map50_95=ap))
    if len(rows) != 9:
        raise ValueError('Test split phải có đủ 9 class')
    save_csv(output/'classes.csv', rows)
    p,r,ap50,ap = metrics.box.mean_results()
    save_csv(output/'result.csv', [dict(backend=args.backend, size=args.size, threads=args.threads,
        precision=p, recall=r, f1=statistics.mean(float(row['f1']) for row in rows),
        map50=ap50, map50_95=ap, images=len(files), fps=len(files)/sum(latencies),
        latency_ms=1000*statistics.mean(latencies), p95_ms=1000*sorted(latencies)[int(.95*(len(files)-1))],
        cpu_percent=100*cpu/sum(latencies), sampled_peak_rss_mib=max(rss),
        max_temp_c=max(temperatures) if temperatures else '')])


def compare_classes(out):
    import matplotlib.pyplot as plt
    from traffic_classes import NAMES
    records = []
    names, columns = [], []
    for path in sorted(out.glob('*/classes.csv')):
        with path.open() as stream:
            classes = {row['name']: row for row in csv.DictReader(stream)}
        names.append(path.parent.name)
        columns.append([float(classes[c]['map50_95']) for c in NAMES])
        records.extend(dict(config=path.parent.name, **classes[c]) for c in NAMES)
    save_csv(out/'class_comparison.csv', records)
    fig, ax = plt.subplots(figsize=(10, 5))
    image = ax.imshow(columns, aspect='auto', vmin=0, vmax=1, cmap='Blues')
    ax.set_xticks(range(len(NAMES)), NAMES, rotation=35, ha='right')
    ax.set_yticks(range(len(names)), names)
    for i, column in enumerate(columns):
        for j, value in enumerate(column):
            ax.text(j,i,f'{value:.2f}',ha='center',va='center',
                    color='white' if value>.6 else 'black')
    fig.colorbar(image, ax=ax, label='mAP50-95')
    fig.tight_layout()
    fig.savefig(out/'class_comparison.png', dpi=160)
    plt.close(fig)


def main():
    import yaml
    from traffic_classes import NAMES
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--threads', type=int, default=2)
    parser.add_argument('--backend', choices=['pytorch','ncnn'])
    parser.add_argument('--size', type=int)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.backend:
        measure(args, args.data, args.output)
        return
    out = ROOT/'outputs/benchmark'/f'{platform.node()}_{datetime.now():%Y%m%d_%H%M%S}'
    out.mkdir(parents=True)
    cfg = yaml.safe_load(args.data.read_text(encoding='utf-8-sig'))
    names = cfg['names']
    if tuple(names.values() if isinstance(names,dict) else names) != NAMES:
        raise ValueError('Sai danh sách class')
    root = args.data.resolve().parent / cfg.get('path','.')
    images = root/cfg['test']
    labels = root/'labels'/images.name
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        shutil.copytree(images,stage/'images/test')
        shutil.copytree(labels,stage/'labels/test')
        fingerprint = hashlib.sha256()
        for folder in ('images','labels'):
            for path in sorted((stage/folder/'test').iterdir()):
                fingerprint.update(path.name.encode())
                fingerprint.update(hashlib.sha256(path.read_bytes()).digest())
        (out/'split.sha256').write_text(fingerprint.hexdigest())
        data = stage/'data.yaml'
        data.write_text(yaml.safe_dump(dict(path=str(stage),train='images/test',val='images/test',
                                             test='images/test',names=list(NAMES))))
        rows = []
        for backend in ('pytorch','ncnn'):
            for size in (320,416,640):
                dest = out/f'{backend}_{size}'
                subprocess.run([sys.executable,__file__,'--data',str(data),'--backend',backend,
                                '--size',str(size),'--threads',str(args.threads),'--output',str(dest)],check=True)
                with (dest/'result.csv').open() as stream:
                    rows.extend(csv.DictReader(stream))
                save_csv(out/'summary.csv', rows)
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8,5))
    for row in rows:
        x,y = float(row['fps']),float(row['map50_95'])
        ax.scatter(x,y)
        ax.annotate(f"{row['backend']} {row['size']}",(x,y),fontsize=8)
    ax.set(xlabel='FPS (batch 1, CPU)',ylabel='mAP50-95',title=platform.node())
    fig.tight_layout()
    fig.savefig(out/'speed_accuracy.png',dpi=160)
    best_ap=max(float(row['map50_95']) for row in rows)
    best=max((row for row in rows if float(row['map50_95'])>=best_ap-.02),key=lambda r:float(r['fps']))
    (out/'selection.txt').write_text(f"{best['backend']} {best['size']} (within 0.02 mAP50-95 of best)")
    compare_classes(out)
    print(out)

if __name__ == '__main__':
    main()
