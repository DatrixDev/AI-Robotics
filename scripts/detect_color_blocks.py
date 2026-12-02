"""Live HSV color segmentation for red, green, blue and yellow regions."""

from __future__ import annotations

import argparse
import logging
import platform
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

import cv2
import numpy as np
import yaml


LOGGER = logging.getLogger("color_segmentation")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
MAX_STARTUP_BLACK_FRAMES = 10


@dataclass(frozen=True)
class ColorRegion:
    """One connected thresholded region, measured in image pixels."""

    color: str
    bbox_xywh: tuple[int, int, int, int]
    centroid_xy: tuple[int, int]
    area_px: float


def read_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as file:
        data = yaml.safe_load(file)
    if not isinstance(data, dict):
        raise ValueError(f"Expected a YAML mapping in {path}")
    return data


def make_demo_frame() -> np.ndarray:
    """Generate known-color regions for checking thresholds without a camera."""
    frame = np.full((480, 640, 3), 45, dtype=np.uint8)
    cv2.rectangle(frame, (45, 70), (165, 190), (0, 0, 255), -1)
    cv2.rectangle(frame, (45, 260), (165, 380), (0, 0, 255), -1)
    cv2.circle(frame, (265, 130), 60, (0, 255, 0), -1)
    cv2.circle(frame, (265, 320), 60, (0, 255, 0), -1)
    cv2.rectangle(frame, (365, 70), (485, 190), (255, 0, 0), -1)
    cv2.rectangle(frame, (365, 260), (485, 380), (255, 0, 0), -1)
    cv2.rectangle(frame, (515, 70), (615, 190), (0, 255, 255), -1)
    cv2.rectangle(frame, (515, 260), (615, 380), (0, 255, 255), -1)
    return frame


def _validate_hsv_triplet(values: Any, name: str) -> np.ndarray:
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError(f"{name} must be a list of three HSV values")
    limits = (179, 255, 255)
    numbers = [int(value) for value in values]
    if any(value < 0 or value > limit for value, limit in zip(numbers, limits)):
        raise ValueError(f"{name} values must be in H=0..179, S/V=0..255")
    return np.array(numbers, dtype=np.uint8)


