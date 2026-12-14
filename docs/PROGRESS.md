# Tiến độ giao thông

2026-12-13: Đã triển khai camera MJPEG/USB/Picamera2, collector sáu class, annotation/reviewer, audit/session-hash split/ZIP, notebook YOLOv10n và realtime preview thiếu model. Kiểm tra trước: 4 worker tests, GUI OpenCV/Tk, export fixture đạt; chưa có dataset/model giao thông. Pi hostname chưa phân giải, chưa kiểm chứng camera thật.

Dọn dẹp: tách dependency prepare khỏi module sorting; xóa code/tài liệu riêng đề tài cũ. Dữ liệu/model/kết quả cũ lưu ngoài repository, SHA-256 kiểm chứng trước khi gỡ bản nội bộ. Không training hoặc push.

Archive: D:/HOCTAP/MLOPS ENGINEER/AI/AI-Robotics-archive-20261213_161031 — 5324 file đã xác minh SHA-256 trước chuyển. Sau dọn: syntax 13 script, import camera/config/auto-label/prepare, reviewer (.venv-label), inference (.venv-yolo) PASS.

## Sửa nhấp nháy collector MJPEG
Nguyên nhân: read() trả False khi frame đã được consume, GUI thay bằng canvas đen dù stream Connected. Collector chuyển sang latest() trả bản sao frame giữ lại + tuổi/sequence, không consume; GUI xử lý phím mỗi 15ms, không thay đen giữa hai frame. Frame đen toàn pixel/không hợp lệ bị chặn publish; capture đọc raw mới nhất và chặn tuổi >3s, không lưu overlay. Khi mất kết nối giữ hình cũ và hiển thị tuổi/RX0, không chụp ảnh cũ. Kiểm tra syntax/retention/copy isolation/reject black/stale PASS trên frame tổng hợp1296x972. Chưa kiểm chứng live Pi trong phiên này. Server không sửa.

## Sửa MULTI và bộ đếm
Metadata thực tế MULTI kế thừa class STOP [5]. Đã tách bộ đếm MULTI khỏi single-class, tính lại thống kê từ image_mode; capture MULTI mới ghi phạm vi tìm kiếm cả 6 class. Auto-label candidate_classes dùng toàn bộ 6 class cho mọi Multi kể cả metadata cũ [5]; prompt riêng từng biển từ YAML, không còn prompt chung traffic sign rồi gán tất cả thành STOP. Không yêu cầu đủ 6 class xuất hiện trong ảnh. Ảnh/metadata/annotation cũ giữ nguyên; annotation tồn tại vẫn skip để tránh ghi đè. Kiểm tra syntax, class candidates, prompts và counter metadata PASS. Chưa chạy DINO xác minh chất lượng nhận diện.

## 2026-12-14 Phân công review
Backup trước triển khai: outputs/review_backups/annotations_20261214_003621.zip, đã xác minh từng byte lúc tạo. Thêm review_exchange.py, menu nhóm và ZIP/import conflict check, không đổi prepare/train. Kiểm tra grouping8 nhóm, ZIP/dry-run/conflict/import/idempotence fixture PASS; menu Tk smoke PASS. Không chạy auto-label. Có 10 annotation thay đổi bên ngoài trong thời gian phiên (các thao tác triển khai chỉ ghi script/docs và fixture tạm); không khôi phục hoặc ghi đè chúng. Chưa kiểm thử vòng chia sẻ bằng tay giữa hai máy.

## 2026-12-14 — Chuột trực tiếp và autosave reviewer
Bỏ bộ nút chuyển chế độ: trái vùng trống vẽ, trong box di chuyển, cạnh/góc resize; phải chọn/cycle các box chồng nhau, Tab/listbox vẫn chọn chính xác. 1–6 đổi class và autosave, Delete autosave, CtrlZ/CtrlY undo/redo có lưu. Lưu sau release, trước chuyển ảnh/nhóm/đóng khi có thay đổi, không hỏi xác nhận lưu thông thường. Vẫn chặn thay đổi ngoài chương trình. Ghi tạm cùng thư mục + flush/fsync + os.replace từng file; JSON là authoritative, không có transaction nguyên tử giữa TXT/JSON nếu tắt giữa hai lần replace. Lưu vị trí nhóm/ảnh ở dataset/.review_progress.json. Kiểm tra syntax và Tk fixture draw/move/resize/class/delete/undo/redo/cursor PASS; không sửa nhãn thật, chưa kiểm thử tay toàn phiên.

