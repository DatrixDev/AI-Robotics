# Phase 4B — Auto labeling

KIẾN THỨC BỔ SUNG: Grounding DINO tiny và giao diện Tkinter.
Nguồn giảng viên đã đọc lại: notebook Helmet Safety Finetuning cells 1–5 tải dataset có nhãn, cell 19 train với data.yaml. Phase này chuẩn bị nhãn trước bước đó.

YOLO: class cx cy w h; cx=(x1+x2)/(2W), cy=(y1+y2)/(2H), w=(x2-x1)/W, h=(y2-y1)/H. ID 0 cube, 1 bottle, 2 box, 3 can, 4 ball.

Tạo môi trường riêng bằng Python 3.12 hiện có để giữ môi trường hiện tại:
```powershell
.\.venv-yolo\Scripts\python.exe -m venv .venv-label
.\.venv-label\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
.\.venv-label\Scripts\python.exe -m pip install transformers==4.56.2 pillow
.\.venv-label\Scripts\python.exe scripts/auto_label.py
.\.venv-label\Scripts\python.exe scripts/review_labels.py
```

Chưa cài hoặc chạy inference trong phiên này. Lần đầu cần tải weights. Mặc định CUDA nếu có, có thể truyền --device cpu. Mỗi class dự kiến chạy prompt riêng, cube và box có thể nhầm. Confidence chưa được hiệu chuẩn.

Annotations nằm ở datasets/sorting_objects/annotations/<session>, JSON giữ metadata, confidence, reviewed và reasons; TXT là YOLO. Background có TXT rỗng. JSON đã tồn tại được bỏ qua khi chạy lại, thêm ball sẽ chỉ xử lý ảnh mới. Không chạy generator/reviewer đồng thời. Nếu bị ngắt giữa ghi JSON và TXT, Save reviewed sẽ tạo lại TXT.

Review: select rồi nhấp box. Nhấp nút class để đổi class. add rồi kéo để thêm box, replace rồi kéo để thay box đã chọn, Delete xóa. Save reviewed lưu. Next bỏ thay đổi chưa lưu. Kiểm tra toàn ảnh kể cả ảnh không có box. Chưa review có cảnh báo được ưu tiên. Thiếu vật được ước lượng theo số object IDs mỗi class, metadata thiếu/sai có thể làm cảnh báo sai. Mọi ảnh đều chờ review. Low confidence mặc định <0.45, proposal threshold 0.25.

API tham khảo https://huggingface.co/docs/transformers/v4.56.2/en/model_doc/grounding-dino
Chưa kiểm thử GUI, chất lượng annotation hay VRAM thực tế. Không split/train trong bước này.
