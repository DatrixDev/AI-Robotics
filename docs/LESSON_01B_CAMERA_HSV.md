# Phase 1 — Bài 1B: Webcam, HSV và Threshold Mask

## 1. Mục tiêu

Đọc frame liên tục từ camera, giải phóng camera đúng cách, chuyển frame BGR sang HSV, dùng ngưỡng màu để tạo mask đỏ/xanh lá/xanh dương/vàng, ghép hai khoảng hue cho màu đỏ, tìm vùng liền nhau đủ lớn và vẽ tâm/khung để quan sát. Bài không điều khiển xe hay servo.

**KIẾN THỨC BỔ SUNG:** Webcam với OpenCV, không gian HSV, `inRange`, mask nhị phân và contour không được dạy trong 12 tài liệu khóa Object Detection đã kiểm kê. Chúng được dùng để chuyển ảnh camera thành thuộc tính màu cho robot; code nguồn của thầy vẫn được học trước như nền tảng biểu diễn ảnh và quét vùng.

## 2. Tài liệu giảng viên cần mở trước

- `[colab]_Naive_Object_Detection.ipynb`, cell index 7: mở ảnh bằng PIL.
- Cell index 16: `np.array(dog_image).shape`.
- Cell index 17: đổi ảnh thành NumPy array, lấy `h, w, _`, cắt một patch bằng `[y:y+patch_size, x:x+patch_size, :]`.
- `[slide]-Naive-Object-Detection.pdf`, pp. 3–10: phân biệt classification/localization/detection/segmentation. Slide cho biết detector có thể cần output không gian; không hướng dẫn HSV.
- Cell index ở đây bắt đầu từ 0 theo vị trí trong notebook JSON. Cell Markdown cũng được tính trong thứ tự.

## 3. Đọc code gốc của thầy trước

Notebook mở ảnh và xem shape:

```python
dog_image = Image.open("./sample/dog.jpeg")
np.array(dog_image).shape
```

Trong phần sliding window, notebook dùng:

```python
np_image = np.array(img)
h, w, _ = np_image.shape
patch = np_image[y:y+patch_size, x:x+patch_size, :]
```

Ý chính cho bài này: frame cũng là mảng `H×W×C`; một vùng lấy theo thứ tự `[hàng, cột, kênh]`; nhiều vùng ảnh có thể được phân tích riêng. Notebook dùng PIL và phân loại patch bằng ResNet để tìm lớp ImageNet. Project không gọi mô hình đó để đo màu; ta dùng camera frame và điều kiện trên giá trị pixel HSV.

## 4. HSV và mask: công thức/nguyên lý

Với kênh RGB chuẩn hóa về `[0,1]`, đặt:

\[
C_{max}=\max(R,G,B),\quad C_{min}=\min(R,G,B),\quad \Delta=C_{max}-C_{min}
\]

Hue (đơn vị độ) được tính theo kênh cực đại:

\[
H'=\begin{cases}
0 & \Delta=0\\
((G-B)/\Delta)\bmod 6 & C_{max}=R\\
(B-R)/\Delta+2 & C_{max}=G\\
(R-G)/\Delta+4 & C_{max}=B
\end{cases},\quad H=60H'
\]

\[
S=\begin{cases}0&C_{max}=0\\\Delta/C_{max}&C_{max}>0\end{cases},\quad V=C_{max}
\]

`H` biểu thị nhóm màu, `S` độ bão hòa, `V` độ sáng. Đây là công thức HSV tổng quát; OpenCV với ảnh 8-bit lưu `H` trong `0…179`, `S,V` trong `0…255` (Hue được chia đôi so với độ 0…360). Chuyển đổi được lượng tử hóa, vì vậy biên ngưỡng cần tinh chỉnh theo camera, vật liệu và ánh sáng.

Ngưỡng một khoảng HSV tạo mask:

\[
M(x,y)=\begin{cases}
255 & L_H\le H(x,y)\le U_H,\ L_S\le S(x,y)\le U_S,\ L_V\le V(x,y)\le U_V\\
0 & \text{otherwise}
\end{cases}
\]

`cv2.inRange` thực hiện phép kiểm tra này theo kênh. Trong mask, trắng (`255`) là pixel nằm trong ngưỡng; đen (`0`) là pixel ngoài ngưỡng. Hue màu đỏ đi qua điểm nối `0/179`, nên một đoạn `[0,10]` không đủ; ta tạo hai mask rồi OR chúng: `M_red = M_[0,10] OR M_[170,179]`.

