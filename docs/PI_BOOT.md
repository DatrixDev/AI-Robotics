# Khởi động xe bằng công tắc nguồn

## Cài một lần trên Pi

Dùng tài khoản Pi thường đang chạy được Xiaozhi và camera. Trong thư mục gốc AI-Robotics, cài dependency hệ thống và kiểm tra UART.

```sh
sudo apt install bluez python3-dbus python3-gi python3-serial python3-picamera2 openssl
ls -l /dev/serial0
```

Nếu chưa có UART, dùng raspi-config → Interface Options → Serial Port, tắt login shell trên serial, bật hardware serial rồi reboot. Thêm tài khoản chạy dịch vụ vào nhóm dialout nếu cần. Dùng môi trường YOLO trên Pi có thể import Picamera2 hệ thống, OpenCV, PyYAML, torch và ultralytics tương thích checkpoint. Kiểm tra có models/traffic_signs_9classes.pt. Dừng các chương trình cũ đang mở camera, UART hoặc chạy bản Xiaozhi thứ hai.

## Nối Xiaozhi một lần

Bộ cài liệt kê module trong ~/py-xiaozhi-ai-iot/src/vehicle và MCP có tham chiếu vehicle. Trong callback thực thi lệnh xe hiện có, thay thao tác ghi serial bằng lời gọi dưới đây. Giữ nguyên đăng ký MCP, micro, loa, wake word. Systemd cung cấp PYTHONPATH để import module.

```python
from control_client import voice_command

# Trong callback sau khi đã đổi ý định thoại thành ký tự:
reply = voice_command(command)
```

Tiến/lùi/trái/phải/xoay/dừng tương ứng F/B/L/R/O/T. Callback async có thể dùng await asyncio.to_thread(voice_command, command). Báo lỗi cho người dùng nếu callback gặp OSError hoặc ValueError. Thành công nghĩa là broker chấp nhận yêu cầu. Bỏ cả thao tác mở serial lúc khởi tạo trong module xe. Kiểm tra main.py của bản Xiaozhi cài trên Pi hỗ trợ --mode cli --protocol websocket và hoạt động không cần terminal. Phần nối này cần áp dụng trong repo riêng trên Pi.

## Cài service

```sh
python3 scripts/install_pi_services.py
```

Mặc định mô phỏng. Khi cần chỉ định môi trường khác, truyền --yolo-python và --voice-python với đường dẫn Python thực tế, --voice-dir cho thư mục Xiaozhi. Bộ cài kiểm tra import và nạp checkpoint trước khi cài. Để dùng UART thật sau kiểm tra mô phỏng, chạy lại cùng lệnh với --live. Broker bắt đầu ở IDLE. Với Serial Monitor, thử lúc nguồn motor đã tắt. Mở monitor 9600 trên đường xuất log của Nano, tránh để thiết bị khác cùng phát vào D0. Pi dùng TX sang D0 và GND chung. Broker không đọc phản hồi Nano.

Ghép đôi iPhone theo [hướng dẫn BLE](BLE_CONTROL.md). Sau mỗi lần kết nối, ghi AUTH kèm token rồi chọn mode trong nRF Connect. Khi ghép đôi lần đầu cần mở cửa sổ pairing có thời hạn. Giữ token riêng trên Pi.

## Kiểm tra

1. Reboot Pi. Xác nhận iPhone thấy AI-Robotics và chưa chọn mode. Quan sát journal trước khi thử UART thật.
2. Gửi 1. Monitor dự kiến hiện PI GUI: T rồi PI GUI: 1, tiếp theo HB mỗi khoảng 1,5 giây. Đưa biển phải trước camera, chờ R. Giữ nguyên biển để kiểm tra chống lặp. Đưa ra khỏi hình ít nhất 1,5 giây rồi đưa lại để kiểm tra lần gặp mới. Thử TR, TY, TG. Nano dùng nút vật lý để bắt đầu dò line theo firmware của bạn.
3. Chọn 2. Quan sát T rồi 2. Chế độ này để trống.
4. Chọn 3 rồi nói lệnh tiến. Kiểm tra T, 3 rồi F và HB. Ngắt BLE, kiểm tra T. Trong mode 1, ngắt BLE và kiểm tra Nano tiếp tục dò line. Mất nguồn Pi khi ở mode 3 cần kiểm tra watchdog 4500 ms bằng firmware thật.
5. T trên BLE dừng và yêu cầu chọn lại mode. Log UART của Pi chỉ chứng minh đã ghi dữ liệu. Đối chiếu log Nano để xác nhận nhận lệnh. Firmware phải hỗ trợ HB và watchdog như giao thức đã chốt.

## Quản lý từng service

Thay giá trị unit bằng ai-robotics-ble, ai-robotics-traffic hoặc ai-robotics-xiaozhi.

```sh
unit=ai-robotics-traffic
systemctl status "$unit"
journalctl -b -u "$unit" -f
sudo systemctl restart "$unit"
sudo systemctl disable --now "$unit"
sudo systemctl enable --now "$unit"
```

Cả ba service được enable và tự restart. Dừng worker trước broker khi bảo trì cả hệ thống. Kiểm tra thực địa còn gồm khởi động nguội, kết nối lại iPhone, thời gian inference so với giới hạn tuổi ảnh, FPS thực đo, liên kết MCP và quyền camera/âm thanh khi chạy bằng systemd.

Để mở cửa sổ ghép đôi sau khi cài, dừng broker bằng sudo systemctl stop ai-robotics-ble, chạy sudo python3 scripts/ble_control.py --pairing-window 120, ghép đôi rồi nhấn Ctrl+C và chạy sudo systemctl start ai-robotics-ble. Dùng token bộ cài đã tạo.

## Livestream debug trên Chrome
Sau khi cập nhật mã, restart ai-robotics-traffic một lần để nạp phiên bản mới. Chạy python3 scripts/traffic_preview.py --start bằng user của service, chọn mode 1 rồi mở http://IP-CUA-PI:8080/ trong mạng nội bộ. Trang phát MJPEG 640×480 với mục tiêu 15 FPS. Camera FPS và YOLO FPS lần lượt là tốc độ thu ảnh và tốc độ trả kết quả suy luận. Box quá hạn tự ẩn. Dùng python3 scripts/traffic_preview.py --stop để đóng cổng. Sau reboot, preview mặc định tắt.
