# Phase 4C dataset audit - 2026-12-11

Backup verified against SHA-256 for all 2269 source files. All 754 images included, regardless of reviewed state (136 reviewed, 618 unreviewed). Source labels remain unchanged; no inference or training ran.

| ID | Class | Images | Objects |
|---|---|---:|---:|
| 0 | cube | 219 | 319 |
| 1 | bottle | 248 | 357 |
| 2 | box | 313 | 507 |
| 3 | can | 186 | 188 |
| 4 | ball | 0 | 0 |

1371 boxes total. Image counts overlap between classes. 109 background images have valid empty labels. Two object images have empty labels. No missing annotations/TXT, invalid IDs/coordinates, out-of-bounds boxes or exact duplicate boxes found. Saved JSON and TXT agree.

39 expected-count warnings and 11 possible duplicate pairs need visual inspection. Metadata counts can differ from visible objects due to occlusion; overlaps do not prove duplicates. The GUI's 135 stored reasons are historical, not the recalculated audit count.

## Export blocked

Only two connected components: 645 object images across two sessions share all eight physical IDs; 109 backgrounds form the other component. A three-way 70/20/10 split preserving both sessions and physical objects is impossible. Ball has zero examples. No training-ready dataset ZIP or data.yaml has been exported. The existing ZIP is a backup only.

Collect new independent physical objects and sessions, including ball and representation of the other classes. Plan train/val/test groups before capture. Never rename IDs or substitute capture groups to manufacture independence. Inspect the listed annotations manually; do not delete unreviewed images.

## Usage

```powershell
.\.venv\Scripts\python.exe scripts/prepare_dataset.py
.\.venv\Scripts\python.exe scripts/test_prepare_dataset.py
# Only after resolving blockers:
.\.venv\Scripts\python.exe scripts/prepare_dataset.py --export
```

Each run creates a new output directory containing a verified backup ZIP, SHA-256 manifest and audit.json. Exit code 2 means blockers remain. Export copies verified current TXT bytes unchanged. Seed is 42; grouped ratios are reported, and deviations above five percentage points block export. This tolerance is a supplemental operational choice, not an exact ratio guarantee.

Exported data.yaml preserves IDs 0-4. Set its path to the absolute extracted dataset directory on Colab before use; relative path resolution depends on the training environment. Training remains deferred.

## Teacher source and adaptation

Reread [Solution]_YOLOv10_Helmet_Safety_Finetuning.ipynb: zero-based cell 1 downloads ZIP, cells 3-4 extract it, cell 18 sets YAML_PATH and trains, cell 20 evaluates split=test. The teacher uses a ready-made helmet dataset; this project prepares custom robot labels first.

YOLO rows are class xc yc w h. For normalized xyxy: xc=(x1+x2)/2, yc=(y1+y2)/2, w=x2-x1, h=y2-y1. Require 0<=x1<x2<=1 and the same for y. IoU=intersection/union; same-class pairs with IoU>=0.7 or intersection/min(area)>=0.9 are flagged for inspection.

Supplemental material: snapshots, hashes, label checks and connected components linking common session, object ID or identical image bytes. Transitive grouping prevents indirect leakage.

## Verification and limitations

Five unittest tests pass under project CPython 3.14.10: invalid classes/NaN/bounds, transitive leakage and insufficient groups, deterministic 70/20/10 on 100 independent groups, backup/export byte preservation and ZIP CRC, conversion/overlap. Export fixtures do not establish real-dataset readiness. Full source hashes still match the first backup. Image decoding, visual label correctness and Colab/Ultralytics loading have not been tested.

## Items for manual inspection

