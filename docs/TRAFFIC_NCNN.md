# YOLOv10n trên Raspberry Pi 4

Cấu hình của traffic_service nằm ở configs/traffic_runtime.yaml. YAML nhận pytorch hoặc ncnn, imgsz 320, 416 hoặc 640. Mặc định giữ PyTorch 640 cho tới khi đo trên Pi. Worker dùng CPU, giới hạn mặc định hai lõi Linux cho tiến trình traffic (gồm cả preview), OpenCV một thread. Xiaozhi và broker vẫn được hệ điều hành lập lịch riêng. Preview chỉ encode khi có người xem.

## Export và triển khai

Tại root trên Windows, dùng môi trường YOLO hiện có.

```powershell
.\.venv-yolo\Scripts\python.exe -m pip install ncnn pnnx==20260526
.\.venv-yolo\Scripts\python.exe scripts/export_traffic.py
```

Lần export đã thực hiện với Ultralytics 8.4.226. Mỗi thư mục models/traffic_{320,416,640}_ncnn_model tương ứng đúng một kích thước. Script từ chối ghi đè bản đã có. Sao chép cả ba thư mục sang models/ trên Pi cùng các script và YAML đã cập nhật. Giữ traffic_signs_9classes.pt cho rollback. Cài ncnn vào môi trường Python của traffic service; pnnx chỉ cần trên máy export. Kiểm tra môi trường bằng systemctl cat ai-robotics-traffic. Sau khi đổi backend hoặc imgsz, chạy sudo systemctl restart ai-robotics-traffic và xem journalctl -u ai-robotics-traffic -f. Để rollback backend, đặt backend: pytorch và imgsz: 640 rồi restart worker. Nếu cần khôi phục cả logic kích hoạt cũ, giải nén backup vào thư mục riêng và chép lại scripts cùng configs tương ứng trước khi restart.

## Hiệu chuẩn khoảng cách

1. Giữ nguyên góc lắp camera. Dùng biển hướng mặt về camera, đo bề rộng thật W (cm) của chính phần đối tượng mà box bao quanh. Đối với đèn, đo phần đèn được gán nhãn. Các class có kích thước khác nhau cần width_cm riêng.
2. Đặt biển ở khoảng cách đã đo D (cm) từ camera. Lấy bề rộng box w bằng pixel trên **ảnh gốc** rộng 1296. Nếu đo trên preview rộng 640 thì nhân w với 1296/640. Tính focal_px = w × D / W. Lặp lại ở vài khoảng cách gần ngưỡng và dùng trung vị.
3. Điền focal_px, sign_width_cm và trigger_cm trong configs/traffic_runtime.yaml. Ví dụ cú pháp override riêng một class bên trong classes là stop: {width_cm: 8, trigger_cm: 40}. Đây chỉ là ví dụ. Dùng kích thước và khoảng cách đã đo của xe.
4. Trong mode 1 mô phỏng, preview hiển thị khoảng cách, WAITING hoặc CONFIRMED. Phép tính là Z = focal_px × W / w, có điều chỉnh theo chiều rộng khung hình. Biển nghiêng, box bị cắt và vật cùng class nhưng khác kích thước có thể làm sai ước lượng. Kiểm tra cả biển xa, gần, che khuất và lặp lại trước khi dùng UART thật.

Mặc định confidence 0.7. Một mã cần xuất hiện đủ gần trong ba kết quả mới liên tiếp. STOP rồi đến đèn đỏ được ưu tiên. Biển đã gửi phải vắng mặt 1,5 giây mới được ghi nhận lại. Xe dùng UART một chiều; CONFIRMED thể hiện điều kiện nhận diện, không phải phản hồi thực thi từ Nano.

## Benchmark

Trên laptop (PowerShell):

```powershell
.\.venv-yolo\Scripts\python.exe scripts/benchmark_traffic.py --data outputs/traffic_preparation/20261214_222811_177125/traffic_signs_yolo/data.yaml
```

Trên Pi, chép nguyên traffic_signs_yolo của cùng lần chuẩn bị dữ liệu sang máy. Chạy khi xe đứng yên, dùng Python của traffic service có ultralytics, torch, opencv, ncnn, psutil và matplotlib. Ví dụ từ thư mục gốc:

```sh
.venv-yolo/bin/python scripts/benchmark_traffic.py --data ~/traffic_signs_yolo/data.yaml --threads 2
```

Mỗi lần chạy tạo outputs/benchmark/<máy>_<thời gian>/. So sánh split.sha256 giữa hai máy. Script chỉ ghi cache nhãn trong bản sao tạm. Mỗi cấu hình chạy trong tiến trình riêng. Đường cong và confusion matrix PNG ở thư mục từng cấu hình, cùng classes.csv. Summary.csv (tên file thực tế summary.csv) chứa chỉ số tổng; speed_accuracy.png và selection.txt tổng hợp sáu lần đo.

FPS và latency đo predict batch 1 sau warm-up, gồm tiền xử lý và hậu xử lý, bỏ thời gian đọc file. CPU phần trăm tính theo thời gian CPU của tiến trình (100% là một lõi). RAM là RSS lớn nhất lấy mẫu sau mỗi ảnh; nhiệt độ là mẫu lớn nhất từ thermal_zone0 nếu có. Đây là phép đo offline. Khi dùng trên xe, kiểm tra thêm preview, wake word và tuổi ảnh dưới tải đồng thời. Đo camera FPS thực tế qua preview. F1 tổng là trung bình F1 các class tại điểm vận hành của validator. PR/mAP dùng ngưỡng quét thấp, độc lập ngưỡng kích hoạt 0.7. Quy tắc đề xuất chọn FPS cao nhất trong nhóm cách mAP50-95 tốt nhất tối đa 0.02. Xem riêng recall của STOP/đèn đỏ và nhiệt độ trước khi triển khai lựa chọn trên Pi.
