# Learning Roadmap

Each session is taught in Vietnamese and follows: goal, prerequisite concepts, teacher page/cells, explanation and formulas, simple example, annotated code, PowerShell commands, expected result, exercises, robot connection and completion criteria. Aim for about 30% theory and 70% practice. Do not advance before the current exercise is tested.

| Phase | Study and build | Evidence before moving on |
|---|---|---|
| 0 Setup and reading | Review all 12 course files, existing firmware, environment and target architecture. | Source inventory, course map, hardware unknowns and baseline environment recorded. |
| 1 Computer vision | Pixels, matrices, RGB/BGR, HSV, threshold masks, morphology, contours, boxes, centroids and camera capture. OpenCV HSV/camera details are supplemental to course detection materials. Start with the still-image/pixel lesson, then camera, then masks and geometric features. | Logitech C270 detects multiple red, green, blue and yellow blocks in one scene; record lighting limitations. |
| 2 Detection foundations | Classification/localization/detection/segmentation, boxes, confidence, sliding windows, naive detection, IoU and NMS. Use Naive notebook/slides and NMS notebook plus TA slides. | **Complete by user report:** 2A–2D ran in Colab; ResNet18 sliding-window max IoU to whole bottle 0.102; NMS ran but did not repair partial-object boxes. Record as a limitation of fixed-window classification, not a grasp-ready detector. |
| 3 CNN and YOLO | Keep CNN theory concise: feature extraction, backbone/neck/head, box/class/confidence outputs. Use the course pretrained-inference notebook and YOLOv10 project slides. | **Complete by user report:** YOLOv10n pretrained and C270 inference both ran; Windows environment is Python 3.12.10, PyTorch 2.11.0+cu128, CUDA available, RTX 4050 6 GB, Ultralytics 8.4.226. FPS and grasping were not reported. |
| 4 Dataset and fine-tuning | Build a repeatable capture and labeling workflow for exactly five classes: 0 cube, 1 bottle, 2 box, 3 can, 4 ball. Collect varied objects/backgrounds/lighting; auto-save C270 frames with session/instance metadata; annotate boxes; audit missing/invalid labels and class balance; split by physical object and capture session to prevent leakage; augment/train YOLOv10n using the Helmet Safety course template; evaluate P/R, IoU, mAP50, mAP50–95, confusion matrix; test unseen physical instances. | Reproducible Colab training/evaluation notebook and dataset manifest; per-class metrics and held-out object results; only call the detector ready when target images show suitable boxes. |
| 5 Localization | Intrinsics/extrinsics/distortion, pinhole model, planar homography, world transforms and monocular depth limits. Supplemental. | Measure a planar test grid and validate pixel-to-world errors using a ruler. |
| 6 Arm control | Inspect servos, DOF, links, limits, neutral pose, calibration, FK/IK, workspace and gripper. Supplemental; measure first. | Safe bounded bench tests and verified reachable poses, with MG996R installation actually tested. |
| 7 Autonomous grasp | Detection → target → localization → feasibility → grasp → IK → Arduino; begin with stopped base and light objects. | Repeated successful/failed picks recorded, collision and timeout paths checked. |
| 8 Sorting | Five bins, coordinates/state, configurable rule mapping, keyboard target/bin choice and result verification. | Demonstrate default and user-selected destinations independently of target class. |
| 9 Pi deployment | ARM64 environment, compatible dependencies, serial connection, inference benchmark and whole pipeline. | Measured FPS/latency/CPU/RAM and end-to-end test; no unmeasured real-time claim. |
| 10 Mobile operation | Visual servoing and obstacle/search behavior; no wheel-distance claims without encoders. | Measured approach/alignment success with safety stop. |
| 11 Voice/LLM | Vietnamese command parsing, structured task and validation layer. No raw LLM motor commands. | Invalid, ambiguous, unreachable and valid requests all produce safe outcomes. |

## Confirmed project constraints

