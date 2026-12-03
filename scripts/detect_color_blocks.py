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


def apply_morphology(mask: np.ndarray, settings: dict[str, Any]) -> np.ndarray:
    """Clean a binary mask using configurable opening then closing."""
    kernel_size = int(settings.get("kernel_size", 5))
    if kernel_size < 1 or kernel_size % 2 == 0:
        raise ValueError("morphology.kernel_size must be a positive odd integer")
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel_size, kernel_size))
    iterations = int(settings.get("iterations", 1))
    if iterations < 1:
        raise ValueError("morphology.iterations must be at least 1")

    # Opening removes small foreground specks; closing fills small holes/gaps.
    opened = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=iterations)
    return cv2.morphologyEx(opened, cv2.MORPH_CLOSE, kernel, iterations=iterations)


def inspect_contour_shape(contour: np.ndarray) -> tuple[float, float, int]:
    """Return circularity, aspect ratio, and polygon vertex count for inspection."""
    area = float(cv2.contourArea(contour))
    perimeter = float(cv2.arcLength(contour, True))
    _, _, width, height = cv2.boundingRect(contour)
    circularity = (4.0 * np.pi * area / (perimeter * perimeter)) if perimeter > 0 else 0.0
    aspect_ratio = width / height if height > 0 else 0.0
    approximation = cv2.approxPolyDP(contour, 0.02 * perimeter, True)
    return circularity, aspect_ratio, len(approximation)


