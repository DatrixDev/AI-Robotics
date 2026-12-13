# Traffic sign project instructions

- Hướng dẫn tiếng Việt; class duy nhất từ configs/traffic_signs.yaml. Background nhãn rỗng. Không flip ảnh biển báo.
- Hiện chỉ pipeline nhận diện; không triển khai điều khiển xe/serial/vật cản/biên đường khi chưa yêu cầu.
- Bảo toàn dữ liệu hiện tại, firmware gốc, references, notebook và môi trường. Không push/merge tự động; không đưa dữ liệu/weights/private material lên Git.
- OV5647 1296x972 10-bit, mục tiêu46.34FPS, buffer4 queuefalse, không crop/flip. Báo FPS thực đo.
- Tái sử dụng GUI/worker. Dùng .venv cho xử lý ảnh, .venv-yolo cho inference, Picamera2 hệ thống trên Pi. Không sửa MSYS2.
- Tài liệu giảng viên chỉ đọc; camera/network là KIẾN THỨC BỔ SUNG. Chỉ công bố verified khi có test tương ứng. Cập nhật PROGRESS.md, giữ tài liệu cũ làm lịch sử.
