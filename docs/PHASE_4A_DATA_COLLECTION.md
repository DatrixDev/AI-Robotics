# Phase 4A — Thu thập ảnh thô cho dataset sorting

## Mục tiêu và phạm vi

Tool này thu ảnh từ Logitech C270, ghi session metadata và tag lớp/vật thể vật lý để hỗ trợ split tránh data leakage. Ảnh được lưu ở trạng thái `raw_unannotated`: **chưa có bounding box YOLO**. Lựa chọn class trong công cụ chỉ ghi thông tin cảnh dự kiến, không thay thế gán nhãn box.

Không có động cơ, servo, Serial hoặc Arduino trong script.

## Tài liệu giảng viên và nội dung bổ sung

Tài liệu liên quan:

- `slide.pdf`, trang 16–57, 74–92: quy trình project YOLOv10, Colab, dataset, training/evaluation và labeling workflow.
- `AIO2024_Module01_Project_YOLOv10_Description.pdf`, trang 15–19: định dạng gán nhãn YOLO và khai báo class trong YAML.
- `[Solution]_YOLOv10_Helmet_Safety_Finetuning.ipynb`, cells 1–14 và 16–24: chuẩn bị dataset, khởi tạo model, train, đánh giá và predict.
- `TA_Object_Detection.pdf`, trang 3–8: EDA dữ liệu; trang 9–18: detection metrics.

Các tài liệu dạy dataset, labeling, YAML, fine-tuning và đánh giá; không dạy giao diện thu ảnh C270, session/physical-object manifest hay lọc ảnh gần trùng. Những phần đó là **KIẾN THỨC BỔ SUNG** để xây dataset robot có thể đánh giá khả năng tổng quát hóa.

## Môi trường

Dùng môi trường Windows bạn xác nhận: Python 3.12.10 trong `.venv-yolo`. Script chỉ cần OpenCV, NumPy và PyYAML; không gọi PyTorch/Ultralytics. Không cài hay sửa package.

Từ PowerShell tại thư mục project:

```powershell
.\.venv-yolo\Scripts\python.exe scripts\collect_dataset.py
```

Camera index không được mặc định. Màn hình chọn camera sẽ quét index 0–9 và hiển thị live preview từng camera:

- `n` / mũi tên phải: camera kế tiếp.
- `p` / mũi tên trái: camera trước.
- `Enter`: xác nhận camera đang thấy đúng Logitech C270.
- `q` / `Esc`: hủy.

Có thể chọn rõ index nếu đã xác nhận:

```powershell
.\.venv-yolo\Scripts\python.exe scripts\collect_dataset.py --camera-index 2
```

Không mặc định index 1. Đổi camera USB, cổng hoặc máy tính có thể đổi thứ tự thiết bị.

## Phím tắt thu thập

| Phím | Tác vụ |
|---|---|
| `0` … `4` | Chọn một class: cube, bottle, box, can, ball |
| `X` | Chụp một ảnh thủ công (chữ thường cũng được) |
| `A` | Bật/tắt tự chụp mỗi 2 giây (đổi bằng `--interval-seconds`) |
| `N` | Bắt đầu object capture group mới; dùng khi đổi mẫu vật. ID vật thể cần nhập lại |
| `I` | Nhập physical object ID cho các class đang chọn; nhiều vật cùng class cách nhau bằng dấu phẩy |
| `M` | Bật/tắt multi-object mode; trong mode này phím `0`–`4` thêm/bỏ class xuất hiện |
| `B` | Chuyển sang ảnh nền không có vật |
| `Q` / `Esc` | Dừng và giải phóng camera |
| `H` | In lại phím tắt trong terminal |

Mỗi ảnh vật thể chỉ được lưu sau khi đã gán object ID vật lý. Nếu một khung hình có nhiều vật cùng class, nhập ID của từng vật phân tách bằng dấu phẩy. Chuyển class không tự tạo session mới; nhấn `N` khi bắt đầu chụp một physical object mới. Khi nhấn `N`, script tạo `capture_group_id` mới và xóa object IDs cũ để yêu cầu gán lại. Mỗi dòng metadata ghi cả process `session_id`, object capture group, class IDs và physical object IDs.

Lớp và object ID là tag mô tả cảnh để quản lý dữ liệu, không phải bounding-box annotation. Ảnh được ghi trạng thái `raw_unannotated`; Phase 4B vẫn phải gán/kiểm tra box.

## Kế hoạch mẫu vật và bố trí

Mục tiêu ban đầu có thể là khoảng 15 vật thể vật lý: 3 mẫu cho mỗi class × khoảng 50 ảnh hữu ích/mẫu, xấp xỉ 750 ảnh trước khi lọc near-duplicate. Đây là mục tiêu khởi đầu để có biến thể giữa các vật thể, không phải số tối thiểu bắt buộc. Không cần mua đúng thương hiệu cụ thể. Chọn cube, chai, hộp, lon và bóng có kích thước/trọng lượng phù hợp vùng làm việc và tay gắp; chai/lon để rỗng.

