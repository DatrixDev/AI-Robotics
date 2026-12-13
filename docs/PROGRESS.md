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
