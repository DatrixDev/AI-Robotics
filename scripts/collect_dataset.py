"""Collect raw traffic camera frames with session/object metadata for the robot dataset.

Images are not automatically annotated here. This script never controls actuators.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import re
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import yaml

try:
    from camera_selection import open_camera, select_camera
except ImportError:
    from scripts.camera_selection import open_camera, select_camera

LOGGER = logging.getLogger("collect_dataset")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = PROJECT_ROOT / "configs" / "camera.yaml"
DEFAULT_OUTPUT = PROJECT_ROOT / "datasets" / "traffic_signs" / "raw"
from traffic_classes import NAMES, DISPLAY
from camera_sources import add_source_args, open_source
CLASS_NAMES = dict(enumerate(NAMES))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Collect raw object images from a camera for later annotation."
    )
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--session-id", help="Optional unique capture-session ID")
    parser.add_argument("--camera-index", type=int, help="Explicit index; otherwise select by live preview")
    parser.add_argument("--max-camera-index", type=int, default=9)
    parser.add_argument("--interval-seconds", type=float, default=2.0)
    parser.add_argument("--min-hash-distance", type=int, default=5,
                        help="Skip near-identical average-hash frames; 0 disables this filter")
    parser.add_argument("--jpeg-quality", type=int, default=95)
    add_source_args(parser)
    return parser.parse_args()


def load_config(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as file:
            return yaml.safe_load(file) or {}
    except OSError as exc:
        raise RuntimeError(f"Cannot read camera config: {path}") from exc


def choose_backend(name: str) -> int:
    backends = {"dshow": cv2.CAP_DSHOW, "msmf": cv2.CAP_MSMF, "any": cv2.CAP_ANY}
    try:
        return backends[name.lower()]
    except KeyError as exc:
        raise ValueError(f"Unsupported backend: {name}") from exc


def safe_session_id(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("._-")
    if not cleaned:
        raise ValueError("Session ID must contain letters or digits")
    return cleaned


def average_hash(frame: np.ndarray) -> str:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    tiny = cv2.resize(gray, (8, 8), interpolation=cv2.INTER_AREA)
    bits = tiny >= tiny.mean()
    value = 0
    for bit in bits.flat:
        value = (value << 1) | int(bit)
    return f"{value:016x}"


def hash_distance(left: str, right: str) -> int:
    return (int(left, 16) ^ int(right, 16)).bit_count()


def read_hash_history(output_root: Path) -> list[str]:
    hashes: list[str] = []
    if not output_root.exists():
        return hashes
    for metadata_path in output_root.glob("*/metadata.jsonl"):
        try:
            with metadata_path.open("r", encoding="utf-8") as file:
                for line in file:
                    if line.strip():
                        record = json.loads(line)
                        value = record.get("average_hash")
                        if isinstance(value, str):
                            hashes.append(value)
        except (OSError, json.JSONDecodeError) as exc:
            LOGGER.warning("Skipping unreadable metadata %s: %s", metadata_path, exc)
    return hashes


def read_session_records(metadata_path: Path) -> list[dict[str, Any]]:
    if not metadata_path.exists():
        return []
    records: list[dict[str, Any]] = []
    with metadata_path.open("r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))
    return records


def count_dataset(records_root: Path) -> tuple[Counter[str], int]:
    counts: Counter[str] = Counter()
    background_count = 0
    for metadata_path in records_root.glob("*/metadata.jsonl"):
        try:
            with metadata_path.open("r", encoding="utf-8") as file:
                for line in file:
                    if not line.strip():
                        continue
                    record = json.loads(line)
                    class_ids = record.get("class_ids", [])
                    if not class_ids:
                        background_count += 1
                    if record.get("image_mode") == "multi_object":
                        counts["__multi__"] += 1
                        continue
                    for class_id in set(class_ids):
                        class_name = CLASS_NAMES.get(int(class_id))
                        if class_name:
                            counts[class_name] += 1
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            LOGGER.warning("Could not count %s: %s", metadata_path, exc)
    return counts, background_count


def prompt_object_ids(class_ids: list[int]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for class_id in class_ids:
        name = CLASS_NAMES[class_id]
        raw = input(
            f"Nhập ID vật thể vật lý thuộc lớp {name} "
            "(nhiều vật cùng lớp: phân cách bằng dấu phẩy): "
        ).strip()
        ids = [item.strip() for item in raw.split(",") if item.strip()]
        if not ids:
            raise ValueError(f"Chưa có object ID cho lớp {name}; chưa thể chụp.")
        result[name] = ids
    return result


def main() -> int:
    args = parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if args.interval_seconds <= 0:
        raise ValueError("--interval-seconds must be > 0")
    if not 0 <= args.min_hash_distance <= 64:
        raise ValueError("--min-hash-distance must be in [0,64]")
    if not 0 <= args.jpeg_quality <= 100:
        raise ValueError("--jpeg-quality must be in [0,100]")

    config = load_config(args.config)
    backend_name = str(config.get("backend", "dshow"))
    backend = choose_backend(backend_name)
    width = int(config.get("requested_width", 1280))
    height = int(config.get("requested_height", 720))
    flip_horizontal = bool(config.get("flip_horizontal", False))

    session_id = safe_session_id(
        args.session_id or datetime.now().strftime("%Y%m%d_%H%M%S")
    )
    camera_index = args.camera_index
    camera = open_source(args, config)

    session_dir = args.output_root / session_id
    if session_dir.exists():
        camera.release()
        raise FileExistsError(f"Session already exists: {session_dir}; choose a new --session-id")
    images_dir = session_dir / "images"
    images_dir.mkdir(parents=True, exist_ok=False)
    metadata_path = session_dir / "metadata.jsonl"
    session_metadata = {
        "session_id": session_id,
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "camera_index_confirmed_by_user": camera_index,
        "camera_backend": backend_name,
        "requested_resolution": [width, height],
        "flip_horizontal": flip_horizontal,
        "class_map": {str(key): value for key, value in CLASS_NAMES.items()},
        "metadata_schema": 1,
        "annotation_status": "raw_unannotated",
    }
    with (session_dir / "session.json").open("w", encoding="utf-8") as file:
        json.dump(session_metadata, file, ensure_ascii=False, indent=2)

    all_hashes = read_hash_history(args.output_root)
    session_counts: Counter[str] = Counter()
    dataset_counts, background_total = count_dataset(args.output_root)
    for record in read_session_records(metadata_path):
        if record.get("image_mode") == "multi_object":
            session_counts["__multi__"] += 1
            continue
        for class_id in set(record.get("class_ids", [])):
            session_counts[CLASS_NAMES[int(class_id)]] += 1

    capture_mode = "single"
    capture_group_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    selected_classes = {0}
    active_class = 0
    object_ids = {name: [name] for name in NAMES}
    background_mode = False
    automatic = False
    session_background = 0
    frame_number = 0
    last_capture_time = 0.0
    last_message = "Select traffic class 1-9; X capture"
    window_name = "AI-Robotics dataset collection — q to quit"
    LOGGER.info("Session %s | camera index %s | output %s", session_id, camera_index, session_dir)
    LOGGER.info("Keys: 1-9 class, X manual capture, A auto (%.1fs), N new object session, I IDs, M multi, B background, Q quit", args.interval_seconds)

    def capture_frame(frame: np.ndarray, trigger: str) -> None:
        nonlocal frame_number, last_message, background_total, session_background
        raw, age, sequence = camera.latest()
        if raw is None or age > 3 or not np.any(raw):
            last_message = "Capture skipped: no fresh valid camera frame"
            return
        frame = raw  # source pixels only, never the annotated preview
        if background_mode:
            class_ids: list[int] = []
            ids_by_class: dict[str, list[str]] = {}
            image_mode = "background"
        else:
            class_ids = list(CLASS_NAMES) if capture_mode == "multi" else sorted(selected_classes)
            missing = [CLASS_NAMES[cid] for cid in class_ids if CLASS_NAMES[cid] not in object_ids]
            if not class_ids:
                last_message = "Set object IDs with i before capturing: " + ", ".join(missing)
                LOGGER.warning(last_message)
                return
            ids_by_class = {CLASS_NAMES[cid]: object_ids[CLASS_NAMES[cid]] for cid in class_ids}
            image_mode = "multi_object" if capture_mode == "multi" else "single_object"

        frame_for_save = cv2.flip(frame, 1) if flip_horizontal else frame
        digest = average_hash(frame_for_save)
        if args.min_hash_distance:
            distances = [hash_distance(digest, old) for old in all_hashes]
            nearest = min(distances, default=64)
            if nearest < args.min_hash_distance:
                last_message = f"Skipped near-duplicate (hash distance {nearest})"
                LOGGER.info(last_message)
                return

        frame_number += 1
        timestamp = datetime.now().astimezone().isoformat(timespec="milliseconds")
        filename = f"frame_{frame_number:06d}_{datetime.now().strftime('%H%M%S_%f')[:-3]}.jpg"
        image_path = images_dir / filename
        ok = cv2.imwrite(
            str(image_path), frame_for_save,
            [cv2.IMWRITE_JPEG_QUALITY, args.jpeg_quality],
        )
        if not ok:
            frame_number -= 1
            last_message = "Image save failed"
            LOGGER.error("%s: %s", last_message, image_path)
            return

        record = {
            "image": f"images/{filename}",
            "captured_at": timestamp,
            "session_id": session_id,
            "capture_group_id": capture_group_id,
            "camera_index": camera_index,
            "camera_source": args.source or config.get("source"),
            "camera_url": args.url or config.get("url"),
            "capture_trigger": trigger,
            "image_mode": image_mode,
            "class_ids": class_ids,
            "object_ids_by_class": ids_by_class,
            "average_hash": digest,
            "resolution": [int(frame_for_save.shape[1]), int(frame_for_save.shape[0])],
            "annotation_status": "raw_unannotated",
        }
        try:
            with metadata_path.open("a", encoding="utf-8") as file:
                file.write(json.dumps(record, ensure_ascii=False) + "\n")
                file.flush()
            all_hashes.append(digest)
        except OSError:
            image_path.unlink(missing_ok=True)
            frame_number -= 1
            raise

        for class_id in ([] if image_mode == "multi_object" else class_ids):
            session_counts[CLASS_NAMES[class_id]] += 1
            dataset_counts[CLASS_NAMES[class_id]] += 1
        if image_mode == "multi_object":
            session_counts["__multi__"] += 1
            dataset_counts["__multi__"] += 1
        if not class_ids:
            background_total += 1
            session_background += 1
        counts_text = " ".join(
            f"{CLASS_NAMES[cid]}:{session_counts[CLASS_NAMES[cid]]}"
            for cid in CLASS_NAMES
        )
        last_message = f"Saved {filename} | session {counts_text} | bg:{session_background}"
        LOGGER.info("%s", last_message)

    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.createTrackbar("Interval x0.1s", window_name, max(1,round(args.interval_seconds*10)), 100, lambda _: None)
    cv2.createTrackbar("Duplicate distance", window_name, args.min_hash_distance, 64, lambda _: None)
    try:
        while True:
            args.interval_seconds=max(1,cv2.getTrackbarPos("Interval x0.1s",window_name))/10
            args.min_hash_distance=cv2.getTrackbarPos("Duplicate distance",window_name)
            frame, frame_age, sequence = camera.latest()
            if frame is None:
                # Before the first valid frame, show a single waiting screen.
                canvas=np.full((480,640,3),40,dtype=np.uint8)
                cv2.putText(canvas,camera.status[:80],(10,40),cv2.FONT_HERSHEY_SIMPLEX,.5,(0,255,255),1)
                cv2.imshow(window_name,canvas)
                if cv2.waitKey(30)&255 in (27,ord("q")):break
                continue
            display_frame = cv2.flip(frame, 1) if flip_horizontal else frame.copy()
            now = time.monotonic()
            if automatic and frame_age <= 3 and now - last_capture_time >= args.interval_seconds:
                capture_frame(frame, "automatic")
                last_capture_time = now

            class_text = (
                "BACKGROUND" if background_mode else
                ("MULTI: scan all configured classes"
                 if capture_mode == "multi" else f"{active_class}:{CLASS_NAMES[active_class]}")
            )
            cv2.putText(display_frame, f"Session: {session_id} | Sample: {capture_group_id[-10:]} | Camera: {camera_index}",
                        (12, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            cv2.putText(display_frame, f"Mode: {class_text} | Auto: {automatic}",
                        (12, 52), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            counts_text = " ".join(
                f"{CLASS_NAMES[cid]} {session_counts[CLASS_NAMES[cid]]}"
                for cid in CLASS_NAMES
            )
            cv2.putText(display_frame, f"Session images: {counts_text} | MULTI {session_counts['__multi__']} | BG {session_background}",
                        (12, 79), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)
            total_text = " ".join(f"{CLASS_NAMES[cid]}:{dataset_counts[CLASS_NAMES[cid]]}" for cid in CLASS_NAMES)
            cv2.putText(display_frame, f"All sessions: {total_text} | MULTI {dataset_counts['__multi__']} | BG {background_total}",
                        (12, 105), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (0, 255, 255), 1)
            cv2.putText(display_frame, last_message[:110],
                        (12, 131), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 255, 255), 1)
            cv2.putText(display_frame,
                        "1-9 class | X photo | A auto | N new sample | I IDs | M multi | B background | Q quit",
                        (12, display_frame.shape[0] - 18),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 255, 255), 1)
            cv2.putText(display_frame, f"{camera.status} {frame.shape[1]}x{frame.shape[0]} RX FPS {camera.fps if frame_age <= 3 else 0:.1f} age {frame_age:.1f}s", (12,155),cv2.FONT_HERSHEY_SIMPLEX,.5,(0,255,255),1)
            cv2.imshow(window_name, display_frame)

            key = cv2.waitKey(15) & 0xFF
            if ord("1") <= key <= ord("1") + len(CLASS_NAMES) - 1:
                active_class = key - ord("1")
                background_mode = False
                if capture_mode == "single":
                    selected_classes = {active_class}
                elif active_class in selected_classes:
                    selected_classes.remove(active_class)
                else:
                    selected_classes.add(active_class)
                last_message = f"Selected {active_class}: {CLASS_NAMES[active_class]}"
            elif key in (ord("m"), ord("M")):
                background_mode = False
                if capture_mode == "single":
                    capture_mode = "multi"
                    selected_classes = set(CLASS_NAMES)
                else:
                    capture_mode = "single"
                    selected_classes = {active_class}
                last_message = "Multi-object mode: use 1-9 to toggle visible classes"
            elif key in (ord("b"), ord("B")):
                background_mode = True
                selected_classes.clear()
                last_message = "Background mode: frames will have no object class"
            elif key in (ord("n"), ord("N")):
                automatic = False
                object_ids = {name: [name] for name in NAMES}
                capture_group_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                background_mode = False
                selected_classes = {active_class}
                last_message = f"New object session {capture_group_id}; press i to assign physical object ID"
            elif key in (ord("i"), ord("I")):
                background_mode = False
                try:
                    object_ids.update(prompt_object_ids(sorted(selected_classes)))
                    last_message = "Object IDs updated"
                except ValueError as exc:
                    last_message = str(exc)
                    LOGGER.warning("%s", exc)
            elif key in (ord("x"), ord("X"), ord("c"), ord("C")):
                capture_frame(frame, "manual")
                last_capture_time = time.monotonic()
            elif key in (ord("a"), ord("A")):
                automatic = not automatic
                last_capture_time = time.monotonic()
                last_message = f"Automatic capture {'ON' if automatic else 'OFF'}"
            elif key in (ord("q"), ord("Q"), 27):
                break
            elif key in (ord("h"), ord("H")):
                LOGGER.info("Hotkeys: 1-9 class; X photo; A auto; N new object session; I object IDs; M multi; B background; Q quit")

    except KeyboardInterrupt:
        LOGGER.info("Collection interrupted.")
    finally:
        camera.release()
        cv2.destroyAllWindows()
        LOGGER.info("Camera released; no motor or servo command was sent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