| Issue | Image | Detail |
|---|---|---|
| object_image_empty | raw/20261208_093158/images/frame_000105_095004_294.jpg | null |
| expected_count_mismatch | raw/20261208_093158/images/frame_000105_095004_294.jpg | {"class_id": 0, "expected": 1, "actual": 0} |
| object_image_empty | raw/20261208_093158/images/frame_000154_095256_394.jpg | null |
| expected_count_mismatch | raw/20261208_093158/images/frame_000154_095256_394.jpg | {"class_id": 1, "expected": 1, "actual": 0} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000007_105758_648.jpg | {"class_id": 2, "expected": 3, "actual": 2} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000010_105800_756.jpg | {"class_id": 2, "expected": 3, "actual": 2} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000011_105801_552.jpg | {"class_id": 2, "expected": 3, "actual": 2} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000017_105805_352.jpg | {"class_id": 2, "expected": 3, "actual": 2} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000018_105815_344.jpg | {"class_id": 2, "expected": 3, "actual": 2} |
| possible_duplicate_box | raw/20261208_105041/images/frame_000020_105815_953.jpg | {"boxes": [4, 7], "iou": 0.0821162829112991, "containment": 1.0} |
| possible_duplicate_box | raw/20261208_105041/images/frame_000024_105817_648.jpg | {"boxes": [5, 7], "iou": 0.07101608827335168, "containment": 0.9292450388068827} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000025_105818_144.jpg | {"class_id": 2, "expected": 3, "actual": 2} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000031_105820_244.jpg | {"class_id": 2, "expected": 3, "actual": 2} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000032_105820_456.jpg | {"class_id": 2, "expected": 3, "actual": 2} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000036_105822_151.jpg | {"class_id": 2, "expected": 3, "actual": 0} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000037_105822_453.jpg | {"class_id": 2, "expected": 3, "actual": 2} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000039_105823_154.jpg | {"class_id": 0, "expected": 2, "actual": 1} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000043_105829_160.jpg | {"class_id": 0, "expected": 2, "actual": 1} |
| possible_duplicate_box | raw/20261208_105041/images/frame_000044_105829_556.jpg | {"boxes": [1, 2], "iou": 0.06970879572096135, "containment": 0.967032967032967} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000044_105829_556.jpg | {"class_id": 0, "expected": 2, "actual": 1} |
| possible_duplicate_box | raw/20261208_105041/images/frame_000047_105830_456.jpg | {"boxes": [1, 6], "iou": 0.3282756698523315, "containment": 0.9984929955523949} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000047_105830_456.jpg | {"class_id": 0, "expected": 2, "actual": 1} |
| possible_duplicate_box | raw/20261208_105041/images/frame_000052_105832_055.jpg | {"boxes": [0, 1], "iou": 0.6414748908887904, "containment": 0.9997848467716139} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000052_105832_055.jpg | {"class_id": 0, "expected": 2, "actual": 0} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000052_105832_055.jpg | {"class_id": 2, "expected": 3, "actual": 2} |
| possible_duplicate_box | raw/20261208_105041/images/frame_000053_105832_645.jpg | {"boxes": [0, 1], "iou": 0.7185553239357584, "containment": 1.0} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000053_105832_645.jpg | {"class_id": 0, "expected": 2, "actual": 1} |
| possible_duplicate_box | raw/20261208_105041/images/frame_000054_105833_161.jpg | {"boxes": [0, 6], "iou": 0.34303821242596255, "containment": 0.9773479720861984} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000054_105833_161.jpg | {"class_id": 0, "expected": 2, "actual": 0} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000055_105833_350.jpg | {"class_id": 0, "expected": 2, "actual": 1} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000056_105833_653.jpg | {"class_id": 0, "expected": 2, "actual": 1} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000056_105833_653.jpg | {"class_id": 2, "expected": 3, "actual": 2} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000057_105834_646.jpg | {"class_id": 0, "expected": 2, "actual": 1} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000058_105836_760.jpg | {"class_id": 2, "expected": 3, "actual": 1} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000059_105837_157.jpg | {"class_id": 2, "expected": 3, "actual": 2} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000061_105838_247.jpg | {"class_id": 2, "expected": 3, "actual": 2} |
| possible_duplicate_box | raw/20261208_105041/images/frame_000068_105841_842.jpg | {"boxes": [4, 6], "iou": 0.08736946287534625, "containment": 0.9715445483172386} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000068_105841_842.jpg | {"class_id": 0, "expected": 2, "actual": 1} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000069_105843_444.jpg | {"class_id": 2, "expected": 3, "actual": 2} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000073_105845_156.jpg | {"class_id": 2, "expected": 3, "actual": 2} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000074_105845_560.jpg | {"class_id": 0, "expected": 2, "actual": 1} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000074_105845_560.jpg | {"class_id": 2, "expected": 3, "actual": 2} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000075_105845_844.jpg | {"class_id": 0, "expected": 2, "actual": 1} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000075_105845_844.jpg | {"class_id": 2, "expected": 3, "actual": 1} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000078_105847_159.jpg | {"class_id": 0, "expected": 2, "actual": 1} |
| possible_duplicate_box | raw/20261208_105041/images/frame_000083_105850_054.jpg | {"boxes": [4, 5], "iou": 0.09987429453296782, "containment": 1.0} |
| possible_duplicate_box | raw/20261208_105041/images/frame_000084_105850_356.jpg | {"boxes": [4, 7], "iou": 0.11653836149095617, "containment": 0.9314049673583192} |
| possible_duplicate_box | raw/20261208_105041/images/frame_000085_105850_756.jpg | {"boxes": [4, 7], "iou": 0.0813887545535436, "containment": 0.9378540226057465} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000092_105901_656.jpg | {"class_id": 0, "expected": 2, "actual": 1} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000092_105901_656.jpg | {"class_id": 1, "expected": 2, "actual": 1} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000092_105901_656.jpg | {"class_id": 2, "expected": 3, "actual": 2} |
| expected_count_mismatch | raw/20261208_105041/images/frame_000092_105901_656.jpg | {"class_id": 3, "expected": 1, "actual": 0} |