def segment_color_regions(
    frame_bgr: np.ndarray, color_config: dict[str, Any]
) -> tuple[np.ndarray, dict[str, np.ndarray], list[ColorRegion]]:
    """Convert one BGR frame to HSV, threshold configured colors and annotate blobs."""
    if frame_bgr is None or frame_bgr.ndim != 3 or frame_bgr.shape[2] != 3:
        raise ValueError("Expected a non-empty HxWx3 BGR frame")

    colors = color_config.get("colors")
    minimum_area = float(color_config.get("minimum_contour_area_px", 0))
    if not isinstance(colors, dict) or not colors or minimum_area < 0:
        raise ValueError("Color config needs colors and a non-negative minimum_contour_area_px")

    # OpenCV camera frames are BGR; convert once, then threshold in HSV.
    hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
    annotated = frame_bgr.copy()
    masks: dict[str, np.ndarray] = {}
    regions: list[ColorRegion] = []

    for color_name, settings in colors.items():
        if not isinstance(settings, dict):
            raise ValueError(f"Configuration for {color_name} must be a mapping")
        ranges = settings.get("ranges")
        if not isinstance(ranges, list) or not ranges:
            raise ValueError(f"Configuration for {color_name} needs at least one HSV range")

        # A color may use multiple intervals (red wraps around hue=0).
        mask = np.zeros(hsv.shape[:2], dtype=np.uint8)
        for index, interval in enumerate(ranges):
            lower = _validate_hsv_triplet(interval.get("lower"), f"{color_name}[{index}].lower")
            upper = _validate_hsv_triplet(interval.get("upper"), f"{color_name}[{index}].upper")
            if np.any(lower > upper):
                raise ValueError(f"Lower HSV values exceed upper values for {color_name}[{index}]")
            mask = cv2.bitwise_or(mask, cv2.inRange(hsv, lower, upper))
        masks[color_name] = mask

        # Contours turn white mask components into image-space rectangles.
        contours, _ = cv2.findContours(mask.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        draw_bgr = tuple(int(value) for value in settings.get("draw_bgr", [255, 255, 255]))
        if len(draw_bgr) != 3 or any(value < 0 or value > 255 for value in draw_bgr):
            raise ValueError(f"draw_bgr for {color_name} must contain three values in 0..255")

        for contour in contours:
            area = float(cv2.contourArea(contour))
            if area < minimum_area:
                continue
            x, y, width, height = cv2.boundingRect(contour)
            moments = cv2.moments(contour)
            if moments["m00"] == 0:
                continue
            center_x = int(moments["m10"] / moments["m00"])
            center_y = int(moments["m01"] / moments["m00"])
            region = ColorRegion(
                color=color_name,
                bbox_xywh=(x, y, width, height),
                centroid_xy=(center_x, center_y),
                area_px=area,
            )
            regions.append(region)
            cv2.rectangle(annotated, (x, y), (x + width, y + height), draw_bgr, 2)
            cv2.circle(annotated, (center_x, center_y), 4, draw_bgr, -1)
            cv2.putText(
                annotated,
                f"{color_name} {area:.0f}px2",
                (x, max(18, y - 6)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                draw_bgr,
                2,
                cv2.LINE_AA,
            )

    counts = {name: sum(region.color == name for region in regions) for name in colors}
    summary = "  ".join(f"{name}: {count}" for name, count in counts.items())
    cv2.putText(annotated, summary, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)
    return annotated, masks, regions


def make_mask_panel(masks: dict[str, np.ndarray]) -> np.ndarray:
    """Arrange grayscale masks in a labeled 2-by-2 viewing panel."""
    tiles: list[np.ndarray] = []
    for name, mask in masks.items():
        tile = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
        tile = cv2.resize(tile, (320, 240), interpolation=cv2.INTER_NEAREST)
        cv2.putText(tile, name, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        tiles.append(tile)
    while len(tiles) < 4:
        tiles.append(np.zeros((240, 320, 3), dtype=np.uint8))
    return cv2.vconcat([cv2.hconcat(tiles[:2]), cv2.hconcat(tiles[2:4])])


def open_camera(camera_index: int, camera_config: dict[str, Any]) -> cv2.VideoCapture:
    backend_name = str(camera_config.get("backend", "auto")).lower()
    backends = {
        "auto": cv2.CAP_ANY,
        "dshow": cv2.CAP_DSHOW,
        "msmf": cv2.CAP_MSMF,
    }
    if backend_name not in backends:
        raise ValueError("camera backend must be one of: auto, dshow, msmf")
    if platform.system() != "Windows" and backend_name != "auto":
        raise ValueError("Choose backend: auto on non-Windows systems")

    capture = cv2.VideoCapture(camera_index, backends[backend_name])
    if not capture.isOpened():
        capture.release()
        raise RuntimeError(f"Could not open camera index {camera_index} using {backend_name}")
    width = int(camera_config.get("requested_width", 640))
    height = int(camera_config.get("requested_height", 480))
    capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    return capture


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera-config", type=Path, default=PROJECT_ROOT / "configs" / "camera.yaml")
    parser.add_argument("--color-config", type=Path, default=PROJECT_ROOT / "configs" / "color_thresholds.yaml")
    parser.add_argument("--camera-index", type=int, help="Override camera.yaml; required if config index is null")
    parser.add_argument("--demo", action="store_true", help="Use generated color patches instead of camera")
    parser.add_argument("--headless", action="store_true", help="Process a finite number of frames without GUI")
    parser.add_argument("--max-frames", type=int, help="Stop after N frames; required with --headless")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = parse_args(argv)
    capture: cv2.VideoCapture | None = None
    try:
        camera_config = read_yaml(args.camera_config)
        color_config = read_yaml(args.color_config)
        if args.headless and (args.max_frames is None or args.max_frames <= 0):
            raise ValueError("--headless requires --max-frames with a positive integer")

        if args.demo:
            frames = [make_demo_frame()]
            camera_index = None
        else:
            camera_index = args.camera_index if args.camera_index is not None else camera_config.get("index")
            if camera_index is None:
                raise ValueError("No camera selected: pass --camera-index N or set index in camera.yaml")
            capture = open_camera(int(camera_index), camera_config)
            LOGGER.info("Opened camera index %d; press q (or Esc) to quit", camera_index)
            frames = None

        processed = 0
        warned_black_frame = False
        consecutive_black_frames = 0
        while args.max_frames is None or processed < args.max_frames:
            if frames is not None:
                if processed >= len(frames):
                    break
                frame = frames[processed]
            else:
                assert capture is not None
                ok, frame = capture.read()
                if not ok or frame is None:
                    LOGGER.error("Camera stopped returning frames")
                    return 1

            if not np.any(frame):
                consecutive_black_frames += 1
                if consecutive_black_frames <= MAX_STARTUP_BLACK_FRAMES:
                    # Some webcams need a few reads to initialize exposure/streaming.
                    continue
                if not warned_black_frame:
                    LOGGER.warning(
                        "Camera is still returning all-black frames. Check the selected camera, "
                        "lens obstruction, and whether another application is using it."
                    )
                    warned_black_frame = True
            else:
                consecutive_black_frames = 0
                warned_black_frame = False

            annotated, masks, regions = segment_color_regions(frame, color_config)
            processed += 1
            if args.headless:
                if args.demo or processed == args.max_frames:
                    counts = {name: sum(region.color == name for region in regions) for name in masks}
                    LOGGER.info("frame=%d shape=%s detected_regions=%s", processed, frame.shape, counts)
                continue

            cv2.imshow("Live camera: HSV color regions", annotated)
            cv2.imshow("Threshold masks: white pixels pass the HSV range", make_mask_panel(masks))
            key = cv2.waitKey(0 if frames is not None else 1) & 0xFF
            if key in (ord("q"), 27):
                break

    except (OSError, RuntimeError, ValueError, yaml.YAMLError, cv2.error) as error:
        LOGGER.error("%s", error)
        return 1
    finally:
        if capture is not None:
            capture.release()
        cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
