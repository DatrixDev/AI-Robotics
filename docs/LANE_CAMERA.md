# Bám giữa hai vạch đen — Python Raspberry Pi

Phạm vi hiện tại chỉ Python, không sửa firmware. Camera OV5647/Picamera2 hoặc MJPEG qua camera_sources hiện có. THRESH_BINARY_INV mặc định, adaptive tùy chọn; histogram/sliding windows/polyfit theo hai biên. Không dùng model/dataset biển báo.

## Chạy

Mô phỏng mặc định, không cần Arduino: `python3 scripts/lane_camera.py --source picamera2`. Laptop: `.venv/Scripts/python.exe scripts/lane_camera.py --source mjpeg --url http://<IP-PI>:8080/stream.mjpg`.

USB thật chỉ khi đã có firmware đúng giao thức và kiểm tra an toàn: cài `python3 -m pip install pyserial` vào môi trường chạy, rồi `python3 scripts/lane_camera.py --source picamera2 --serial-port /dev/ttyACM0`. Không tự cài/thay đổi Pi. S kích hoạt khi CAMERA còn heartbeat; Space dừng và hủy kích hoạt; Q/Esc thoát gửi 0 nếu còn CAMERA. Đây là phím phần mềm, không thay nút ngắt nguồn motor độc lập.

GUI: camera+ROI, bird-eye, binary mask, hai poly/tâm, error/heading, FPS nhận và PWM. Thanh Threshold/Adaptive và KP/KI/KD x0.1 cập nhật trực tiếp, reset PID khi đổi gain. Chỉnh file configs/lane.yaml để lưu lâu dài; slider không tự ghi config. Mặc định Ki0. Camera không flip/crop đầu vào; warp chỉ là ảnh xử lý.

ROI thứ tự dưới trái/trên trái/trên phải/dưới phải theo tỷ lệ ảnh. Cố định vị trí camera rồi đo lane_width_px trên bird-eye. line_width_max_px, min_pixels, window_margin và lane_width_tolerance lọc blob/fit sai. Threshold inverse cho đen trên trắng, Adaptive khi ánh sáng lệch. Bộ lọc hình học không bảo đảm loại mọi bóng đổ/vật đen; cần thử cảnh thực. Tâm box/làn tính pixel, heading là đạo hàm dx/dy của fit, không phải góc xe đã hiệu chuẩn.

PID: error=(tâm làn-tâm ảnh bird-eye)/(nửa chiều rộng ảnh). Left=base+correction, Right=base-correction. Giới hạn correction theo headroom của [0,max_pwm], chỉ tích phân khi không bão hòa. Ki0 bắt đầu bằng PD. Kiểm tra dấu correction bằng bánh kê cao trước chạy sân; không đảo dây/giả định driver. Một biên: ước lượng tâm theo lane_width_px, giảm single_line_speed tối đa single_line_timeout rồi dừng/hủy kích hoạt. Mất hai biên, frame quá camera_timeout hoặc mode/status không hợp lệ: reset, dừng/hủy kích hoạt. S lại để chạy sau sự cố.

## Giao thức USB Serial cho Nano

- 115200 baud, 8N1, ASCII, newline LF; Python chấp nhận CRLF ở trạng thái. Không gửi log/debug lẫn vào cổng này.
- Nano → Pi: `MODE,SENSOR\n` hoặc `MODE,CAMERA\n`. Gửi ngay sau đổi mode và heartbeat mỗi 100ms. Python cần heartbeat trong 500ms; quá hạn thành UNKNOWN. Nano có thể dùng SENSOR khi STOP/IDLE để cấm điều khiển từ Pi. Không có START từ Pi ngoài lệnh M hợp lệ sau khi người dùng nhấn S.
- Pi → Nano: `M,left,right\n`, ví dụ `M,60,55\n`; số nguyên thập phân, PWM không âm. Python cấu hình max_pwm100 mặc định (phạm vi tuyệt đối Nano0..255). Hai trường là PWM bánh trái/phải, không phải tốc độ đo. `M,0,0\n` là dừng.
- Chỉ gửi khi trạng thái CAMERA đã xác nhận và còn hạn; SENSOR/UNKNOWN không gửi M, kể cả PWM0, để không giành điều khiển chế độ sensor. Tần suất tối đa20Hz, stop khẩn có thể gửi ngay. Khi chưa nhấn S, Python gửi 0 ở CAMERA.
- Nano phải độc quyền chọn bộ điều khiển: bỏ qua mọi M trong SENSOR. Khi chuyển chế độ dừng motor và xóa lệnh cũ. CAMERA mới chọn phải đứng yên cho đến lệnh M mới hợp lệ. Nút1/học line do firmware riêng quản lý.
- Nano bắt buộc watchdog độc lập: sau tối đa250ms không có M hợp lệ ở CAMERA thì PWM0. Dừng khi packet sai/quá dài/tràn; parser giới hạn độ dài, đúng3 trường, kiểm tra range; không dùng packet lỗi để refresh watchdog. Khi USB/Pi mất kết nối, chính watchdog Nano bảo đảm dừng. Python không thể cam kết dừng vật lý khi cáp đứt, tiến trình treo hoặc hệ điều hành ngừng lịch.
- Không có checksum/sequence trong định dạng M hiện được yêu cầu; USB framing/range/timeout không thay thế giao thức chống replay. Chỉ một tiến trình được mở cổng, không lưu đệm lệnh qua chuyển mode. Python không reconnect hoặc tự re-arm; Serial lỗi cần đóng/mở lại demo.
- Python parser trạng thái sai định dạng sẽ latch lỗi, hủy kích hoạt. Partial line được ghép nhưng buffer giới hạn4096 bytes; status heartbeat hoàn chỉnh mới cập nhật deadline. Ghi lỗi/thiếu byte cũng latch lỗi.

