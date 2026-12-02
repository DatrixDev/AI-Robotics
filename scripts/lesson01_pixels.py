"""Lesson 1: inspect and edit a pixel in an OpenCV BGR image."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
from typing import Sequence

import cv2
import numpy as np


LOGGER = logging.getLogger("lesson01")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
MAX_STARTUP_BLACK_FRAMES = 10


def make_demo_image() -> np.ndarray:
    """Create a known BGR image so the exercise works without a camera/file."""
    image = np.zeros((240, 320, 3), dtype=np.uint8)
    image[:] = (30, 30, 30)
    image[40:120, 40:120] = (0, 0, 255)  # red in BGR order
    image[40:120, 160:240] = (0, 255, 0)  # green in BGR order
    image[150:210, 100:220] = (255, 0, 0)  # blue in BGR order
    return image


def load_bgr_image(image_path: Path) -> np.ndarray:
    """Load an image using OpenCV's default three-channel BGR representation."""
    image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    if image is None:
        raise FileNotFoundError(f"OpenCV could not read image: {image_path}")
    return image


def capture_one_frame(
    camera_index: int,
    requested_width: int | None,
    requested_height: int | None,
    backend_name: str,
) -> np.ndarray:
    """Read one frame from a requested camera index and always release it."""
    backends = {"auto": cv2.CAP_ANY, "dshow": cv2.CAP_DSHOW, "msmf": cv2.CAP_MSMF}
    if backend_name not in backends:
        raise ValueError("camera backend must be one of: auto, dshow, msmf")
    camera = cv2.VideoCapture(camera_index, backends[backend_name])
    try:
        if not camera.isOpened():
            raise RuntimeError(f"Could not open camera index {camera_index}")
        if requested_width is not None and requested_width <= 0:
            raise ValueError("camera width must be a positive integer")
        if requested_height is not None and requested_height <= 0:
            raise ValueError("camera height must be a positive integer")
        if requested_width is not None:
            camera.set(cv2.CAP_PROP_FRAME_WIDTH, requested_width)
        if requested_height is not None:
            camera.set(cv2.CAP_PROP_FRAME_HEIGHT, requested_height)
        last_frame: np.ndarray | None = None
        for _ in range(MAX_STARTUP_BLACK_FRAMES + 1):
            ok, frame = camera.read()
            if not ok or frame is None:
                continue
            last_frame = frame
            if np.any(frame):
                return frame
        if last_frame is None:
            raise RuntimeError(f"Camera index {camera_index} opened but returned no frame")
        LOGGER.warning("Camera returned only black frames during warm-up")
        return last_frame
    finally:
        camera.release()


def describe_and_edit_pixel(
    image: np.ndarray, x: int, y: int
) -> tuple[np.ndarray, tuple[int, int, int], tuple[int, int, int]]:
    """Report an (x, y) pixel and mark that location red in a separate image."""
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError(f"Expected an HxWx3 color image, got shape {image.shape}")

    height, width, channels = image.shape
    if not (0 <= x < width and 0 <= y < height):
        raise ValueError(f"Pixel (x={x}, y={y}) is outside width={width}, height={height}")

    # NumPy indexes rows first: image[y, x] means row y, column x.
    bgr_pixel = tuple(int(value) for value in image[y, x])
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    rgb_pixel = tuple(int(value) for value in rgb_image[y, x])

    edited = image.copy()
    edited[y, x] = (0, 0, 255)  # BGR=(0,0,255) is red, not blue.
    LOGGER.info("shape=(height=%d, width=%d, channels=%d), dtype=%s", height, width, channels, image.dtype)
    LOGGER.info("pixel at (x=%d, y=%d): BGR=%s, RGB=%s", x, y, bgr_pixel, rgb_pixel)
    return edited, bgr_pixel, rgb_pixel


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--image", type=Path, help="Path to a still image")
    source.add_argument("--camera-index", type=int, help="Camera index to capture one frame from")
    source.add_argument("--demo", action="store_true", help="Use a generated test image")
    parser.add_argument("--pixel-x", type=int, default=80, help="Pixel column (x), default: 80")
    parser.add_argument("--pixel-y", type=int, default=80, help="Pixel row (y), default: 80")
    parser.add_argument("--camera-width", type=int, help="Requested camera frame width")
    parser.add_argument("--camera-height", type=int, help="Requested camera frame height")
    parser.add_argument(
        "--camera-backend", choices=("auto", "dshow", "msmf"), default="dshow",
        help="OpenCV capture backend (Windows default: dshow)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "outputs" / "lesson01_pixel_modified.png",
        help="Where to save a copy with the selected pixel changed",
    )
    parser.add_argument("--headless", action="store_true", help="Save output without opening GUI windows")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = parse_args(argv)

    try:
        if args.image is not None:
            image = load_bgr_image(args.image)
        elif args.camera_index is not None:
            image = capture_one_frame(
                args.camera_index, args.camera_width, args.camera_height, args.camera_backend
            )
        else:
            image = make_demo_image()

        edited, _, _ = describe_and_edit_pixel(image, args.pixel_x, args.pixel_y)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        if not cv2.imwrite(str(args.output), edited):
            raise OSError(f"OpenCV could not write output image: {args.output}")
        LOGGER.info("Saved edited copy to %s", args.output.resolve())

        if not args.headless:
            cv2.imshow("Original image (OpenCV BGR)", image)
            cv2.imshow("Edited copy: selected pixel is red", edited)
            cv2.waitKey(0)
            cv2.destroyAllWindows()
    except (FileNotFoundError, OSError, RuntimeError, ValueError, cv2.error) as error:
        LOGGER.error("%s", error)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
