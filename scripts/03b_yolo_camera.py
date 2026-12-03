"""Realtime YOLOv10 inference for the configured Logitech C270 camera.

This viewer is perception-only: it never opens serial ports or actuates motors/servos.
"""
from __future__ import annotations

import argparse
import logging
import time
from pathlib import Path
from typing import Any

import cv2
import yaml

try:
    from camera_selection import select_camera
except ImportError:
    from scripts.camera_selection import select_camera

LOGGER = logging.getLogger("yolo_camera")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = PROJECT_ROOT / "configs" / "camera.yaml"


def load_camera_config(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as file:
            config = yaml.safe_load(file) or {}
    except OSError as exc:
        raise RuntimeError(f"Cannot read camera config: {path}") from exc
    return config


def camera_backend(name: str) -> int:
    backends = {
        "dshow": cv2.CAP_DSHOW,
        "msmf": cv2.CAP_MSMF,
        "any": cv2.CAP_ANY,
    }
    try:
        return backends[name.lower()]
    except KeyError as exc:
        raise ValueError(f"Unsupported camera backend: {name}") from exc


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run YOLOv10n detection on the configured USB camera."
    )
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--weights", default="yolov10n.pt", help="YOLOv10 weights path/name")
    parser.add_argument("--camera-index", type=int, help="Explicitly select a camera index")
    parser.add_argument("--max-camera-index", type=int, default=9,
                        help="Highest index to probe when selecting by live preview")
    parser.add_argument("--backend", choices=("dshow", "msmf", "any"))
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--confidence", type=float, default=0.25)
    parser.add_argument("--print-every", type=int, default=30, help="Print detections every N frames")
    parser.add_argument("--no-flip", action="store_true", help="Disable configured horizontal mirror correction")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    try:
        import torch
        from ultralytics import YOLO
    except ImportError as exc:
        LOGGER.error(
            "Missing inference dependencies in the selected Python environment. "
            "Install a compatible PyTorch build first, then install ultralytics. "
            "For this project, use a separate environment if you want to preserve .venv."
        )
        LOGGER.error("Import details: %s", exc)
        return 2

    config = load_camera_config(args.config)
    configured_index = config.get("index")
    camera_index = args.camera_index if args.camera_index is not None else configured_index
    backend_name = args.backend or str(config.get("backend", "any"))
    width = int(config.get("requested_width", 1280))
    height = int(config.get("requested_height", 720))
    flip = bool(config.get("flip_horizontal", False)) and not args.no_flip

    device: int | str = 0 if torch.cuda.is_available() else "cpu"
    LOGGER.info("Torch=%s | CUDA available=%s | device=%s",
                torch.__version__, torch.cuda.is_available(), device)
    if torch.cuda.is_available():
        LOGGER.info("GPU: %s", torch.cuda.get_device_name(0))
    LOGGER.info("Loading weights: %s", args.weights)
    model = YOLO(args.weights)

    backend = camera_backend(backend_name)
    if camera_index is None:
        LOGGER.info("Camera index is unset; choose the C270 from live previews.")
        try:
            camera_index, camera = select_camera(
                backend, width, height, max_index=args.max_camera_index
            )
        except KeyboardInterrupt:
            LOGGER.info("Camera selection cancelled.")
            return 0
    else:
        camera = cv2.VideoCapture(int(camera_index), backend)
        if not camera.isOpened():
            LOGGER.error("Cannot open camera index %s with backend %s", camera_index, backend_name)
            return 3
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    camera_index = int(camera_index)
    actual_width = int(camera.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_height = int(camera.get(cv2.CAP_PROP_FRAME_HEIGHT))
    LOGGER.info("Camera index=%s (confirmed for this run) backend=%s requested=%sx%s reported=%sx%s flip=%s",
                camera_index, backend_name, width, height, actual_width, actual_height, flip)
    LOGGER.info("Press q or Esc in the preview window to stop.")

    frame_count = 0
    smoothed_fps = 0.0
    previous_time = time.perf_counter()
    try:
        while True:
            ok, frame = camera.read()
            if not ok or frame is None:
                LOGGER.warning("Camera frame read failed; stopping safely.")
                break

            if flip:
                frame = cv2.flip(frame, 1)

            results = model.predict(
                source=frame,
                imgsz=args.imgsz,
                conf=args.confidence,
                device=device,
                verbose=False,
            )
            result = results[0]
            annotated = result.plot()

            now = time.perf_counter()
            dt = max(now - previous_time, 1e-9)
            current_fps = 1.0 / dt
            smoothed_fps = current_fps if frame_count == 0 else 0.9 * smoothed_fps + 0.1 * current_fps
            previous_time = now
            frame_count += 1

            cv2.putText(annotated, f"FPS: {smoothed_fps:.1f} | q/Esc: quit",
                        (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

            if result.boxes is not None and frame_count % max(args.print_every, 1) == 0:
                for box in result.boxes:
                    xyxy = [round(float(v), 1) for v in box.xyxy[0].cpu().tolist()]
                    class_id = int(box.cls[0].item())
                    confidence = float(box.conf[0].item())
                    label = result.names[class_id]
                    LOGGER.info("class_id=%s class=%s confidence=%.3f xyxy=%s",
                                class_id, label, confidence, xyxy)

            cv2.imshow("YOLOv10 C270 — q/Esc to quit", annotated)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                break
    except KeyboardInterrupt:
        LOGGER.info("Interrupted by user.")
    finally:
        camera.release()
        cv2.destroyAllWindows()
        LOGGER.info("Camera released; no motor or servo command was sent.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
