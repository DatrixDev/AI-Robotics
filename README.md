

Thêm class6 red_light (Đèn đỏ) vào model chung; ID0–5 giữ nguyên. Collector phím7; reviewer/auto-label/prepare dùng YAML tự mở rộng. Model6 class hiện tại vẫn được phép inference nhưng chưa nhận đèn đỏ. Nhãn cũ giữ nguyên. Chụp box toàn cụm đèn giao thông đang sáng đỏ nhất quán; không gán red_light cho đèn tắt/vàng/xanh. Cần bổ sung dữ liệu thật và fine-tune rồi đánh giá7 class; chưa training. ZIP review cũ6 class không được nhập bằng cách đổi manifest tự động.

Người dùng xác nhận thêm đủ đèn đỏ/vàng/xanh: ID6/7/8, collector phím7/8/9, tổng9 class chung model; ID0–5 giữ nguyên. Reviewer/auto-label/prepare dùng YAML động. Không thêm class đèn tắt; đèn tắt không được gán màu giả. Kiểm tra mapping9, checkpoint metadata9 và cú pháp collector PASS. Chưa training hoặc thay nhãn/model cũ.

## Chọn chế độ bằng BLE

Dùng nRF Connect gửi 1 (cảm biến), 2 (camera), 3 (XiaoZhi), T (dừng khóa). Server mặc định mô phỏng và sở hữu UART tập trung. Xem [hướng dẫn BLE, giao thức Nano và systemd](docs/BLE_CONTROL.md).

Cài ba dịch vụ tự khởi động trên Pi và thử bằng Serial Monitor theo [hướng dẫn khởi động xe](docs/PI_BOOT.md).

[Export NCNN FP32, hiệu chuẩn khoảng cách, benchmark và rollback](docs/TRAFFIC_NCNN.md).