Mask chỉ trả lời “pixel có màu gần ngưỡng này không?”. Nó không biết pixel thuộc chai, bóng hay nền. Các vùng trắng liền nhau được lấy contour để vẽ thành blob; bộ lọc diện tích `minimum_contour_area_px` bỏ các blob nhỏ. Contour/bounding box ở đây là bước quan sát hỗ trợ, không thay YOLO và chưa phải nhận diện 5 class.

## 5. Đổi từ code giảng viên sang code robot

| Code gốc | Bài thực hành project | Thay đổi |
|---|---|---|
| `Image.open(...)` đọc một ảnh tĩnh | `cv2.VideoCapture(index)` rồi `read()` lặp liên tục | Frame mới đến theo thời gian từ camera; phải kiểm tra `isOpened()`/`ok`. |
| PIL/NumPy shape và patch `[y,x,:]` | Frame OpenCV BGR, chuyển `cv2.cvtColor(..., COLOR_BGR2HSV)` | Ngưỡng màu diễn đạt tự nhiên hơn trong HSV; frame camera vẫn được OpenCV trả về BGR. |
| ResNet dự đoán class cho từng patch | `cv2.inRange` tạo mask màu | Không học được khái niệm chai/lon; đây chỉ là phép phân đoạn theo màu để hiểu pixel. |
| Notebook hiển thị kết quả trong Colab | Hai cửa sổ OpenCV: frame đã vẽ và bảng bốn mask | Chạy trực tiếp trong Windows, nhấn `q` hoặc `Esc` để thoát. |

Ngưỡng màu được đặt trong YAML, không đóng cứng trong logic. Các giá trị trong [`configs/color_thresholds.yaml`](../configs/color_thresholds.yaml) là ngưỡng ban đầu cho vật màu bão hòa dưới ánh sáng tương đối tốt, chưa phải hiệu chuẩn Logitech C270. Camera index cũng được cấu hình/đưa bằng CLI, không đoán trong code.

## 6. Giải thích code theo từng đoạn

File chính: [`scripts/detect_color_blocks.py`](../scripts/detect_color_blocks.py).

1. `read_yaml`: đọc cấu hình bằng `yaml.safe_load`, không chạy nội dung tùy ý từ file YAML.
2. `open_camera`: nhận index do người chạy chọn; kiểm tra backend `auto/dshow/msmf`, mở thiết bị và đề nghị 640×480. Camera có thể từ chối độ phân giải, nên chương trình vẫn đọc shape thực tế từ frame.
3. Vòng `read()`: mỗi vòng lấy frame. Nếu camera trả lỗi, dừng vòng lặp; trong `finally`, `release()` luôn được gọi để nhả camera kể cả khi nhấn `q` hoặc có lỗi.
   Camera được phép có tối đa 10 frame đen lúc khởi động; các frame đó bị bỏ qua để chờ cảm biến bắt đầu phát hình. Nếu vẫn đen sau ngưỡng này, chương trình cảnh báo.
4. `segment_color_regions`: xác thực ảnh `H×W×3`; chuyển BGR sang HSV một lần; lần lượt tạo mask từng màu từ các khoảng cấu hình.
5. Đỏ có hai khoảng hue; `cv2.bitwise_or` hợp chúng thành một mask.
6. `findContours` tìm đường bao ngoài của pixel trắng. `contourArea` loại vùng nhỏ hơn ngưỡng; `boundingRect` tạo `(x,y,width,height)`; moment tính tâm `cx=m10/m00`, `cy=m01/m00`.
7. `make_mask_panel`: thu nhỏ bốn ảnh mask thành bảng 2×2. Mask được hiển thị xám: trắng là qua ngưỡng, đen là không qua.
8. `cv2.waitKey(1)`: chờ ngắn để cửa sổ được vẽ và kiểm tra bàn phím; `q`/Esc thoát.
9. `--demo`: tạo patch màu tổng hợp để kiểm tra ngưỡng mà không phụ thuộc camera. Đây không phải ảnh thật và không chứng minh ngưỡng hoạt động dưới mọi điều kiện ánh sáng.

### Tham số quan trọng