- Use the available Logitech C270 as a single RGB camera; do not require a depth camera. Later prefer calibration and planar homography for a fixed work plane, and explain monocular depth limits.
- Bins can move during demos. Add ArUco marker IDs and detect their poses in a later phase so destination positions can be refreshed; calibrate marker-to-workspace geometry before treating poses as metric.
- Keep the five custom classes and IDs fixed: `0 cube`, `1 bottle`, `2 box`, `3 can`, `4 ball`.
- Use the RTX 4050 Laptop GPU (6 GB VRAM) for later training when appropriate. Choose batch/image size from measured memory use; do not copy Colab's batch size 256.

## Recommended study emphasis

Study carefully: box coordinate conventions, IoU, greedy NMS, class mapping, data leakage, precision/recall/mAP, image-to-world calibration and joint limits. Study later: detailed historical architecture variants, DETR survey, SLAM, ROS2/Nav2 and voice/LLM integration.


## Updated Phase 2–4 execution plan

- Deep-learning notebooks run in Google Colab; select an available T4/GPU, log the actual runtime, and allow CPU fallback if no GPU is offered. Do not install CUDA into Windows solely for course notebooks.
- Windows stays the primary product-development machine. Use the existing camera configuration to test the C270 after installing compatible inference dependencies in an isolated project environment. Raspberry Pi 4 is the final deployment target.
- Phase 3: 3A pretrained YOLOv10n image inference and multi-object evaluation; then Windows C270 live detection. Keep pretrained COCO IDs/names separate from the five robot dataset IDs.
- Phase 4: (1) write a dataset collection tool that saves labeled-session context and frames without controlling robot actuators; (2) label bounding boxes with an annotation tool; (3) validate YOLO labels and instance-level splits; (4) train YOLOv10n from the teacher's fine-tuning template on Colab; (5) evaluate held-out objects; (6) download the best weights and verify on Windows C270. Training/runtime details are not pre-fixed; choose according to measured Colab GPU memory.
- CNN theory is now scoped to only the concepts needed to interpret YOLO outputs and model flow; most session time is reserved for code and experiments.


## Phase 4 staged deliverables

- **4A collection (current):** collect raw/unannotated C270 images by confirmed live camera preview; capture single-object, multi-object and empty-background scenes; record session and physical-object IDs; skip near-duplicate frames. Do not treat class/session tags as bounding-box labels.
- **4B assisted annotation (after collection):** compare Grounding DINO/open-vocabulary prompts or a suitable alternative for cube, plastic bottle, cardboard box, can and ball. COCO class IDs must never be remapped to the five robot classes. Review original images even when the model returns no boxes; require reviewed/unreviewed state, add missed boxes, edit/delete false positives and change labels. Detector proposals do not prove absence of missed objects.
- **4C dataset preparation:** validate every image and YOLO label; enforce class IDs 0–4 and normalized xywh bounds; create data.yaml; split by capture session and physical-object ID before augmentation; report class/object/empty-image counts.
- **4D training:** use the instructor's Helmet Safety YOLOv10 fine-tuning workflow in Colab; start from yolov10n.pt, inspect dataset before training, tune batch size for the actual T4 memory, evaluate Precision/Recall/mAP50/mAP50–95/confusion matrix, hold out physical instances, download best.pt and verify on Windows C270.
- Current user environment is `.venv-yolo` Python 3.12.10 with torch 2.11.0+cu128 and Ultralytics 8.4.226 per user report. Keep `.venv` and `.venv-yolo` untouched; do not install dependencies unless a specific phase requires them.

Phase 4B có proposal/review tools; chờ kiểm thử inference/GUI. Xem PHASE_4B_AUTO_LABELING.md.

## User-requested Phase 5 scope update

Phase 5 now means Real-time Object Detection using the trained four-class YOLOv10n checkpoint. Localization/calibration remains deferred until perception demo verification. No later robot-control phase is started.
