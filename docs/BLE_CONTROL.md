# Điều khiển chế độ bằng BLE trên Raspberry Pi

Đây là phần kiến thức bổ sung về BlueZ, UART và systemd. Chưa kiểm chứng trên Pi thật. Server mặc định mô phỏng. iPhone dùng nRF Connect ghi UTF-8 vào characteristic 12345678-1234-5678-1234-56789abcdef1, service kết thúc abcdef0, tên quảng bá AI-Robotics.

## Cài đặt

Chạy trên Pi trong thư mục dự án. Python hệ thống dùng các package Debian.

```bash
sudo apt update
sudo apt install bluez python3-dbus python3-gi python3-serial rfkill
sudo systemctl enable --now bluetooth
sudo install -d -m 700 /etc/ai-robotics
sudo sh -c 'umask 077; openssl rand -hex 32 > /etc/ai-robotics/ble.token'
sudo cat /etc/ai-robotics/ble.token
```

Giữ token riêng, không đưa vào Git. Chỉ người biết token mới được gửi lệnh. Không cố định MAC iPhone. BlueZ quản lý bond và địa chỉ riêng tư, mỗi kết nối phải xác thực lại. Nếu token lộ, tạo lại bằng lệnh openssl phía trên rồi khởi động lại server.

## Thử BLE với mô phỏng

```bash
sudo python3 scripts/ble_control.py --pairing-window 120 --socket /run/ai-robotics/control.sock
```

Trong 120 giây đầu, kết nối AI-Robotics bằng nRF Connect. Ghi characteristic ở dạng Text/UTF-8, Write with response. Lần ghi đầu dùng `AUTH <token>` thay `<token>` bằng giá trị vừa tạo. Characteristic yêu cầu kết nối mã hóa nên iPhone có thể yêu cầu Pair. Agent chỉ chấp nhận ghép đôi trong cửa sổ này. Sau đó gửi một trong các chuỗi sau.

| BLE | Yêu cầu |
| --- | --- |
| 1 | SENSOR, cảm biến 8 mắt |
| 2 | CAMERA, bám hai vạch |
| 3 | XIAOZHI, điều khiển từ hội thoại |
| T | Dừng, khóa toàn bộ lệnh motor |

Mỗi lần ghi chỉ chứa một lệnh. `alo`, ký tự khác và gói dài bị từ chối. AUTH sai không ghi token vào log. Khi iPhone ngắt kết nối, mode 1 tiếp tục dò line. Mode 3 dừng bằng T. Sau khi kết nối lại, gửi AUTH trước khi điều khiển.

Pi tự gửi HB mỗi 1,5 giây trong mode 1 và 3. Nano quản lý watchdog 4,5 giây và thời lượng lệnh thoại. Mode 2 chỉ dành chỗ, broker từ chối PWM.

## Một đầu mối UART

Chỉ ble_control mở /dev/serial0. Dịch vụ dùng flock và pyserial exclusive để ngăn mở trùng với tiến trình có tuân thủ khóa. Không chạy các chương trình cũ dùng --serial-port đồng thời với dịch vụ này. pyserial exclusive không thể ngăn mọi chương trình tùy ý mở TTY mà bỏ qua khóa.

Socket Unix chỉ dành cho tiến trình cục bộ có quyền file. Một kết nối gửi một JSON kèm newline và nhận một JSON kèm newline.

```json
{"action":"status"}
```

Phản hồi có mode, nano, simulation và epoch. Mỗi lần chuyển chế độ/dừng epoch thay đổi. Client giữ epoch của phiên đã kích hoạt và gửi gói tiếp theo.

```json
{"source":"SENSOR","epoch":"gia-tri-tu-status","command":"TR"}
{"source":"XIAOZHI","epoch":"gia-tri-tu-status","command":"F"}
{"command":"T"}
```

Mỗi gói là một ví dụ độc lập. Không lấy epoch mới để phát lại hàng đợi lệnh cũ. TR, TY và TG được gửi nguyên vẹn. T dừng và khóa phiên. Các alias cũ S/X từ socket cũng phát T xuống UART.

## UART và phần firmware bạn cần bổ sung

Baud 9600, 8N1, mỗi dòng kết thúc LF. Cổng mặc định /dev/serial0, đổi bằng --port. Trong raspi-config, tắt login shell qua Serial và bật phần cứng UART, khởi động lại nếu được yêu cầu. Kiểm tra `ls -l /dev/serial0` trước khi chạy thật. Cấu hình Bluetooth/UART thay đổi theo model Pi, cần kiểm tra cổng thực tế sau khi bật Bluetooth. Dùng TX Pi → RX Nano và GND chung. Pi gửi T trước số chế độ 1/2/3. Trạng thái phản ánh yêu cầu trên Pi. Nếu Pi mất nguồn hoặc dây TX bị ngắt, hành vi thực tế phụ thuộc firmware: mode 1 cần tiếp tục tự dò bằng cảm biến khi thiếu HB.

Lệnh thử UART thật sau khi đã xác minh firmware và dây nối, với bánh kê khỏi mặt đất.

```bash
sudo python3 scripts/ble_control.py --live --port /dev/serial0
```

Sau dừng, PWM cũ bị từ chối nhờ mode và epoch. Mất camera do lane_camera xử lý, thời gian thực hiện lệnh thoại do Nano xử lý.

## Tự khởi động bằng systemd

Đặt checkout ở /opt/AI-Robotics hoặc sửa WorkingDirectory và ExecStart trong file service cho đúng đường dẫn thật. Không tạo bản sao dataset/model để cài dịch vụ.

```bash
sudo cp deploy/systemd/ai-robotics-ble.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now ai-robotics-ble
journalctl -u ai-robotics-ble -f
```

Service tự bật Bluetooth và quảng bá, mặc định mô phỏng, chỉ nhận bond đã có và token đúng. Ghép đôi lần đầu bằng cách dừng service rồi chạy lệnh --pairing-window phía trên, sau đó Ctrl+C và start service lại. Không cần bluetoothctl cho các lần khởi động. Nếu đổi sang chạy thật, dùng `sudo systemctl edit ai-robotics-ble`.

```ini
[Service]
ExecStart=
ExecStart=/usr/bin/python3 /opt/AI-Robotics/scripts/ble_control.py --live --port /dev/serial0
```

Sau khi sửa chạy `sudo systemctl daemon-reload` và `sudo systemctl restart ai-robotics-ble`. Mỗi lần restart bắt đầu ở IDLE. Người dùng socket cần nhóm dialout, ví dụ `sudo usermod -aG dialout "$USER"`, rồi đăng nhập lại.

## Giới hạn kiểm chứng

Đã kiểm tra cú pháp Python và logic giả lập chuyển chế độ, dừng khóa, epoch, nguồn độc quyền và watchdog. BlueZ advertising/GATT, pairing iPhone, UART GPIO, quyền D-Bus, systemd và motor cần kiểm chứng trên Pi thật. Không có thao tác cài đặt hay chạy motor từ máy phát triển. Tài liệu API dùng để triển khai là https://bluez.readthedocs.io/en/latest/gatt-api/.