## Bám hai vạch — triển khai mô phỏng
Thêm configs/lane.yaml, lane_detection.py/lane_control.py/lane_camera.py. Synthetic syntax/two-black-lines/center/PWM bounds/disabled+lost STOP PASS. Firmware hiện có PS2 xung đột D2/D3/A0 với mô tả xe8mắt; không có file Arduino mới trong attachments. Chưa sửa firmware/Serial/state machine, cần đúng .ino nút1 để bảo toàn logic. Không chạy động cơ, không sửa pipeline biển báo. Chi tiết LANE_CAMERA.md.

## Python lane + USB Serial
Theo yêu cầu mới, Arduino do người dùng triển khai riêng; không còn chờ firmware để hoàn thiện Python. Thêm lane_serial.py, tích hợp --serial-port (mặc định mô phỏng), MODE heartbeat gate, hủy kích hoạt/reset khi lỗi/chuyển mode, M,left,right LF chỉ CAMERA, gain sliders Kp/Ki/Kd. Serial giả PASS các trường hợp mode/fragment/timeout/stop/lỗi; chưa kiểm chứng USB hoặc motor thật. Giao thức/watchdog bắt buộc Nano ghi đầy đủ trong LANE_CAMERA.md. Không sửa .ino hoặc pipeline biển báo.

Log tiếng Việt: lane_camera ghi terminal và outputs/lane_logs/lane.log (UTF-8, xoay file 2MB, giữ 3 bản cũ). Sự kiện đổi mode, lỗi Serial, camera mất/phục hồi, số vạch, gain, Start/Stop/thoát ghi khi thay đổi. Telemetry tối đa2Hz gồm PWM tính toán và trạng thái gửi; không coi PWM tính là đã gửi hoặc tốc độ đo thực. Kiểm tra syntax/import và ghi/đọc log Unicode trên thư mục tạm PASS; chưa kiểm chứng motor hoặc Pi thật.

Giới hạn đi chậm: max_pwm bắt buộc <=100, base45, cua khi |error|>=0.35 dùng base30; không âm/không quay ngược. Correction có thể hạ bánh trong về0 và bánh ngoài60 khi cua, thay vì giữ cả hai gần tốc độ thẳng. Kiểm tra tổng hợp error±1/±0.5/0 đạt bounds, max_pwm101 bị từ chối. PWM không phải tốc độ thực đo. Chưa xác nhận cua90°: góc vuông có thể mất hai biên, khi đó vẫn dừng, không tự xoay mù.

Sửa import review: không bỏ qua sớm nhãn chỉ vì trùng portable_base. Nếu nhãn khác máy chính nhưng trùng baseline ZIP, báo xung đột rõ ràng thay vì Không có thay đổi. Có thể xảy ra khi thành viên dùng Xuất ZIP lại sau review; chưa xác nhận ZIP cụ thể. Không nhập/ghi đè nhãn thật.

## Nhập nhãn Thuần theo xác nhận người dùng
Đã dùng nhãn Thuần cho 118 ảnh Rẽ trái từ D:/HOCTAP/thuan_re_trai_done (100 ảnh box khác bản máy chính). Backup toàn annotations đã xác minh từng byte: outputs/review_backups/before_thuan_import_20261214_084855_213025.zip. Chỉ nhận boxes/reviewed/background_confirmed, giữ image path/metadata gốc. JSON/TXT118 ảnh và hash ảnh trước/sau kiểm tra PASS. Không chạy auto-label hoặc sửa nhóm khác.

## Nhập nhãn Vy theo xác nhận thay thế
Đã thay thế nhãn cho 99 ảnh Tốc độ tối thiểu40 từ D:/HOCTAP/vy_toc_do_toi_thieu_40-final.zip (81 ảnh box khác). Backup toàn annotations xác minh trước nhập: outputs/review_backups/before_vy_import_20261214_094751_744199.zip. JSON/TXT99 ảnh, hash ảnh, metadata và nhãn nhóm khác kiểm tra PASS. Không auto-label/train.

