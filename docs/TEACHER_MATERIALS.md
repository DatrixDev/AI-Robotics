# Teacher Materials Review

Phase 0 review of the 12 AI Vietnam source materials present in `references/`. Original course files were read in place and left unchanged. Notebook cells were inspected as source, not executed. PDF page count and text extraction were checked, and rendered page sheets were visually reviewed for diagrams, equations, and page layout. Text extraction may omit tiny labels embedded in figures; consult the cited page when teaching a diagram.

## Inventory and teaching order

| Order | Source file | Extent | Main content and use in this project |
|---|---|---:|---|
| 1 | `[slide]-Naive-Object-Detection.pdf` | 26 pages | Detection vs classification and segmentation (pp. 3–10); sliding-window classification and IoU filtering (pp. 11–25). Pair with Naive notebook. Teaches why exhaustive crop classification is a useful baseline and why overlapping predictions need suppression. |
| 2 | `[colab]_Naive_Object_Detection.ipynb` | 49 cells: 39 code, 10 Markdown | Imports and pretrained ResNet18 (cells 3, 10–14); sliding windows (18–24); ranking and drawing boxes (25–40); IoU and filter (41–48). Adapt as a CPU/GPU educational baseline; do not mistake its dog/ImageNet classes for the five robot classes. |
| 3 | `Object Detection_week1_Wed_v2.pdf` | 89 pages | Traditional detectors, Haar/integral images, AdaBoost/cascade, HOG/SVM (pp. 22–51); CNN classification, sliding windows, spatial outputs, OverFeat (pp. 53–87). Useful algorithmic background; traditional detectors are optional enrichment after the baseline. |
| 4 | `Object Detection_Week1_Friday_v2.pdf` | 101 pages | Bounding-box regression and losses (pp. 8–13); Selective Search/R-CNN/SPP/Fast R-CNN/Faster R-CNN (pp. 14–79); Transformer/DETR motivation (pp. 81–99). Learn the evolution and shared feature computation; two-stage models are background, not the initial robot stack. |
| 5 | `nms_pytorch.ipynb` | 24 cells: 16 code, 8 Markdown | Greedy score-sorted hard NMS in PyTorch (cells 3–4), load/visualize sample predictions (6–23). Implement and understand before using a library. The provided function is class-agnostic, so robot adaptation must suppress per class. |
| 6 | `TA_Object_Detection.pdf` | 46 pages | Detection I/O and YOLO box representation (pp. 9–11); EDA, IoU, NMS, AP/mAP (pp. 3–18); VOC, YOLOv1 and loss (pp. 19–37); Faster R-CNN (pp. 38–43). This is the core evaluation and dataset preparation reference. |
| 7 | `Object Detection_4_v2.pdf` | 186 pages | YOLOv1/v2 labels, grid, box regression and losses (pp. 13–72); YOLOv3/v4 and multiscale features (pp. 73–123); v5 through v8, anchors, heads and augmentation (pp. 124–182). Required YOLO theory source before inference/fine-tuning. |
| 8 | `ObjectDetection2024.pdf` | 3 pages | DETR overview, backbone/encoder/decoder/object queries (pp. 1–2); survey of Detectron2, PaddleDetection, Ultralytics (pp. 2–3). Supplementary context; no need to implement DETR for this project. |
| 9 | `slide.pdf` | 94 pages | TA walkthrough of Colab, YOLOv10 pipeline, pretrained model, dataset YAML, training/evaluation and LabelImg (pp. 16–57, 74–92); Linux shell commands (pp. 58–72). Translate paths and shell instructions for Windows/PowerShell and later Pi/Linux. |
| 10 | `AIO2024_Module01_Project_YOLOv10_Description.pdf` | 22 pages | Formal YOLOv10 Helmet Safety pipeline, inference and fine-tuning example (pp. 1–15); YOLO-format labeling workflow and class YAML (pp. 15–19); quiz (pp. 20–22). Main project template for custom sorting dataset. |
| 11 | `[Solution]_YOLOv10_Pre-trained_Inference.ipynb` | 15 cells: 10 code, 5 Markdown | Clone/install/model load and predict from image URL at confidence 0.5, image size 640 (cells 1–15). Adapt source to local image, video and configured webcam; inspect result boxes, scores and labels. |
| 12 | `[Solution]_YOLOv10_Helmet_Safety_Finetuning.ipynb` | 24 cells: 15 code, 9 Markdown | Dataset acquisition, YOLOv10n initialization, training, test evaluation, prediction (cells 1–24). The `batch=256` demonstration is not a hardware recommendation; choose it empirically for the available GPU. |

