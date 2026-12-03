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

Dùng môi trường Windows hiện có mà bạn đã xác nhận: Python 3.12.10 trong `.venv-yolo`. Script chỉ cần OpenCV, NumPy và PyYAML; không gọi PyTorch/Ultralytics. Không cài hay sửa package.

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
| `m` | Bật/tắt multi-object mode |
| `0` … `4` khi multi-object mode | Thêm/bỏ class đang xuất hiện trong cảnh |
| `n` | Chuyển sang ảnh nền không có vật (negative/background) |
| `i` | Nhập physical object ID cho từng class đang chọn; nhiều vật cùng lớp cách nhau bằng dấu phẩy |
| `c` | Chụp một ảnh thủ công |
| `a` | Bật/tắt tự chụp theo chu kỳ |
| `q` / `Esc` | Dừng và giải phóng camera |
| `h` | In lại hướng dẫn phím trong terminal |

Mỗi ảnh vật thể chỉ được lưu sau khi đã gán object ID vật lý. Nếu chụp nhiều vật cùng class trong một ảnh, nhập ID từng vật phân tách bằng dấu phẩy. Metadata giữ session ID, class IDs, object IDs theo class, thời gian, camera index đã xác nhận, kích thước ảnh, cách chụp, trạng thái annotation và perceptual hash.

## Chế độ chụp và chống trùng

- Thủ công: nhấn `c`.
- Tự động: nhấn `a`; mặc định chụp mỗi 3 giây. Đổi bằng `--interval-seconds 5`.
- Ảnh nền: nhấn `n`, sau đó chụp thủ công hoặc tự động.
- Chế độ tự động vẫn kiểm tra near-duplicate; nếu quá giống ảnh đã lưu trong raw dataset, frame bị bỏ qua.
- Bộ lọc hiện dùng average-hash 64-bit và khoảng cách Hamming. Đây là heuristic bổ sung, có thể bỏ ảnh trông gần nhau hoặc giữ lại ảnh giống về bố cục nhưng khác ngữ nghĩa. Không dùng nó làm bằng chứng đánh giá chất lượng; kiểm tra mẫu ảnh sau khi thu.
- Có thể điều chỉnh ngưỡng bằng `--min-hash-distance 5`; đặt 0 để tắt.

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
