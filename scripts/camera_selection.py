"""Camera index selection with a live preview; never assumes a particular device index."""
from __future__ import annotations

import logging

import cv2
import numpy as np

LOGGER = logging.getLogger(__name__)


def open_camera(
    index: int,
    backend: int,
    width: int,
    height: int,
) -> cv2.VideoCapture:
    capture = cv2.VideoCapture(index, backend)
    if not capture.isOpened():
        capture.release()
        raise RuntimeError(f"Could not open camera index {index}")
    capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    ok, _ = capture.read()
    if not ok:
        capture.release()
        raise RuntimeError(f"Camera index {index} opened but returned no frame")
    return capture


def select_camera(
    backend: int,
    width: int,
    height: int,
    max_index: int = 9,
) -> tuple[int, cv2.VideoCapture]:
    """Probe camera indexes and let the user select by observing each live preview.

    Controls: n/right arrow = next device, p/left arrow = previous,
    Enter = confirm current device, q/Esc = cancel.
    """
    candidates: dict[int, cv2.VideoCapture] = {}
    for index in range(max_index + 1):
        capture = cv2.VideoCapture(index, backend)
        if not capture.isOpened():
            capture.release()
            continue
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        ok, _ = capture.read()
        if ok:
            candidates[index] = capture
        else:
            capture.release()

    if not candidates:
        raise RuntimeError(
            f"No camera produced a frame for indexes 0..{max_index}. "
            "Check the USB connection and camera permissions."
        )

    indexes = sorted(candidates)
    selected_position = 0
    title = "Camera selection: n/p to browse, Enter to choose, q to cancel"
    try:
        while True:
            index = indexes[selected_position]
            capture = candidates[index]
            ok, frame = capture.read()
            if not ok:
                canvas = np.zeros((height, width, 3), dtype=np.uint8)
                message = f"Camera {index}: frame read failed"
            else:
                canvas = frame.copy()
                message = (
                    f"Preview index {index} ({selected_position + 1}/{len(indexes)})"
                )
            cv2.putText(
                canvas, message, (12, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2,
            )
            cv2.putText(
                canvas, "Confirm only after visually identifying the C270",
                (12, 62), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2,
            )
            cv2.imshow(title, canvas)
            key = cv2.waitKey(30) & 0xFF
            if key in (ord("n"), 83):
                selected_position = (selected_position + 1) % len(indexes)
            elif key in (ord("p"), 81):
                selected_position = (selected_position - 1) % len(indexes)
            elif key in (10, 13):
                chosen = indexes[selected_position]
                for other_index, other_capture in candidates.items():
                    if other_index != chosen:
                        other_capture.release()
                cv2.destroyWindow(title)
                LOGGER.info("User selected camera index %s", chosen)
                return chosen, candidates[chosen]
            elif key in (ord("q"), 27):
                raise KeyboardInterrupt("Camera selection cancelled")
    except BaseException:
        for capture in candidates.values():
            capture.release()
        cv2.destroyWindow(title)
        raise
