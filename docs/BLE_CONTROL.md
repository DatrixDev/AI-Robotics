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

Mỗi lần ghi chỉ chứa một lệnh. `alo`, ký tự khác và gói dài bị từ chối. AUTH sai không ghi token vào log. Khi ngắt kết nối iPhone đã xác thực, xe nhận yêu cầu dừng. Kết nối lại rồi AUTH và chọn lại chế độ. Dịch vụ tiếp tục quảng bá để cho phép kết nối lại.

Chọn chế độ chỉ cấp quyền cho nguồn tương ứng. Nếu nguồn chưa gửi lệnh/heartbeat trong 2 giây thì về IDLE. Sau gói điều khiển đầu tiên, nguồn phải duy trì gói mới trong 250 ms. Việc chọn lại chế độ là thao tác kích hoạt rõ ràng sau lệnh dừng. BLE không tự khởi chạy chương trình camera hoặc XiaoZhi.

## Một đầu mối UART

Chỉ ble_control mở /dev/serial0. Dịch vụ dùng flock và pyserial exclusive để ngăn mở trùng với tiến trình có tuân thủ khóa. Không chạy các chương trình cũ dùng --serial-port đồng thời với dịch vụ này. pyserial exclusive không thể ngăn mọi chương trình tùy ý mở TTY mà bỏ qua khóa.

Camera có thể dùng cổng nội bộ sẵn có, không mở UART riêng.

```bash
python3 scripts/lane_camera.py --source picamera2 --control-socket /run/ai-robotics/control.sock
```

Nhấn S trong GUI khi đủ hai vạch sau khi chọn BLE 2. Thuật toán làn giữ nguyên. Người chạy camera cần quyền vào socket, mặc định nhóm dialout. Với nguồn SENSOR hoặc XIAOZHI, chương trình phụ trách nguồn đó phải tích hợp client socket theo giao thức dưới đây. Phần hội thoại chưa được chỉnh sửa.

Socket Unix chỉ dành cho tiến trình cục bộ có quyền file. Một kết nối gửi một JSON kèm newline và nhận một JSON kèm newline.

```json
{"action":"status"}
```

Phản hồi có mode, nano, simulation và epoch. Mỗi lần chuyển chế độ/dừng epoch thay đổi. Client giữ epoch của phiên đã kích hoạt và gửi gói tiếp theo.

```json
{"source":"CAMERA","epoch":"gia-tri-tu-status","command":"M,35,35"}
{"source":"SENSOR","epoch":"gia-tri-tu-status","command":"HEARTBEAT"}
{"source":"XIAOZHI","epoch":"gia-tri-tu-status","command":"F"}
{"command":"X"}
```

Mỗi gói là một ví dụ độc lập. Không lấy epoch mới để phát lại hàng đợi lệnh cũ. HEARTBEAT chỉ dành cho SENSOR, chuyển thành HB xuống UART. CAMERA phải có gói PWM mới; XIAOZHI phải có gói điều khiển mới. PWM camera giới hạn 0..80. Dừng S/TR từ nguồn đang có quyền sẽ chuyển thành X và khóa phiên. T từ nguồn điều khiển giữ ý nghĩa STOP 3 giây theo firmware; BLE T có nghĩa dừng khóa, được chuyển thành X. Ký tự L/R/F/A/D/T/TR/TY/TG giữ mapping hiện tại, source không đúng chế độ bị từ chối.

## UART và phần firmware bạn cần bổ sung

Baud 9600, 8N1, mỗi dòng kết thúc LF. Cổng mặc định /dev/serial0, đổi bằng --port. Trong raspi-config, tắt login shell qua Serial và bật phần cứng UART, khởi động lại nếu được yêu cầu. Kiểm tra `ls -l /dev/serial0` trước khi chạy thật. Cấu hình Bluetooth/UART thay đổi theo model Pi, cần kiểm tra cổng thực tế sau khi bật Bluetooth. Giữ sơ đồ chuyển mức điện áp đã xác minh cho Nano TX 5V vào Pi RX 3,3V.

Python gửi X trước mỗi MODE. Nano cần bổ sung các dòng sau, firmware hiện tại chỉ báo MODE sẽ chưa đủ.

| Pi gửi | Nano cần thực hiện và trả lời |
| --- | --- |
| X | Dừng, hủy lệnh cũ, khóa motor; trả MODE,IDLE |
| MODE,SENSOR | Chọn cảm biến, giữ quy trình học line; trả MODE,SENSOR |
| MODE,CAMERA | Chọn camera và chờ PWM; trả MODE,CAMERA |
| MODE,XIAOZHI | Chọn nguồn XiaoZhi; trả MODE,XIAOZHI |
| ? | Trả MODE hiện tại |
| HB | Heartbeat SENSOR do BLE chọn, cập nhật watchdog 300 ms |
| M,left,right | Chỉ CAMERA, PWM 0..80 |
| L/R/F/A/D/S/T/TR/TY/TG | Xử lý theo quy ước điều khiển và chế độ |

Nano cần trả MODE định kỳ tối đa 500 ms, watchdog 300 ms cho điều khiển từ Pi và STOP,TIMEOUT khi quá hạn. Nano cần nhận HB trong SENSOR do BLE chọn, cập nhật watchdog và dừng khi quá 300 ms không có HB. HB không được tự khởi động lại sau X. Python sẽ gửi X khi nguồn SENSOR mất heartbeat trong lúc Pi còn hoạt động. Việc học line độc lập bằng nút cần được firmware phân biệt với SENSOR được BLE cấp quyền. STOP 3 giây dùng timer không chặn; motor tiếp tục bị khóa khi chưa có yêu cầu chạy hợp lệ. MODE chỉ xác nhận chọn nguồn, không có nghĩa xe đã chạy. Log “Đã ghi UART” chỉ xác nhận ghi byte, trạng thái nano chỉ đổi khi nhận MODE.

Lệnh thử UART thật sau khi đã xác minh firmware và dây nối, với bánh kê khỏi mặt đất.

```bash
sudo python3 scripts/ble_control.py --live --port /dev/serial0
```

Không nhận MODE phù hợp thì server từ chối lệnh điều khiển. Sau dừng, PWM cũ bị từ chối nhờ mode và epoch. Mất camera do lane_camera xử lý, mất nguồn điều khiển/status do broker xử lý, mất Pi do watchdog Nano xử lý.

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