- `--camera-index N`: chọn camera Windows/OpenCV. Windows nhận `Logi C270 HD WebCam` với USB ID `046D:0825`. Index 0 là camera tích hợp; index 1 là C270. Ở 640×480 index 1 trả frame đen, còn 1280×720 trả frame có nội dung. Cấu hình project dùng index 1/1280×720; script vẫn cảnh báo nếu có frame đen.
- `configs/camera.yaml`: backend và độ phân giải yêu cầu; `index: null` buộc chọn camera tường minh.
- `configs/color_thresholds.yaml`: `ranges` là cặp `lower/upper` theo `[H,S,V]`; `minimum_contour_area_px` là ngưỡng diện tích contour tính theo pixel vuông.
- `MAX_STARTUP_BLACK_FRAMES = 10`: số frame đen đầu tối đa được bỏ qua khi camera khởi tạo.
- Ngưỡng S/V giúp loại màu xám/trắng ít bão hòa hoặc quá tối; nếu đặt quá cao, vật trong bóng có thể bị bỏ sót. Nếu đặt quá thấp, nền và nhiễu dễ lọt vào mask.
- Chưa áp dụng morphology (`erode/dilate/open/close`) ở bài này để có thể nhìn mask thô. Morphology sẽ học riêng sau khi đã hiểu mask.

## 7. PowerShell và kết quả mong đợi

Kiểm tra trực quan bằng patch tổng hợp:

```powershell
.\.venv\Scripts\python.exe scripts\detect_color_blocks.py --demo
```

Mở camera C270 theo cấu hình hiện tại (index 1, 1280×720):

```powershell
.\.venv\Scripts\python.exe scripts\detect_color_blocks.py
```

Nhấn `q` hoặc `Esc` để thoát. Cấu hình mặc định hiện chọn C270 index 1 ở 1280×720 vì 640×480 trả frame đen trên máy này. Khi cửa sổ live hiện hình, đặt các khối đỏ, xanh lá, xanh dương và vàng trong vùng nhìn. Nếu không có hình ở một máy khác, sửa `configs/camera.yaml` hoặc truyền `--camera-index`/độ phân giải phù hợp.

Chế độ kiểm tra không mở cửa sổ và tự dừng:

```powershell
.\.venv\Scripts\python.exe scripts\detect_color_blocks.py --demo --headless --max-frames 1
.\.venv\Scripts\python.exe scripts\detect_color_blocks.py --headless --max-frames 30
```

Với ảnh demo, mỗi màu được tạo hai vùng; log dự kiến `red: 2, yellow: 2, green: 2, blue: 2`. Trên camera thật, số lượng thay đổi theo những gì đang thấy và ngưỡng màu; nền cùng màu có thể bị tính là vùng màu.

## 8. Kiểm tra đã thực hiện trong phiên

- Ảnh demo tổng hợp 640×480: thuật toán tìm được đúng hai vùng cho mỗi màu đỏ, vàng, xanh lá, xanh dương.
- C270 index 1, 1280×720: pipeline bỏ qua tối đa 10 frame đen khởi động, đọc ba frame hữu ảnh và release camera. Một lần kiểm tra cho đỏ 1/xanh dương 3; cảnh không kiểm soát nên số vùng thay đổi theo frame và chưa chứng minh độ chính xác trên khối màu đã sắp đặt.
- Windows liệt kê `Integrated Camera` và `Logi C270 HD WebCam` (`VID_046D&PID_0825`). OpenCV DirectShow index 1 ở 640×480 trả frame đen; sau khi yêu cầu 1280×720, frame có nội dung. Pipeline mặc định bỏ warm-up, đọc ba frame hữu ảnh 720p và chạy HSV; một lần chạy cho đỏ 1, xanh dương 10, xanh lá/vàng 0. Đây là cảnh không kiểm soát, chưa phải phép đo detection trên các khối màu có chủ ý.
- Chế độ cửa sổ GUI của bài 1B chưa được người học chạy; bài 1A đã được người học xác nhận cả hai cửa sổ hiển thị.

## 9. Bài tập và tiêu chí hoàn thành

1. Chạy `--demo`, xác nhận hai cửa sổ: frame có khung/tâm màu và bảng mask 2×2.
2. Giải thích vì sao `BGR` phải đổi sang `HSV` trước `inRange`; chỉ ra mask nào là mặt nạ đỏ.
3. Đặt các khối màu trước camera; thử tăng/giảm ngưỡng `S` và `V`, ghi lại false positive/false negative.
4. Dùng một vật màu đỏ rồi quay vật; xem mask có đổi theo vùng sáng/bóng không.
5. Đổi `requested_width`/`requested_height` trong `configs/camera.yaml` và quan sát cách frame C270 phản hồi; trên máy này 1280×720 cho hình còn 640×480 đen.

Hoàn thành khi người học giải thích được phép ngưỡng theo từng kênh, vì sao đỏ cần hai khoảng H, biết mask không nhận ra semantic class, và quan sát được đủ bốn màu trên camera đã xác nhận. Sai số do ánh sáng cần ghi lại trước khi chuyển sang morphology/contour chi tiết hơn.
