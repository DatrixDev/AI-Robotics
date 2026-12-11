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

## 2026-12-11 Điều chỉnh phương án theo mục tiêu đồ án

Người dùng xác nhận đã kiểm tra thủ công toàn bộ 754 ảnh. Reviewed là trạng thái giao diện, không phải điều kiện loại ảnh hoặc yêu cầu kiểm tra lại 618 ảnh.

Đọc lại toàn bộ notebook Helmet Safety Finetuning: cell index 1,3–4 nhận và giải nén dataset có sẵn; cell 18 dùng YAML_PATH để train; cell 20 đánh giá test. Notebook không chứa thuật toán split, không quy định 70/20/10 hoặc tách tuyệt đối object ID/session. Ràng buộc tuyệt đối trước đó là lựa chọn bổ sung của dự án, không phải yêu cầu giảng viên.

### Đề xuất đang chờ thống nhất

- Mục tiêu đánh giá: nhận diện các class trong cảnh/góc nhìn mới của hệ robot, có thể gặp lại cùng vật thể vật lý. Không tuyên bố đánh giá vật thể hoàn toàn mới.
- Cho phép object ID và session xuất hiện ở nhiều tập. Giữ các chuỗi frame gần giống nhau trong cùng tập; phân cụm dựa trên thời gian, góc nhìn và bối cảnh, kiểm tra tương đồng xuyên nhóm.
- Dataset hiện có 10 capture group: 8 nhóm vật thể đơn (47–82 ảnh), 1 nhóm multi (107), 1 background (109). Giữ toàn bộ session tạo phân bố single/background/multi lệch; giữ toàn bộ capture group vẫn không phân bố multi/background đều. Cần chia hai nhóm này theo cụm cảnh thực sự, không chia ngẫu nhiên từng frame hoặc đổi tên group cho đủ số lượng.
- Mục tiêu tỷ lệ 70/20/10 tính theo ảnh, gần 528/151/75 cho 754 ảnh hiện tại; tính lại sau khi bổ sung ball. Ưu tiên tính độc lập của cụm và hiện diện class hơn ép đúng số ảnh bằng cách cắt cụm.
- aHash 64-bit từ metadata: khoảng cách <=4 không có cặp; <=6 có 207 cặp (50 xuyên capture group), 578 thành phần, lớn nhất 40 ảnh; <=8 có 696 cặp (280 xuyên group), thành phần lớn nhất 201 ảnh. Ngưỡng ảnh hưởng mạnh, không dùng aHash đơn độc để kết luận trùng hoặc đảm bảo không leakage.
- Bước tiếp theo sau thống nhất: tính thêm đặc trưng ảnh thực, tạo contact sheet các cặp ứng viên để xác nhận cụm; kiểm tra gần trùng xuyên train/val/test, phân bố class/scene, xuất manifest ghi rõ chính sách và tỷ lệ thực tế. Phân cụm/thống kê là KIẾN THỨC BỔ SUNG.
- Chưa xuất YOLO vì người dùng yêu cầu thống nhất trước. Script hiện vẫn giữ bộ chia strict cũ; chưa coi đó là chính sách mới được chấp thuận.

### Ball và cảnh báo

Ball hiện 0 ảnh/0 box. Đề xuất bổ sung ảnh ball thật với nhiều góc nhìn/bối cảnh và các cụm chụp độc lập cho cả ba tập, gồm cảnh đơn và đa vật thể; dùng reviewer gán nhãn thủ công, không chạy lại DINO. Không đổi ID 4 hay tạo dữ liệu giả. Số ảnh cần quyết định theo đa dạng cảnh và số cụm, không chỉ một ngưỡng ảnh cố định.

Danh sách chính xác: [PHASE_4C_REVIEW_ITEMS.md](PHASE_4C_REVIEW_ITEMS.md). Có 2 ảnh nhãn rỗng, 39 cảnh báo đếm theo class và 11 cặp box nghi trùng, tổng cộng 37 ảnh riêng biệt. Cần xác nhận hai ảnh rỗng có thật là background và các lệch đếm có do che khuất/metadata hay không. Không tự sửa nhãn.

Chưa có phiên training hoặc export thực tế. Nhãn và backup giữ nguyên.

## Xác nhận background từ người dùng

