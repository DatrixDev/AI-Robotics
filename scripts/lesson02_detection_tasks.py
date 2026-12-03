"""Visualize the output difference between four core vision tasks."""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[1]
IMAGE_SIZE = (640, 400)


def make_scene() -> tuple[np.ndarray, dict[str, tuple[int, int, int, int]]]:
    """Create one simple scene and return boxes as (xmin, ymin, xmax, ymax)."""
    image = np.full((IMAGE_SIZE[1], IMAGE_SIZE[0], 3), 238, dtype=np.uint8)
    boxes = {
        "box": (75, 130, 260, 305),
        "bottle": (270, 95, 365, 315),
        "ball": (440, 175, 565, 300),
    }
    # Box: rectangular body with a visible top face.
    cv2.rectangle(image, (75, 155), (220, 305), (40, 150, 70), -1)
    cv2.fillPoly(image, [np.array([[75, 155], [115, 130], [260, 130], [220, 155]])], (60, 180, 90))
    # Bottle: cap, neck and body are separate parts of the same object.
    cv2.rectangle(image, (300, 95), (338, 132), (190, 100, 20), -1)
    cv2.rectangle(image, (290, 130), (348, 165), (210, 130, 35), -1)
    cv2.rectangle(image, (270, 158), (365, 315), (225, 160, 55), -1)
    # Ball.
    cv2.circle(image, (502, 238), 63, (40, 60, 220), -1)
    cv2.ellipse(image, (502, 238), (30, 62), 0, 0, 360, (220, 220, 245), 3)
    return image, boxes


def add_title(image: np.ndarray, title: str, subtitle: str) -> np.ndarray:
    panel = image.copy()
    cv2.rectangle(panel, (0, 0), (panel.shape[1], 66), (35, 40, 48), -1)
    cv2.putText(panel, title, (16, 29), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)
    cv2.putText(panel, subtitle, (16, 53), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (220, 225, 230), 1)
    return panel


def draw_box(image: np.ndarray, box: tuple[int, int, int, int], color: tuple[int, int, int], label: str) -> None:
    xmin, ymin, xmax, ymax = box
    cv2.rectangle(image, (xmin, ymin), (xmax, ymax), color, 3)
    label_y = max(82, ymin - 8)
    cv2.putText(image, label, (xmin, label_y), cv2.FONT_HERSHEY_SIMPLEX, 0.58, color, 2)


def build_task_panels() -> np.ndarray:
    scene, boxes = make_scene()

    classification = add_title(scene, "1. IMAGE CLASSIFICATION", "Image-level label; no object location")
    cv2.putText(
        classification,
        "Contains: box, bottle, ball",
        (25, 370),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.85,
        (30, 30, 30),
        2,
    )

    localization = add_title(scene, "2. OBJECT LOCALIZATION", "One selected object + one bounding box")
    draw_box(localization, boxes["bottle"], (0, 110, 235), "bottle")
    cv2.putText(
        localization,
        "xyxy = (270, 95, 365, 315)",
        (25, 370),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.62,
        (30, 30, 30),
        2,
    )

    detection = add_title(scene, "3. OBJECT DETECTION", "Multiple objects + class, box and score")
    draw_box(detection, boxes["box"], (35, 125, 40), "box  0.94")
    draw_box(detection, boxes["bottle"], (0, 110, 235), "bottle  0.91")
    draw_box(detection, boxes["ball"], (20, 20, 220), "ball  0.97")
    cv2.putText(
        detection,
        "Scores shown are illustrative, not model predictions",
        (18, 378),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.46,
        (30, 30, 30),
        1,
    )

    segmentation = add_title(scene, "4. IMAGE SEGMENTATION", "Class or instance label for pixels")
    overlay = segmentation.copy()
    masks = np.zeros(segmentation.shape[:2], dtype=np.uint8)
    cv2.rectangle(masks, (75, 130), (260, 305), 1, -1)
    cv2.rectangle(masks, (270, 95), (365, 315), 2, -1)
    cv2.circle(masks, (502, 238), 63, 3, -1)
    palette = {1: (60, 205, 80), 2: (40, 150, 250), 3: (90, 90, 250)}
    for instance_id, color in palette.items():
        overlay[masks == instance_id] = color
    segmentation = cv2.addWeighted(segmentation, 0.55, overlay, 0.45, 0)
    cv2.putText(
        segmentation,
        "Colored pixels mark regions/masks rather than only rectangles",
        (18, 378),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.46,
        (30, 30, 30),
        1,
    )

    top = cv2.hconcat([classification, localization])
    bottom = cv2.hconcat([detection, segmentation])
    return cv2.vconcat([top, bottom])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--headless", action="store_true", help="Save the visualizer without opening a window")
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "outputs" / "lesson02_detection_tasks.png",
        help="Output image path in headless mode",
    )
    args = parser.parse_args()
    image = build_task_panels()

    if args.headless:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        if not cv2.imwrite(str(args.output), image):
            raise OSError(f"Could not save visualization to {args.output}")
        print(f"Saved {image.shape[1]}x{image.shape[0]} task comparison to {args.output}")
        return 0

    cv2.imshow("Phase 2: four vision tasks", image)
    print("Press q or Esc to close the comparison.")
    while True:
        key = cv2.waitKey(20) & 0xFF
        if key in (ord("q"), 27):
            break
    cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
