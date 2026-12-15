"""CPU budget, backend và hiệu chuẩn khoảng cách cho worker biển báo."""
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def cpu_budget(threads):
    if threads < 1:
        raise ValueError('threads phải dương')
    if hasattr(os, 'sched_getaffinity'):
        cores = sorted(os.sched_getaffinity(0))
        os.sched_setaffinity(0, cores[-threads:])
    elif os.name == 'nt':
        import psutil
        process = psutil.Process()
        process.cpu_affinity(sorted(process.cpu_affinity())[-threads:])
    for key in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS'):
        os.environ[key] = str(threads)
    import torch
    import cv2
    torch.set_num_threads(threads)
    cv2.setNumThreads(1)


def model_path(backend, size, weights):
    if backend == 'pytorch':
        return Path(weights)
    if backend == 'ncnn' and size in (320, 416, 640):
        return ROOT / f'models/traffic_{size}_ncnn_model'
    raise ValueError(f'Cấu hình backend/imgsz không hợp lệ: {backend}/{size}')


def proximity(det, frame_width, cfg):
    local = cfg['classes'].get(det.name, {})
    width = local.get('width_cm', cfg['sign_width_cm'])
    focal = cfg['focal_px']
    if not width or not focal:
        return None, False
    distance = focal * frame_width / cfg['reference_width_px'] * width / (det.xyxy[2]-det.xyxy[0])
    return distance, math.isfinite(distance) and 0 < distance <= local.get('trigger_cm', cfg['trigger_cm'])