Chuẩn bị laptop, C270, giá cố định camera và mặt bàn. Chưa cần kết nối Arduino hay servo để thu ảnh. Giữ camera cố định, thay đổi tư thế/hướng/khoảng cách/ánh sáng/nền theo vùng robot thực sự có thể thao tác. Màn hình preview có text trạng thái, nhưng ảnh lưu không có chữ hay bounding box.

## Chế độ chụp và lọc ảnh gần trùng

- Nhấn `X` để chụp một ảnh; nhấn `A` để bật/tắt tự chụp, mặc định mỗi 2 giây. Có thể đổi bằng `--interval-seconds`.
- Nhấn `N` khi chuyển sang một physical object mới. Mỗi ảnh sau đó có capture group riêng trong metadata; nhập object ID mới bằng `I`. Giữ cùng object ID nếu chụp lại đúng vật đó trong một process/session khác.
- Nhấn `B` để chọn ảnh nền; nhấn `M` cho scene nhiều vật. Ảnh nhiều vật cùng class cần nhập ID của từng vật.
- Bộ average-hash 64-bit so sánh ảnh với các ảnh đã lưu và bỏ frame gần trùng. Đây chỉ là lọc heuristic; nó không nhận biết ý nghĩa vật thể và không thay đổi ảnh đã lưu.
- Overlay preview hiển thị trạng thái và số ảnh theo class; JPEG lưu không chứa overlay hoặc box.
- Camera index vẫn được chọn qua live preview, trừ khi người dùng truyền `--camera-index` đã xác minh.

## Cấu trúc đầu ra

Mặc định:

```text
datasets/sorting_objects/raw/<session_id>/
├── session.json
├── metadata.jsonl
└── images/
    ├── frame_000001_....jpg
    └── ...
```

Dataset, ảnh và metadata thuộc vùng Git-ignore; không commit ảnh người dùng/dataset hoặc weights.

Ví dụ một record ghi:

```json
{
  "image": "images/frame_000001_....jpg",
  "session_id": "20261203_153000",
  "camera_index": 2,
  "image_mode": "single_object",
  "class_ids": [1],
  "object_ids_by_class": {"bottle": ["bottle_blue_01"]},
  "capture_group_id": "sample_20261203_153030",
  "annotation_status": "raw_unannotated"
}
```

## Quy tắc thu để giảm data leakage

- Gán ID riêng cho từng vật thể vật lý, ví dụ `bottle_clear_01`, `bottle_blue_02`; không dùng thương hiệu/class làm object ID chung.
- Ghi nhiều phiên chụp cho cùng vật thể ở góc nhìn/ánh sáng/nền khác nhau. Giữ cùng object ID xuyên phiên để Phase 4C có thể đặt toàn bộ ảnh của vật thể đó vào cùng split.
- Thu vật thể chưa từng train riêng để làm test tổng quát hóa. Không chia frame ngẫu nhiên nếu chúng là burst gần giống.
- Thu ảnh đơn, cảnh nhiều vật và ảnh nền không vật; phủ nhiều mẫu vật trong cùng class.
- Chụp nhiều mặt, khoảng cách và tư thế, nhưng thay cảnh/thời điểm nếu ảnh gần như lặp.
- Hotkey class/mode ghi tag sơ bộ. Grounding DINO/annotator sau này phải kiểm tra lại từng object và box.

## Tiêu chí hoàn thành Phase 4A

1. Camera chooser cho phép nhận ra Logitech C270 bằng hình ảnh trực tiếp.
2. Chụp được ít nhất một session single-object, multi-object và background.
3. Metadata JSONL cho đúng class/object IDs/session, ảnh không bị ghi đè.
4. Chụp tự động bỏ qua một số frame tĩnh gần trùng; manual capture cũng không lưu lặp liên tiếp.
5. Màn hình/terminal hiển thị số ảnh theo từng class.
6. Sau buổi chụp, mở vài file ảnh và kiểm tra metadata thủ công. Chỉ khi bạn chạy và xác nhận mới đánh dấu Phase 4A hoàn thành.

## Tiếp theo

- Phase 4B: đánh giá Grounding DINO như gợi ý box open-vocabulary cho prompt “cube”, “plastic bottle”, “cardboard box”, “aluminum can”, “ball”. Mô hình này không bảo đảm nhận đúng cả năm class; cần duyệt ảnh gốc kể cả khi không có box, đánh dấu “reviewed”, thêm box bị bỏ sót, sửa class/box và xóa false positives. Không dùng COCO label mapping để giả thành nhãn robot.
- Phase 4C: validate YOLO text labels `class x_center y_center width height` đã normalize về [0,1], tọa độ/ID hợp lệ; chia theo session và physical object IDs, không random frame. Tạo data.yaml cố định đúng 5 class.
- Phase 4D: Colab T4 fine-tune YOLOv10n từ `yolov10n.pt`; upload dataset, kiểm tra data.yaml, chọn batch vừa VRAM, train/validate, export confusion matrix, Precision, Recall, mAP50, mAP50–95, tải `best.pt` về Windows và thử trên C270.