## Sửa nguồn nhập Vy
Lần nhập trước dùng ZIP final nhưng screenshot cho thấy thư mục vy_toc_do_toi_thieu_40-final chứa nhãn khác/mới hơn ZIP. Đã nhập lại99 ảnh từ thư mục đó theo ủy quyền thay nhãn Vy, backup trước sửa: outputs/review_backups/before_vy_folder_correction_20261214_095420_826237.zip. 43 ảnh box khác; ảnh frame_000197_232255_427 hiện đủ3 box min_speed40/turn_left/go_straight. Kiểm tra JSON/TXT, hash ảnh và nhãn ngoài nhóm PASS. Không tự xóa box thuộc class khác trong ảnh single capture.

Nhập gói MULTI_ĐÔ: 46 ảnh đúng nhóm, reviewed đủ, không xung đột baseline. Backup trước nhập: outputs/review_backups/before_multi_do_import_20261214_105940_475382.zip. Đã nhập boxes/reviewed/background_confirmed, giữ metadata/image path. JSON/TXT và nhãn ngoài nhóm kiểm tra PASS; không sửa ảnh hoặc chạy auto-label.

Hai ảnh024/025 đã được người dùng xác nhận background. Thêm --split-policy burst (opt-in), nhóm5 frame liên tiếp và aHash<=6, giữ mặc định session. Xuất731 ảnh đã review theo xác nhận người dùng, allow-unreviewed chỉ bỏ cờ GUI. Split {'train': 511, 'val': 145, 'test': 75}; cả3 tập đủ6 class; audit không issues, ZIP CRC/manifest731 ảnh PASS. Đường dẫn outputs/traffic_preparation/20261214_113126_273329/traffic_signs_yolo.zip. Chung session/vật thể/nền nên metric có thể lạc quan, chưa đánh giá cảnh mới; burst5 là heuristic, không bảo đảm mọi frame gần nhau được giữ cùng tập.

Colab install fix: removed old requirements torch2.0.1 pin, use existing CUDA torch/torchvision and THU-MIG editable --no-deps; trusted-checkpoint load compatibility shim for modern torch. Cell syntax checked, not executed on Colab yet.

Model traffic_signs.pt đã load thành công CUDA, metadata đúng6 class. Test ảnh thuộc test split frame_000361_232952_468: nhận go_straight confidence0.9641, tâm(500.6,264.1), preview outputs/phase5/detection_1797234931569770200.jpg. Lần đầu4.307s gồm khởi tạo, không phải FPS ổn định. Chưa kiểm chứng camera live hoặc cảnh mới.

Sửa nháy đen GUI inference: đổi read consumptive sang latest retained frame giống collector; chỉ submit frame mới/còn hạn cho worker, không vẽ canvas đen khi chờ frame. Giữ timestamp capture theo tuổi nguồn, GUI wait15ms; stale hiển thị ảnh giữ lại kèm cảnh báo, không inference lại ảnh cũ. Syntax và kiểm tra nhánh latest/deduplicate PASS; chưa xác minh live stream trong phiên này.

Thêm class6 red_light (Đèn đỏ) vào model chung; ID0–5 giữ nguyên. Collector phím7; reviewer/auto-label/prepare dùng YAML tự mở rộng. Model6 class hiện tại vẫn được phép inference nhưng chưa nhận đèn đỏ. Nhãn cũ giữ nguyên. Chụp box toàn cụm đèn giao thông đang sáng đỏ nhất quán; không gán red_light cho đèn tắt/vàng/xanh. Cần bổ sung dữ liệu thật và fine-tune rồi đánh giá7 class; chưa training. ZIP review cũ6 class không được nhập bằng cách đổi manifest tự động.

Người dùng xác nhận thêm đủ đèn đỏ/vàng/xanh: ID6/7/8, collector phím7/8/9, tổng9 class chung model; ID0–5 giữ nguyên. Reviewer/auto-label/prepare dùng YAML động. Không thêm class đèn tắt; đèn tắt không được gán màu giả. Kiểm tra mapping9, checkpoint metadata9 và cú pháp collector PASS. Chưa training hoặc thay nhãn/model cũ.

Thêm auto_label --fill-empty-unreviewed để sửa thứ tự hướng dẫn manual trước auto: chỉ refill nhãn rỗng chưa review, bỏ background và mọi nhãn có box; backup JSON/TXT trước ghi và kiểm tra đổi ngoài. Syntax/eligibility tests PASS; chưa chạy model hoặc sửa nhãn thật. Đóng reviewer trước khi dùng.