def segment_color_regions(
    frame_bgr: np.ndarray,
    color_config: dict[str, Any],
    trackbar_values: dict[str, int] | None = None,
) -> tuple[np.ndarray, dict[str, np.ndarray], dict[str, np.ndarray], list[ColorRegion]]:
    """Convert one BGR frame to HSV, threshold configured colors and annotate blobs."""
    if frame_bgr is None or frame_bgr.ndim != 3 or frame_bgr.shape[2] != 3:
        raise ValueError("Expected a non-empty HxWx3 BGR frame")

    colors = color_config.get("colors")
    minimum_area = float(color_config.get("minimum_contour_area_px", 0))
    maximum_area = float(color_config.get("maximum_contour_area_px", float("inf")))
    morphology_settings = color_config.get("morphology", {})
    if not isinstance(morphology_settings, dict):
        raise ValueError("morphology settings must be a mapping")
    minimum_circularity = float(color_config.get("minimum_circularity", 0.0))
    aspect_ratio_range = color_config.get("aspect_ratio_range", [0.0, float("inf")])
    if not isinstance(aspect_ratio_range, list) or len(aspect_ratio_range) != 2:
        raise ValueError("aspect_ratio_range must contain [minimum, maximum]")
    minimum_aspect, maximum_aspect = (float(v) for v in aspect_ratio_range)
    if minimum_area < 0 or maximum_area < minimum_area:
        raise ValueError("Contour area limits are invalid")
    if not 0.0 <= minimum_circularity <= 1.0 or minimum_aspect < 0 or maximum_aspect < minimum_aspect:
        raise ValueError("Shape filter limits are invalid")
    if not isinstance(colors, dict) or not colors or minimum_area < 0:
        raise ValueError("Color config needs colors and a non-negative minimum_contour_area_px")

    # OpenCV camera frames are BGR; convert once, then threshold in HSV.
    hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
    annotated = frame_bgr.copy()
    masks: dict[str, np.ndarray] = {}
    cleaned_masks: dict[str, np.ndarray] = {}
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
            if trackbar_values and color_name == trackbar_values.get("color"):
                lower = np.array([trackbar_values[f"lower_{channel}"] for channel in "hsv"], dtype=np.uint8)
                upper = np.array([trackbar_values[f"upper_{channel}"] for channel in "hsv"], dtype=np.uint8)
                # Red wraps around hue=0 and therefore keeps its two configured H bands.
                if len(ranges) > 1:
                    red_ranges = [
                        (np.array([0, lower[1], lower[2]], dtype=np.uint8), upper),
                        (np.array([lower[0], lower[1], lower[2]], dtype=np.uint8), np.array([179, upper[1], upper[2]], dtype=np.uint8)),
                    ]
                    interval_mask = np.zeros(hsv.shape[:2], dtype=np.uint8)
                    for red_lower, red_upper in red_ranges:
                        if np.all(red_lower <= red_upper):
                            interval_mask = cv2.bitwise_or(interval_mask, cv2.inRange(hsv, red_lower, red_upper))
                    mask = cv2.bitwise_or(mask, interval_mask)
                    break
            if np.any(lower > upper):
                raise ValueError(f"Lower HSV values exceed upper values for {color_name}[{index}]")
            mask = cv2.bitwise_or(mask, cv2.inRange(hsv, lower, upper))
        masks[color_name] = mask
        cleaned_mask = apply_morphology(mask, morphology_settings)
        cleaned_masks[color_name] = cleaned_mask

        # Contours turn white mask components into image-space rectangles.
        contours, _ = cv2.findContours(cleaned_mask.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        draw_bgr = tuple(int(value) for value in settings.get("draw_bgr", [255, 255, 255]))
        if len(draw_bgr) != 3 or any(value < 0 or value > 255 for value in draw_bgr):
            raise ValueError(f"draw_bgr for {color_name} must contain three values in 0..255")

        for contour in contours:
            area = float(cv2.contourArea(contour))
            circularity, aspect_ratio, vertices = inspect_contour_shape(contour)
            if (
                area < minimum_area
                or area > maximum_area
                or circularity < minimum_circularity
                or not minimum_aspect <= aspect_ratio <= maximum_aspect
            ):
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
                f"{color_name} {area:.0f}px2 c={circularity:.2f} v={vertices}",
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
    return annotated, masks, cleaned_masks, regions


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


def make_comparison_panel(
    frame_bgr: np.ndarray,
    annotated: np.ndarray,
    raw_masks: dict[str, np.ndarray],
    cleaned_masks: dict[str, np.ndarray],
) -> np.ndarray:
    """Show raw and cleaned mask columns alongside the annotated live frame."""
    raw_panel = make_mask_panel(raw_masks)
    cleaned_panel = make_mask_panel(cleaned_masks)
    height = min(frame_bgr.shape[0], raw_panel.shape[0], cleaned_panel.shape[0])
    width = max(1, int(frame_bgr.shape[1] * height / frame_bgr.shape[0]))
    original = cv2.resize(frame_bgr, (width, height))
    result = cv2.resize(annotated, (width, height))
    mask_panels = cv2.hconcat([raw_panel, cleaned_panel])
    mask_panels = cv2.resize(mask_panels, (2 * width, height), interpolation=cv2.INTER_NEAREST)
    cv2.putText(original, "ORIGINAL", (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    cv2.putText(result, "CLEANED + FILTERED", (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    cv2.putText(raw_panel, "RAW HSV MASKS", (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    cv2.putText(cleaned_panel, "MORPHOLOGY MASKS", (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    top_row = cv2.hconcat([original, result])
    return cv2.vconcat([top_row, mask_panels])


def create_hsv_trackbars(color_config: dict[str, Any]) -> tuple[str, str]:
    """Create one color selector and six HSV threshold controls."""
    window = "HSV threshold controls (selected color)"
    cv2.namedWindow(window, cv2.WINDOW_NORMAL)
    names = list(color_config["colors"])
    cv2.createTrackbar("color index", window, 0, len(names) - 1, lambda _: None)
    color = names[0]
    first = color_config["colors"][color]["ranges"][0]
    for name, value, maximum in zip(
        ("lower H", "lower S", "lower V", "upper H", "upper S", "upper V"),
        [*first["lower"], *first["upper"]],
        (179, 255, 255, 179, 255, 255),
    ):
        cv2.createTrackbar(name, window, int(value), maximum, lambda _: None)
    return window, color


def read_trackbar_values(window: str, color_config: dict[str, Any]) -> dict[str, int | str]:
    names = list(color_config["colors"])
    selected = cv2.getTrackbarPos("color index", window)
    color = names[min(selected, len(names) - 1)]
    values: dict[str, int | str] = {"color": color}
    for key, trackbar in zip(
        ("lower_h", "lower_s", "lower_v", "upper_h", "upper_s", "upper_v"),
        ("lower H", "lower S", "lower V", "upper H", "upper S", "upper V"),
    ):
        values[key] = cv2.getTrackbarPos(trackbar, window)
    return values


def open_camera(
    camera_index: int,
    camera_config: dict[str, Any],
    show_camera_settings: bool = False,
) -> cv2.VideoCapture:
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
    width_set = capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    height_set = capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    LOGGER.info(
        "Camera backend=%s; requested=%dx%d (width_set=%s height_set=%s); reported=%gx%g",
        backend_name,
        width,
        height,
        width_set,
        height_set,
        capture.get(cv2.CAP_PROP_FRAME_WIDTH),
        capture.get(cv2.CAP_PROP_FRAME_HEIGHT),
    )

    # OpenCV uses -1/False for properties the backend does not expose. Try the
    # smallest common zoom request, but never claim it changed the optics unless
    # the driver accepted it and returns a valid zoom value.
    zoom_before = capture.get(cv2.CAP_PROP_ZOOM)
    zoom_requested = float(camera_config.get("minimum_zoom", 0))
    zoom_set = capture.set(cv2.CAP_PROP_ZOOM, zoom_requested)
    zoom_after = capture.get(cv2.CAP_PROP_ZOOM)
    if zoom_before < 0 or not zoom_set or zoom_after < 0:
        LOGGER.warning(
            "Camera backend does not expose CAP_PROP_ZOOM (before=%g set=%s after=%g); "
            "no digital zoom change was made.",
            zoom_before,
            zoom_set,
            zoom_after,
        )
    else:
        LOGGER.info("Camera zoom requested=%g reported=%g", zoom_requested, zoom_after)

    if show_camera_settings:
        if backend_name != "dshow":
            LOGGER.warning("--camera-settings is available only with backend: dshow")
        elif not capture.set(cv2.CAP_PROP_SETTINGS, 1):
            LOGGER.warning("DirectShow driver settings dialog is not available")
        else:
            LOGGER.info("Opened DirectShow camera property dialog")
    return capture


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera-config", type=Path, default=PROJECT_ROOT / "configs" / "camera.yaml")
    parser.add_argument("--color-config", type=Path, default=PROJECT_ROOT / "configs" / "color_thresholds.yaml")
    parser.add_argument("--camera-index", type=int, help="Override camera.yaml; required if config index is null")
    parser.add_argument("--demo", action="store_true", help="Use generated color patches instead of camera")
    parser.add_argument("--headless", action="store_true", help="Process a finite number of frames without GUI")
    parser.add_argument("--max-frames", type=int, help="Stop after N frames; required with --headless")
    parser.add_argument("--no-trackbars", action="store_true", help="Use YAML thresholds only")
    parser.add_argument(
        "--camera-settings",
        action="store_true",
        help="Open the DirectShow camera driver's properties dialog",
    )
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
            capture = open_camera(int(camera_index), camera_config, args.camera_settings)
            LOGGER.info("Opened camera index %d; press q (or Esc) to quit", camera_index)
            frames = None

        processed = 0
        trackbar_window: str | None = None
        if not args.headless and not args.no_trackbars:
            trackbar_window, _ = create_hsv_trackbars(color_config)
        previous_trackbar_color: str | None = None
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
                if camera_config.get("flip_horizontal", False):
                    # Correct a mirrored webcam preview before vision runs.
                    # Detection and centroid calculations then use the displayed image coordinates.
                    frame = cv2.flip(frame, 1)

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

            trackbar_values = read_trackbar_values(trackbar_window, color_config) if trackbar_window else None
            if trackbar_window and trackbar_values:
                selected_color = str(trackbar_values["color"])
                if selected_color != previous_trackbar_color:
                    selected_settings = color_config["colors"][selected_color]["ranges"][0]
                    for label, value in zip(
                        ("lower H", "lower S", "lower V", "upper H", "upper S", "upper V"),
                        [*selected_settings["lower"], *selected_settings["upper"]],
                    ):
                        cv2.setTrackbarPos(label, trackbar_window, int(value))
                    previous_trackbar_color = selected_color
                trackbar_values = read_trackbar_values(trackbar_window, color_config)
            annotated, masks, cleaned_masks, regions = segment_color_regions(frame, color_config, trackbar_values)
            processed += 1
            if args.headless:
                if args.demo or processed == args.max_frames:
                    counts = {name: sum(region.color == name for region in regions) for name in masks}
                    LOGGER.info("frame=%d shape=%s detected_regions=%s", processed, frame.shape, counts)
                continue

            cv2.imshow("Lesson 1C: raw vs cleaned masks", make_comparison_panel(frame, annotated, masks, cleaned_masks))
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