Hai ảnh frame_000105_095004_294.jpg và frame_000154_095256_394.jpg đã được xác nhận là background. Đã cập nhật image_mode=background, class_ids=[], object_ids_by_class={} trong raw metadata.jsonl và metadata nhúng của hai annotation JSON. Giữ nguyên boxes, reviewed, reasons và mọi ảnh/TXT. Backup cũ giữ nguyên; đã tạo thêm snapshot trước cập nhật tại `outputs/dataset_preparation/background_confirmation_20261211_115701` và ghi metadata_changes.json.

Audit mới: 754 ảnh, 111 background rỗng hợp lệ, 0 object_image_empty, 37 cảnh báo số lượng, 11 cặp nghi trùng. SHA-256 xác minh chỉ 3 file metadata/annotation JSON thay đổi; toàn bộ ảnh và TXT giữ nguyên. Các số liệu trước đó là lịch sử, danh sách PHASE_4C_REVIEW_ITEMS.md là danh sách hiện tại.

Còn chờ thống nhất phương án chia theo cụm cảnh/frame tương tự và bổ sung ball thật. Không suy ra việc xác nhận background đồng nghĩa phê duyệt phương án split. Chưa xuất hoặc training.

## Bản xuất 4 class — đã hoàn tất

Người dùng cho phép dùng 754 ảnh để training cube/bottle/box/can; ball vẫn giữ ID 4 trong hệ thống nguồn. Bản xuất riêng nc=4, không đổi hoặc xóa nhãn nguồn. Backup trước xuất và đối chiếu SHA-256 nguồn, ảnh/TXT đích; mọi ảnh giải mã thành công, ZIP kiểm tra CRC và từng byte thành công.

Đích: `outputs/dataset_preparation/four_class_20261211T045936_896535Z/sorting_objects_4class`; ZIP cùng đường dẫn thêm `.zip`.

Split thực tế: {"train": {"images": 525, "ratio": 0.6962864721485411, "background": 81, "objects": {"cube": 207, "can": 132, "bottle": 252, "box": 361}}, "val": {"images": 151, "ratio": 0.2002652519893899, "background": 20, "objects": {"cube": 70, "bottle": 76, "box": 102, "can": 37}}, "test": {"images": 78, "ratio": 0.10344827586206896, "background": 10, "objects": {"cube": 42, "bottle": 29, "box": 44, "can": 19}}}.

Script tái sử dụng: `.venv/Scripts/python.exe scripts/prepare_four_class_dataset.py`. Dùng NumPy/OpenCV có sẵn trong .venv. Seed 42; tối ưu cân bằng ảnh, hiện diện class, background/multi. Nhóm burst tối đa 5 frame cùng capture group, khoảng cách liên tiếp <=10 giây; hợp nhất xuyên nhóm nếu ảnh byte-identical, pHash<=8, RMSE ảnh màu 32x32<=0.07, hoặc aHash<=6 đồng thời pHash<=16. Ngưỡng là heuristic KIẾN THỨC BỔ SUNG, không được giảng viên quy định.

Có 137 cụm, lớn nhất 23 ảnh; 113 cặp liên kết tương đồng; 0 cặp vượt tiêu chí gần trùng trên nằm khác split. Khoảng cách pHash nhỏ nhất xuyên tập=10, RMSE nhỏ nhất=0.073535. Không tuyên bố loại bỏ toàn bộ leakage: các burst khác vẫn có thể liền kề, chung session/vật thể/nền và gần nhau về ngữ nghĩa. Đây là baseline đánh giá cùng hệ camera/vật thể đã biết, chưa chứng minh tổng quát hóa sang vật thể hoặc môi trường mới. Không điều chỉnh split bằng kết quả model.

Giữ nguyên 37 cảnh báo số lượng và 11 cặp nghi trùng trong audit đi kèm; người dùng xác nhận đã xem toàn bộ ảnh và yêu cầu xuất nhãn hiện tại. Không coi các cảnh báo là đã tự động sửa hay xác minh hết bằng thị giác. Tất cả 618 ảnh unreviewed được giữ.

Notebook giảng viên cell 3–4 giải nén, cell 18 nhận YAML_PATH, cell 20 đánh giá test (zero-based). Giải nén ZIP vào `/content/sorting_objects_4class`, đặt YAML_PATH=`/content/sorting_objects_4class/data.yaml`. Bản YAML dùng đường dẫn tuyệt đối này nên không phụ thuộc `%cd yolov10`. Nếu đổi thư mục, sửa path trong YAML xuất. Giữ YOLOv10n; không sao chép batch=256 nếu GPU không đủ bộ nhớ. Chưa chạy training hoặc runtime Colab.
