# Xe tự hành thông minh ứng dụng AI nhận diện biển báo giao thông

AI-Powered Autonomous Vehicle with Traffic Sign Recognition.


Camera OV5647 CSI: sensor/output 1296×972 10-bit, 4:3, mục tiêu 46.34 FPS, buffer4 queuefalse, không lật/crop. FPS GUI đo từ frame nhận. MJPEG giữ một frame mới nhất, timeout 3 giây và reconnect 1 giây. URL có thể là trang HTML chứa img stream hoặc endpoint trực tiếp. USB dùng selector cũ. Picamera2 chỉ import trên Pi, kiểm tra sensor_modes trước configure và dùng FrameDurationLimits.

```bash
# Raspberry Pi OS, từ project; tự triển khai, không SSH tự động
sudo apt install python3-picamera2 python3-opencv python3-yaml
python3 scripts/pi_camera_stream.py --port 8080
```

```powershell
# Windows
.\.venv\Scripts\python.exe scripts/collect_dataset.py --source mjpeg --url http://datrixdev.local:8080/stream.mjpg
.\.venv\Scripts\python.exe scripts/collect_dataset.py --source usb
.\.venv\Scripts\python.exe scripts/auto_label.py --manual
.\.venv-label\Scripts\python.exe scripts/review_labels.py
.\.venv\Scripts\python.exe scripts/prepare_dataset.py
.\.venv\Scripts\python.exe scripts/prepare_dataset.py --export
.\.venv-yolo\Scripts\python.exe scripts/03b_yolo_camera.py --source mjpeg --url http://datrixdev.local:8080/stream.mjpg
```

Pi trực tiếp: `python3 scripts/collect_dataset.py --source picamera2` hoặc realtime tương tự. Khi mDNS lỗi, thay hostname bằng IP Pi. Server mới cung cấp /stream.mjpg; endpoint server Pi hiện có cần kiểm tra thực tế.

Collector giữ GUI: 1–6 chọn class, M single/multi, B background, X thủ công, A tự động, N nhóm mới, Q thoát. Thanh interval x0.1s và duplicate-distance điều chỉnh; ngưỡng 0 tắt lọc. Ảnh nguyên kích thước, không overlay. Metadata ghi session/nguồn/thời gian/class/kích thước. Mục tiêu tham khảo 150 ảnh/class +100 background. Thu nhiều session khác cảnh/ánh sáng.

Auto-label --manual không tải model và tạo bản ghi trống để vẽ box. Chạy không --manual trong .venv-label mới dùng DINO; proposal không phải ground truth, phải xác nhận class trái/phải/20/40/STOP trong reviewer. Không tạo box giả. Reviewer giữ move/resize/add/delete/undo/save, 1–6, tên Việt, xác nhận background khi nhãn rỗng. Save lưu reviewed/progress; không chạy đồng thời generator/reviewer.

Prepare kiểm tra ảnh giải mã/thiếu metadata/nhãn, class/box, background/review và aHash gần trùng. Chia toàn session kết hợp nhóm ảnh gần trùng (aHash<=6), dự kiến 70/20/10; tỷ lệ thực tế/class theo split được ghi trong audit. Ít hơn 3 nhóm độc lập thì báo lỗi thay vì chia frame ngẫu nhiên. ZIP trong outputs/traffic_preparation/<run>/traffic_signs_yolo.zip. Hash chỉ là heuristic, không chứng minh độc lập bối cảnh. Không sửa nguồn.

Notebook `notebooks/traffic_signs_yolov10_colab.ipynb`: upload ZIP, train YOLOv10n 50 epochs/640/batch16/workers2/seed42, flip ngang/dọc=0, rotation3°. Theo Helmet Safety Finetuning cells index 1–4,15,18,20,23; camera/network là KIẾN THỨC BỔ SUNG. Tải best về models/traffic_signs.pt. Chưa chạy notebook/training.

Realtime thiếu checkpoint mở preview-only; có checkpoint xác minh sáu tên, v10Detect, worker một pending frame, A toggle và confidence. Chưa có model giao thông nên chưa kiểm chứng inference giao thông. Chưa kiểm chứng OV5647/Picamera2/endpoint mạng thật. Không triển khai motor/serial/vật cản/biên đường.
