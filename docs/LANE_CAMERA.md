# Bám giữa hai vạch — mô phỏng, chưa kết nối motor

Firmware hiện có duy nhất firmware/original_ps2.ino là PS2 cũ: D2=RDIR, D3=ENB, A0=IN4. Không có BUTTON_1/D2, BUTTON_2/D3 hoặc học line A0–A7. Không sửa file này, không hướng dẫn đấu D2/D3 hay nạp firmware khi chưa có đúng sketch xe 8 mắt. Chưa xác minh driver PWM+DIR hay BTS7960 hai PWM/enable. Cần người dùng gửi đúng .ino đang chạy nút1, board và sơ đồ dây trước khi triển khai state machine/Serial để bảo toàn nút1.

Chạy laptop: `.venv/Scripts/python.exe scripts/lane_camera.py --source mjpeg --url http://<IP-PI>:8080/stream.mjpg`. Trên Pi dùng `python3 scripts/lane_camera.py --source picamera2`. Không SSH/thay Pi tự động. Đây chỉ mô phỏng: S bắt đầu tính PWM; Space emergency stop; Q/Esc thoát. Không mở Serial hay gửi motor.

configs/lane.yaml: ROI thứ tự dưới trái, trên trái, trên phải, dưới phải theo tỷ lệ ảnh; giữ hai biên trong ROI. warp_size320x240 là ảnh xử lý, không đổi camera1296x972. lane_width_px đo trên bird-eye khi camera đã cố định; chỉnh dung sai, margin/min_pixels/độ dày tối đa để loại blob. Mặc định threshold inverse cho hai vạch đen trên trắng; slider Threshold/Adaptive để hiệu chỉnh. Morphology và độ dày chỉ lọc nhiễu đơn giản, chưa đảm bảo loại bóng đổ/vật đen mọi cảnh.

Histogram hai nửa → 9 sliding windows → polynomial bậc2, kiểm tra span và chiều rộng làn. Tâm trung bình hai biên; khi một biên, ước lượng từ lane_width_px và giảm tốc tối đa0.5s. Mất cả hai biên hoặc camera quá0.25s thì STOP/reset; phải S lại sau camera stale. PID mặc định PD Ki0; correction giới hạn theo headroom PWM và chống tích lũy khi bão hòa. Left=base+correction, Right=base-correction; dấu phải kiểm tra bánh kê cao bằng kế hoạch phần cứng sau này. Không coi pixel/heading là mét hoặc bán kính cong thật.

GUI camera+ROI/bird-eye/mask, đường fit/tâm/error/heading/FPS và PWM mô phỏng. Test synthetic hai đường thẳng, tâm, bounds và mất làn/disabled STOP đạt. Chưa kiểm chứng đường cong, bóng đổ thực, mất một vạch trên xe hoặc camera Pi trong phiên này.

Tham khảo: https://github.com/msr-peng/Self_Driving_TurtleBot3 (advanced lane finding trong ROS) và https://github.com/sanoguzhan/Self-Driving-Car (OpenCV/Raspberry Pi/Arduino). Không sao chép code ROS/raspicam_cv. Camera/lane/PID là KIẾN THỨC BỔ SUNG.

Còn thiếu do firmware sai nguồn: state machine MODE_SENSOR/MODE_CAMERA/STOP, debounce, START handshake và Serial watchdog được kiểm chứng cùng logic nút1. Không tạo sketch thay thế đoán chân hoặc giao thức không tương thích. Cần đúng firmware xe trước khi hoàn thành phần này.