The inventory order is a recommended learning sequence, not the filenames' chronology. Begin with image/box intuition, then implement IoU/NMS, learn CNN/detector architectures, and only then run pretrained YOLOv10 and fine-tune on the robot dataset.

## Detailed notebook notes

### `[colab]_Naive_Object_Detection.ipynb`

- Cells 3–15: imports Torch/NumPy/PIL/torchvision/matplotlib; normalizes a 224×224 RGB crop; loads pretrained ResNet18 ImageNet weights, selects CUDA when available, applies softmax and returns top class/probability.
- Cells 18–24: enumerate fixed 224×224 windows with stride 30, classify every crop, and attach the score and label. This is approximately `N = floor((W-p)/s+1) floor((H-p)/s+1)` forward passes, making it computationally expensive.
- Cells 25–40: sort by score and draw top windows, including multi-object examples.
- Cells 42–48: attempt distance, IoU and greedy filtering. Cell 42 has an incorrect Euclidean distance expression: `(x2-y2)^2` should use `(x1-x2)^2`. Cell 44 assumes equal square boxes, appropriate only to this fixed-window demonstration. Cell 46 filters at a hard-coded probability `>0.8` and suppresses overlap without class-aware grouping.
- Adaptation: preserve it as a learning exercise; add boundary tests, rectangular boxes, per-class suppression and latency measurements before comparing with YOLO.

### `nms_pytorch.ipynb`

- Cells 2–4 implement greedy hard NMS: sort scores, keep the maximum, compute pairwise intersection/union with remaining boxes, retain boxes below the IoU threshold, repeat. `IoU = intersection / (area_A + area_B - intersection)`.
- Cells 5–23 download sample data, read labels, resize/draw boxes and compare output. The download/unzip cells are Colab shell commands and were not run.
- Cell 7 removes `line[:-2]`, which assumes exactly CRLF newline encoding and can truncate valid data when line endings differ. Use robust whitespace stripping and a context manager in a port.
- The sample NMS takes boxes plus score only, so it suppresses boxes across different classes. Sorting detections require class-aware NMS or the model's validated native postprocessor. Guard zero-area boxes to avoid division by zero.

### `[Solution]_YOLOv10_Pre-trained_Inference.ipynb`

- Cells 2–9 clone repository, install dependencies, and download `yolov10n.pt`; these network/shell actions are specific to Colab and were not executed.
- Cells 11–12 load `YOLOv10` and inspect model info. Cells 14–15 use Colab-only `cv2_imshow`, a hosted image URL, confidence 0.5 and image size 640.
- Port to Windows/Pi: use a virtual environment, `pathlib` local paths, normal OpenCV display/save, configured camera index/device and checked return values. Pin a compatible dependency set after official release/API verification. Pretrained COCO category IDs/names do not equal custom IDs 0–4; fine-tuning creates the custom class mapping.

### `[Solution]_YOLOv10_Helmet_Safety_Finetuning.ipynb`

- Cells 1–14 acquire/unpack dataset, clone YOLOv10, install dependencies and fetch Nano weights. Cells 16–17 create the model and print information.
- Cell 19 trains with 50 epochs, image size 640 and batch 256. This is an example setting, not a portable prescription. Estimate VRAM, start smaller, monitor utilization and record experiment settings.
- Cells 21–24 validate the test split and predict/plot a URL image. Keep test data out of training and augmentation; split by physical object/session where possible to assess generalization to unseen instances.
- Adapt the ordered class names exactly to `cube, bottle, box, can, ball`; inspect `data.yaml` paths and `nc=5`. Save model artifacts outside Git.

