# Phase 5 — Real-time Object Detection

Theo yêu cầu mới, Phase 5 là nhận diện camera; localization trong roadmap cũ được hoãn. Tái sử dụng GUI OpenCV và bộ chọn camera hiện có, không thay bằng GUI mới.

## Chạy demo

```powershell
.\.venv-yolo\Scripts\python.exe scripts/03b_yolo_camera.py
```

Chọn đúng C270 bằng n/p và Enter. Phím A bật/tắt AI; thanh Confidence % mặc định 30; Q/Esc hoặc nút đóng để thoát. Camera config hiện tại flip_horizontal=false, index=null; ưu tiên cấu hình hiện tại thay cho ghi chú lịch sử flip=true. Có thể dùng --camera-index N sau khi xác nhận thiết bị, --device cpu, --confidence 0.5.

```powershell
.\.venv-yolo\Scripts\python.exe scripts/test_realtime_detection.py
.\.venv-yolo\Scripts\python.exe scripts/03b_yolo_camera.py --image PATH_TO_IMAGE
```

Ảnh tĩnh xuất JPG/JSON tên duy nhất vào outputs/phase5. Live không tự ghi dataset. Model mặc định models/sorting_objects.pt; chỉ đọc, không tải model thay thế hoặc training.

## Nguồn và công thức

Helmet Safety Finetuning cell index 20 nạp best.pt và đánh giá; cell 23 model.predict và result.plot. Code gốc xử lý một ảnh; bản dự án dùng checkpoint local, đọc result.boxes và đưa inference vào worker. cx=(x1+x2)/2, cy=(y1+y2)/2 là tâm box theo pixel, không phải tọa độ thế giới hoặc tâm khối lượng. Luồng xử lý, queue và GUI là KIẾN THỨC BỔ SUNG.

## Cấu trúc

- realtime_detection.py: Detector xác minh v10Detect, đọc names từ checkpoint; mapping model ID sang system ID bằng tên, không suy diễn thứ tự. Global system vẫn giữ ball=4.
- Detection: model_class_id, system_class_id, name, confidence, xyxy, center_xy.
- DetectionFrame: frame_id, captured_at/completed_at (đồng hồ perf_counter), kích thước ảnh, inference_ms, detections và coordinate_space=display_image_pixels. Tọa độ sau phép lật camera, trước resize cửa sổ; chưa calibration.
- InferenceWorker sở hữu model trong một thread, pending tối đa một frame mới nhất. Thay threshold hoặc tắt AI tăng generation, loại kết quả đang chạy thuộc cấu hình cũ. Không gọi GUI từ worker. Exception được chuyển về GUI để báo và dọn tài nguyên.
- GUI chỉ vẽ box lên chính frame inference, kèm tuổi kết quả. Kết quả quá 1 giây chuyển về preview chưa có box. Preview FPS và AI FPS hiển thị riêng. Main thread vẫn đọc camera: lỗi driver bị kẹt có thể gây chờ ở camera.read; inference không giữ GUI.

## Môi trường và bằng chứng

Dùng môi trường deep-learning đã được xác nhận ở Phase 3: .venv-yolo Python 3.12.10, torch 2.11.0+cu128, OpenCV 5.1.0, Ultralytics 8.4.226, CUDA=True. Giữ .venv CPython 3.14.10 và MSYS2 nguyên trạng. Bổ sung dill==0.4.1 vì checkpoint THU-MIG báo thiếu dill khi deserialize. Không sửa checkpoint hoặc alias class kiến trúc. Sau bổ sung, load thành công v10Detect, names={0:cube,1:bottle,2:box,3:can}, inference CUDA thành công. Đây là kiểm chứng checkpoint cụ thể, không cam kết mọi checkpoint THU-MIG đều tương thích.

4 unittest PASS: metadata reordered mapping/center, invalid output, bounded queue/toggle bỏ stale, lỗi worker. Smoke GUI cửa sổ/trackbar PASS. Inference ảnh multi thật trả 8 detection; worker thật chạy 4 frame và giữ frame IDs. SHA-256 model trước/sau không đổi. Chưa đo FPS camera ổn định; chưa xác nhận live C270 và thao tác bằng tay. Các test này không xác nhận độ chính xác nhãn hay cơ khí robot.

Người dùng báo training 50 epochs, imgsz 640, 754 ảnh, P=96.2%, R=94.8%, mAP50=98.9%, mAP50-95=94.6%. Chưa tự tái đánh giá các metric này; giới hạn split chung vật thể/bối cảnh từ Phase 4C vẫn áp dụng. Không training lại.