## Kiểm chứng

Syntax và synthetic hai vạch, tâm/giới hạn PWM/mất làn STOP đã kiểm tra. Serial giả kiểm tra fragmented status, SENSOR/UNKNOWN không gửi, CAMERA gửi đúng M, timeout, PWM0, malformed status, mô phỏng PASS. Chưa kiểm chứng USB thật, camera Pi live, PID/dấu bánh, độ trễ thực, một vạch/bóng đổ trên sân. Test bánh kê cao: xác nhận mode, Start/Stop, rút USB/camera, dừng watchdog trước chạy tốc độ thấp. Không chạy motor trong quá trình triển khai.

Tham khảo ý tưởng: https://github.com/msr-peng/Self_Driving_TurtleBot3 và https://github.com/sanoguzhan/Self-Driving-Car. Không sao chép ROS/raspicam_cv; đây là KIẾN THỨC BỔ SUNG.

Log tiếng Việt: lane_camera ghi terminal và outputs/lane_logs/lane.log (UTF-8, xoay file 2MB, giữ 3 bản cũ). Sự kiện đổi mode, lỗi Serial, camera mất/phục hồi, số vạch, gain, Start/Stop/thoát ghi khi thay đổi. Telemetry tối đa2Hz gồm PWM tính toán và trạng thái gửi; không coi PWM tính là đã gửi hoặc tốc độ đo thực. Kiểm tra syntax/import và ghi/đọc log Unicode trên thư mục tạm PASS; chưa kiểm chứng motor hoặc Pi thật.

Giới hạn đi chậm: max_pwm bắt buộc <=100, base45, cua khi |error|>=0.35 dùng base30; không âm/không quay ngược. Correction có thể hạ bánh trong về0 và bánh ngoài60 khi cua, thay vì giữ cả hai gần tốc độ thẳng. Kiểm tra tổng hợp error±1/±0.5/0 đạt bounds, max_pwm101 bị từ chối. PWM không phải tốc độ thực đo. Chưa xác nhận cua90°: góc vuông có thể mất hai biên, khi đó vẫn dừng, không tự xoay mù.

## Đồng bộ giao thức Nano người dùng cung cấp

Thông số hiện hành thay các mô tả cũ: 9600 8N1, PWM CAMERA0..80, M tối đa30Hz (nhịp thực phụ thuộc frame/xử lý, không bảo đảm thời gian thực). Nano heartbeat500ms, Python timeout1.5s và hỏi ? mỗi500ms. Nhận MODE IDLE/SENSOR/CAMERA, SIGN L/R/F/H/V/S, STOP DONE/TIMEOUT; log cảm biến được bỏ qua ở DEBUG. X dùng dừng khẩn và thoát khi còn CAMERA. Không gửi M trong SENSOR/IDLE/UNKNOWN hoặc đang STOP.

MotorLink.sign(code,event_id) gửi L/R/F/H/V/S một lần mỗi ID sự kiện; caller phải giữ ID ổn định trong một lần gặp biển. S khóa PWM cho đến STOP,DONE; quá4s thiếu DONE gửi X/latch lỗi. Sau DONE phải nhấn S trên bàn phím để kích hoạt lại, không tự chạy. S bàn phím là arm, không phải tự gửi biển STOP. Không reset dedup bằng frame mới. Đây là API Serial, chưa tự ghép model biển báo vào lane_camera; chưa có quyết định cự ly kích hoạt hoặc hành vi rẽ/tốc độ từ L/R/F/H/V. Những mã đó trong Nano chỉ ACK, Pi vẫn phải xử lý hành vi ở bước tích hợp sau. Đèn đỏ/vàng/xanh chưa có mã riêng trong firmware này.

Test Serial giả mode/log sensor/STOP ACK-DONE/dedup/X/PWM80/syntax PASS. Chưa kiểm thử Nano/USB/motor thật, không sửa .ino. Nano watchdog300ms phải thực thi khi mất M; timeout heartbeat Python không thay watchdog. Giữ camera_timeout0.25s, mất làn/camera gửi0 nếu còn CAMERA; khi kết nối đứt không thể đảm bảo dừng vật lý từ Python.

## Giao thức mới đã chốt — thay thế mapping cũ

F tiến, B lùi, L trái, R phải, O xoay360, A tăng tốc, D giảm tốc, S dừng xe, T STOP3giây, X dừng khẩn; TR đỏ, TY vàng, TG xanh. M,left,right LF giữ nguyên. Tất cả packet kết thúc LF, baud9600, PWM CAMERA<=80. Mapping class→ký tự nằm trong configs/traffic_signs.yaml (serial_command), không đổi class ID/model/nhãn.

MotorLink.sign dùng ký tự mới và dedup theo event_id; T khóa PWM chờ STOP,DONE; S/TR tăng generation để caller hủy kích hoạt. Không tự chạy khi TG hoặc STOP,DONE; việc tái kích hoạt do supervisor. B/O không được suy ra từ class camera, chỉ dành bộ điều khiển khác được cấp quyền. Chưa tích hợp Xiaozhi hoặc cấp quyền điều khiển chung cổng Serial.

Firmware Nano đã dán trước đó CHƯA tương thích: nó dùng H/V và S=3giây, chưa hỗ trợ A/D/T/TR/TY/TG. Phải cập nhật firmware phía người dùng trước ghép thật; Python không sửa .ino. API mapping được chuẩn bị, chưa nối YOLO vào quyết định motor/khoảng cách. Test mapping9/syntax PASS, chưa thử xe thật.