## Algorithms, equations, and relevance

- Bounding boxes: image-coordinate corners `(xmin,ymin,xmax,ymax)` or YOLO normalized center/size `(xc/W,yc/H,w/W,h/H)`. Convert using actual image width and height. Cell/anchor-relative encodings shown in YOLOv1 slides are historical model internals, not the dataset text-file format.
- IoU: `|A ∩ B| / |A ∪ B|`. Use for box overlap, matching predictions to ground truth and understanding AP thresholds. IoU alone does not express grasp confidence or physical distance.
- Greedy hard NMS: repeatedly keep highest-score box and suppress same-class boxes whose IoU exceeds threshold. The TA slides describe threshold 0.5 (pp. 12–16); threshold must be validated on scenes with adjacent objects.
- Naive sliding-window baseline: all crop locations are classified, boxes are ranked, and overlap filtering reduces duplicates. It demonstrates localization via repeated classification but scales poorly and fixed square crops distort/limit object size and aspect ratio.
- CNN: convolution/pooling feature extraction, classifier or spatial outputs. Wednesday slides pp. 53–87 connect classification CNNs to detection. Friday slides pp. 20–79 trace R-CNN, SPP, Fast/Faster R-CNN and box regression. YOLOv1 grid/box/confidence/class formulation and loss are in YOLO slides pp. 22–47 and TA pp. 23–37.
- YOLO progression: v2 anchors and priors (YOLO slides pp. 49–72); v3 multiscale predictions (pp. 74–89); v4 backbone/neck/augmentation (pp. 94–122); v5–v8 (pp. 124–182). Study backbone/neck/head, box encoding, confidence, loss and evaluation; do not implement each historical version.
- YOLOv10: the provided course material uses a COCO pretrained Nano model for inference then supervised fine-tuning. Current [Ultralytics YOLOv10 documentation](https://docs.ultralytics.com/models/yolov10) describes its end-to-end NMS-free design with one-to-one inference head and one-to-many training head. This is a later implementation/API cross-check, not content attributed to the instructor. The [official THU-MIG repository](https://github.com/THU-MIG/yolov10) is the source project. NMS remains essential to learn because the course teaches it and other detectors use it.
- Dataset evaluation: EDA (TA pp. 3–8) should count images, boxes, sizes and classes before training. Precision/recall, IoU thresholds and AP/mAP are discussed in TA pp. 9–18. The slide says AP@[0.5:0.95], step 0.05, but calls it 9 thresholds; inclusive 0.50, 0.55, …, 0.95 is 10 thresholds. COCO-style mAP averages those ten thresholds per class and then classes (per the chosen evaluator).
- YOLOv1 output arithmetic: `S×S×(B×5+C)`; the slides' `7×7×(2×5+20)=1470` is consistent. Its loss weights and grid responsibility are historical teaching material, not a substitute for YOLOv10's actual loss implementation.

## Direct application and supplementary material

Directly taught and applicable: image-to-detection outputs, boxes and confidence, class mapping, sliding windows, IoU, NMS, CNN features, YOLO model family, EDA, YOLO dataset structure, transfer learning, validation/test workflow and inference.

Supplementary robotics/CV material, not established as covered by these 12 files: OpenCV BGR/HSV color segmentation, morphology/contours, camera capture/calibration, lens distortion, homography, monocular depth limits, pixel-to-world transforms, manipulator forward/inverse kinematics, workspace, grasp planning, collision checking, serial protocol/watchdog and state-machine control. Clearly label these as outside-course topics when taught.

For the robot, YOLO predicts class and image-space boxes. A separate validated pipeline must derive color/shape attributes, select a target, map pixels into a calibrated work plane, check reach/gripper/load limits, plan a grasp and only then issue bounded commands. Color and shape remain attributes, not extra object classes. Destination selection stays independent and configurable.

## Errors and caveats found

1. Naive notebook cell 42 has the x-coordinate typo described above.
2. Naive IoU/filter is restricted to equal square windows and its filter ignores class identity.
3. NMS notebook cell 7 assumes CRLF and slices two trailing characters.
4. NMS notebook function suppresses across classes and does not guard degenerate areas.
5. TA PDF p. 17 describes IoU thresholds 0.5 through 0.95 inclusive at 0.05 step as 9 values; there are 10. Correct the arithmetic in teaching notes.
6. Helmet notebook batch 256 is unsuitable as a default for a laptop GPU and its Colab commands/paths do not directly run in PowerShell.
7. YOLOv10 course API uses `from ultralytics import YOLOv10`, `result.save(...)`, Colab display helpers and a cloned repository. Current APIs/releases can differ; verify official docs and the pinned installed version before porting. Do not silently swap model family or claim compatibility without running it. The Naive notebook's torchvision call `models.resnet18(weights=ResNet18_Weights.IMAGENET1K_V1)` is the modern weights-enum form; official [Torchvision ResNet18 docs](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.resnet18.html) document the weights argument and associated preprocessing transforms. Match preprocessing with the selected weights instead of copying normalization constants blindly.
8. Project description gives a path example with a likely folder mismatch (`../safety_helmet_dataset` versus `./safety_helmet_dataset`) depending on working directory. Resolve from actual `data.yaml` location and use absolute/resolved paths.
9. Some PDF page figures are raster images; text extraction alone is insufficient. Visual render sheets were inspected, but detailed tiny figure labels should be reviewed on their source page during that lesson.

## Proposed first practical lesson (Phase 1, after Phase 0 review)

**Title:** Pixel, image matrix, BGR/HSV and threshold masks with Logitech C270.

1. Objective: explain a pixel as channel values; inspect frame dimensions/type; distinguish OpenCV BGR from RGB; convert BGR to HSV; threshold red, green, blue and yellow blocks; combine masks and show contours/centroids without controlling robot hardware.
2. Outside-course label: HSV segmentation, morphology, contour filtering and camera capture are additions to the teacher's object-detection course. Begin with the official course Naive material for detection concepts, but do not attribute these OpenCV topics to it.
3. Build in small increments: first open one camera frame and report shape; then show BGR/RGB channels; then inspect HSV values from a selected pixel; next threshold one color; finally threshold four colors and draw boxes/centroids.
4. Explain `mask(x,y)=1` when each HSV channel is within configured lower/upper bounds. Red needs two hue intervals because hue wraps around. Explain a binary mask and why morphology removes small specks or fills gaps.
5. Windows PowerShell commands after setting up a supported Python environment: `python -m venv .venv`, `\.venv\Scripts\Activate.ps1`, install the minimal `opencv-python` and `numpy` dependencies, then `python scripts/test_camera.py --config configs/camera.yaml` (the script/config are to be created for that lesson; camera index must be configurable).
6. Expected output: live frame and separate colored contours with measured pixel centers; pressing `q` exits cleanly. If camera is unavailable, a still-image mode provides a reproducible fallback.
7. Exercises: change lighting/background, compare RGB and HSV threshold behavior, explain a false positive, tune bounds, and count several same-color blocks.
8. Robot relevance: object attributes support sorting rules; pixel centroids alone are not centimeter coordinates and are not yet arm commands.
9. Completion: camera opens/release works, all four colors appear concurrently in a recorded test, false-positive cases are documented, and no motor/servo is commanded.

### First lesson actually started: pixel and image matrix

- Exact source locations: `[colab]_Naive_Object_Detection.ipynb` cell index 7 (`Image.open`), cell index 16 (`np.array(dog_image).shape`), cell index 17 (NumPy conversion, `h,w,_` unpacking and `[y,x,channel]` patch slice); `[slide]-Naive-Object-Detection.pdf` pp. 3–10 for classification/localization/detection context.
- These sources do not teach OpenCV `imread`/`imshow`, BGR/RGB conversion, direct pixel edits or webcam capture. Those are explicitly **KIẾN THỨC BỔ SUNG**. The notebook is explained first, then adapted in `scripts/lesson01_pixels.py`.
- The pixel/matrix implementation and student exercise are documented in `docs/LESSON_01_PIXELS.md`. The next small lesson is `docs/LESSON_01B_CAMERA_HSV.md`; webcam capture, HSV and threshold masks are **KIẾN THỨC BỔ SUNG**, not material attributed to the instructor. Synthetic threshold testing passes and C270 now streams at index 1/1280×720; a controlled real-object color test is still pending.


## Phase 3, Lesson 3A — YOLOv10 pretrained inference

| Material | Reference | Use in lesson |
|---|---|---|
| `[Solution]_YOLOv10_Pre-trained_Inference.ipynb` | Cells 1–15 | Follow the instructor's order: environment/model acquisition, YOLOv10 pretrained initialization, image inference and display. Instructor demo uses confidence 0.5 and image size 640; lesson retains 640 and records a lower exploratory threshold separately for observations. |
| `slide.pdf` | pp. 16–57, 74–92 | Colab YOLOv10 pipeline, pretrained model, data/training/evaluation context and notebook workflow. |
| `AIO2024_Module01_Project_YOLOv10_Description.pdf` | pp. 1–15 | Project pipeline, model and fine-tuning context. |
| `Object Detection_week1_Wed_v2.pdf` | pp. 53–87 | Short theory reference for CNN features and sliding-window/spatial outputs; only needed to understand YOLO's feature hierarchy. |
| `Object Detection_4_v2.pdf` | pp. 13–72 | Historical YOLOv1/v2 box/confidence representation and conceptual background. Do not attribute these historical equations as YOLOv10 internals. |

### Original code and adaptation

- The course inference notebook cells 2–9 acquire/prepare the model/repository; cells 11–12 initialize YOLOv10 and inspect it; cells 14–15 run image prediction/display with confidence 0.5 and image size 640. The Colab shell/URL/display helpers are environment-specific.
- The project notebook preserves the pretrained YOLOv10 Nano weights and image-size 640 inference, but uploads local photos, prints `class_id`, model class name, confidence and `xyxy` pixel boxes, and plots the resulting detections. A second photo checks multiple objects. It does not claim these COCO weights recognize the project's five custom classes.
- **API/version adaptation, KIẾN THỨC BỔ SUNG:** current official Ultralytics documentation uses `from ultralytics import YOLO`, `YOLO('yolov10n.pt')`, `model.predict(...)`, and `result.boxes.xyxy/conf/cls`. This replaces older repository-specific helper imports while keeping YOLOv10n architecture/weights. The notebook compares qualitative results with the user's Phase 2 Sliding Window report (max whole-bottle IoU 0.102).
- **Short theory only:** a CNN learns image features; YOLO's model uses those features to predict categories and boxes. Interpret class name, confidence, xyxy, original image dimensions and COCO/custom ID separation. Defer detailed CNN backpropagation/loss derivations until custom training requires them.

### Windows C270 script adaptation

- `scripts/03b_yolo_camera.py` reads `configs/camera.yaml` for device index/backend/resolution/orientation and runs Ultralytics inference per frame. It displays model annotations and periodically logs model class/confidence/xyxy. It is perception-only and does not open serial or actuate motors/servos.
- Windows install/runtime compatibility must be checked in an isolated project environment. Prior environment inventory recorded CPython 3.14.10 and no torch/torchvision in `.venv`; current official PyTorch Windows guidance lists Python 3.10–3.14. No local package installation, webcam run, Colab YOLO inference or performance benchmark is claimed in this preparation commit.

### Phase 4 teaching sequence — custom five-class data

1. Implement frame collection with session/physical-instance metadata; capture varied object instances, viewpoints, background and lighting.
2. Annotate bounding boxes with an interactive labeling tool; export YOLO text labels, preserve source image IDs and keep course materials private.
3. Validate class IDs/names exactly as `0 cube`, `1 bottle`, `2 box`, `3 can`, `4 ball`; inspect empty/malformed labels, class counts and box sizes.
4. Split by physical object/session before augmentation to reduce data leakage; maintain train/validation/test separation.
5. Adapt `[Solution]_YOLOv10_Helmet_Safety_Finetuning.ipynb` cells 1–24 and project description pp. 15–19. Use YOLOv10n, tune batch/image size to Colab GPU memory rather than copying batch 256.
6. Evaluate precision, recall, IoU, mAP50, mAP50–95 and confusion matrix; hold out physical object instances to assess generalization.
7. Download weights to Windows and test on C270. Only after acceptable target boxes proceed to localization/grasp integration.

No Phase 4 collection, annotation or training code is implemented in Lesson 3A.

## Phase 4 dataset and fine-tuning source map

| Teacher material | Exact location | Directly taught/relevant content |
|---|---|---|
| slide.pdf | pp. 16–57 and 74–92 | Colab YOLOv10 project workflow, pretrained model, dataset YAML, annotation and train/evaluation steps. |
| AIO2024_Module01_Project_YOLOv10_Description.pdf | pp. 15–19 | YOLO-format labels and class YAML for the helmet-safety example; adapt labels carefully for the robot class map. |
| [Solution]_YOLOv10_Helmet_Safety_Finetuning.ipynb | cells 1–14, 16–24 | Dataset acquisition/preparation, YOLOv10n load, train, validation and prediction. Demonstration batch size 256 is not a T4 prescription. |
| TA_Object_Detection.pdf | pp. 3–8 and 9–18 | Dataset EDA, class/box distributions and evaluation metrics. |

### Phase 4A adaptation and supplemental content

The instructor materials provide the dataset/label/train workflow, but no Logitech C270 raw-frame collector, hotkey camera chooser, session manifest, physical-object IDs, automatic capture interval or duplicate-frame filter. scripts/collect_dataset.py and scripts/camera_selection.py implement those utilities as KIẾN THỨC BỔ SUNG. Collection tags identify scene classes/objects; images remain raw_unannotated until boxes are reviewed and labeled.

The average-hash filter is a lightweight heuristic, not a semantic duplicate detector. Later validation/split logic must use session and physical-object IDs to prevent related frames crossing train/val/test.

### Phase 4B–4D planned adaptations

- Grounding DINO/open-vocabulary proposals are not covered by the 12 instructor sources and are supplemental. Proposal labels must be manually verified; empty predictions need explicit image review to catch missed objects. Do not map COCO categories/IDs into robot IDs.
- The custom dataset remains exactly 0 cube, 1 bottle, 2 box, 3 can, 4 ball. The model's pretrained COCO names are not the custom YAML names.
- Fine-tuning follows the Helmet Safety notebook order but uses the robot classes, group-aware data split and batch size selected for observed Colab T4 memory. Record P/R, mAP50, mAP50–95, confusion matrix and tests on held-out physical objects.

Phase 4B: mở lại Helmet Safety Finetuning cells 1–24; dataset cells 1–5, training cell 19. Grounding DINO và GUI là KIẾN THỨC BỔ SUNG.

### Phase 4C - source reread 2026-12-11

Helmet Safety Finetuning zero-based cells: 1 download ZIP; 3-4 extract; 18 YAML_PATH/train; 20 test evaluation. One-based positions: 2, 4-5, 19, 21. Backup, audit and connected-component split are supplemental material.

Phase 4C clarification: reread all 24 Helmet notebook cells. No explicit 70/20/10, physical-object holdout or session holdout requirement appears. Those split policies are supplemental project choices, pending agreement for the known-object/new-scene evaluation goal.
