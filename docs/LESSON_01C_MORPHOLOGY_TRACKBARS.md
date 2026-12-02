# Phase 1 — Bài 1C: Morphology, Trackbar và lọc contour

## 1. Mục tiêu

Quan sát trực tiếp mask HSV thô và mask sau xử lý; dùng Erosion, Dilation, Opening, Closing để hiểu nhiễu và lỗ hổng; điều chỉnh ngưỡng HSV bằng trackbar; lọc contour theo diện tích, circularity và aspect ratio. Bài này chỉ phân tích ảnh, không điều khiển xe, servo hay tay gắp.

## 2. Tài liệu giảng viên cần mở trước

- `[colab]_Naive_Object_Detection.ipynb`, cell 16–17: kích thước NumPy image `(H,W,C)` và lấy một patch bằng `[y:y+patch_size, x:x+patch_size, :]`.
- `[slide]-Naive-Object-Detection.pdf`, pp. 3–10: classification, localization, detection và segmentation. Mask vùng màu là phân đoạn mức pixel đơn giản; nó chưa phải semantic segmentation hay bộ nhận diện đồ vật.
- Không có nội dung morphology, OpenCV trackbar, HSV threshold, contour circularity/aspect ratio trong 12 file của giảng viên. Các nội dung đó là **KIẾN THỨC BỔ SUNG**.

## 3. Nhắc lại code gốc của thầy và nguyên lý liên hệ

Notebook Naive dùng `np.array(image).shape`, gán `h, w, _ = np_image.shape`, sau đó cắt patch bằng ba chiều `[y:y+patch_size, x:x+patch_size, :]`. Đối với ảnh màu, hai chiều đầu chọn vị trí pixel và chiều cuối chọn các channel.

Slide Naive pp. 3–10 giải thích đầu ra detection chứa thông tin không gian và phân biệt detection với segmentation. Bài 1B/1C dùng từng pixel của frame để tạo mask trắng/đen. Từ các pixel trắng liên thông, OpenCV lấy contour và đo vùng. Đây là cầu nối trực quan tới khái niệm phân vùng; không thay thế detector YOLO.

Code của thầy không có morphology hoặc trackbar nên không có code gốc tương ứng để sửa. Project bổ sung chúng sau bước `cv2.inRange`, giữ nguyên ý tưởng mảng ảnh/vùng ảnh của notebook và không gán OpenCV topics cho thầy.

## 4. Lý thuyết và công thức

Mask nhị phân `A` có foreground màu trắng `255`, background màu đen `0`. Kernel cấu trúc `B` là một lân cận nhỏ, ví dụ ellipse `5×5`. Phần tử cấu trúc lướt trên ảnh và xét pixel lân cận.

- **Erosion** thu nhỏ vùng trắng: pixel đầu ra chỉ trắng khi toàn bộ phần tử cấu trúc đặt tại đó nằm trong vùng trắng. Hữu ích để tách vùng chạm nhau hoặc loại chấm nhỏ, nhưng cũng làm vật thể co lại.
- **Dilation** nở vùng trắng: pixel đầu ra trắng khi có ít nhất một pixel trắng trong lân cận. Nó làm liền khe nhỏ nhưng có thể làm các vật gần nhau nhập thành một vùng.
- **Opening**: `A ∘ B = (A ⊖ B) ⊕ B` — erosion rồi dilation. Thường loại foreground speck nhỏ mà khôi phục gần kích thước vật lớn.
- **Closing**: `A • B = (A ⊕ B) ⊖ B` — dilation rồi erosion. Thường lấp lỗ nhỏ và nối khe hẹp bên trong một vật.

Các hiệu ứng phụ thuộc kích thước kernel và vật trong ảnh. Kernel lớn có thể xóa vật nhỏ hoặc nối hai vật riêng; nên nhìn cả mask trước/sau, không chỉ dựa vào một con số.

Lọc contour dùng:

- Diện tích contour: `A = cv2.contourArea(C)` pixel vuông. Loại blob nhỏ và vùng quá lớn; ngưỡng pixel phụ thuộc độ phân giải và khoảng cách camera.
- Circularity: `Q = 4πA/P²`, với chu vi `P = cv2.arcLength(C, True)`. Hình tròn lý tưởng có `Q≈1`; contour lồi lõm có Q thấp. Nhiễu, bóng, góc nhìn và mask méo làm Q thay đổi.
- Aspect ratio: `r = w/h` từ bounding rectangle. `r≈1` gợi ý vùng gần vuông; nó không chứng minh vật là cube. Hình phối cảnh, chai nằm ngang hoặc bounding box không khít có thể đổi r đáng kể.
- Số đỉnh xấp xỉ: `cv2.approxPolyDP(C, εP, True)`; ở bài này chỉ hiển thị để quan sát, chưa dùng như nhãn phân loại.

Các mô tả hình học trên không biến màu thành semantic class. Vật đỏ trên mặt người có thể vượt ngưỡng HSV vì mask chỉ xét màu pixel. Morphology giảm nhiễu nhỏ; ngưỡng S/V, ánh sáng và nền vẫn cần điều chỉnh. YOLO sẽ học đặc trưng ngữ nghĩa của class cube/bottle/box/can/ball ở Phase 3–4.

## 5. Chuyển đổi code giảng viên sang project

| Nguồn/cách gốc | Bài 1C | Lý do |
|---|---|---|
| Notebook tạo NumPy array và đọc patch `[y,x,channel]` | `segment_color_regions` vẫn nhận một frame `H×W×3`; HSV và mask có shape `H×W` | Mỗi mask là một giá trị nhị phân theo vị trí ảnh. |
| Slide mô tả segmentation/detection outputs | `cv2.findContours` lấy vùng trắng và lọc theo diện tích/hình học | Minh họa một vùng ảnh có thể đo/đóng khung ra sao, không phải thuật toán detector của thầy. |
| Không có trackbar/morphology trong course | OpenCV trackbar chỉnh ngưỡng live; Opening rồi Closing theo YAML | **KIẾN THỨC BỔ SUNG** để thực nghiệm nhanh với Logitech C270. |

## 6. Giải thích các đoạn code project

File chính: [`scripts/detect_color_blocks.py`](../scripts/detect_color_blocks.py).

1. `apply_morphology`: tạo kernel ellipse lẻ (mặc định `5×5`), chạy `MORPH_OPEN`, sau đó `MORPH_CLOSE`. Cấu hình iterations mặc định 1.
2. `inspect_contour_shape`: đo area, perimeter, bounding rectangle, circularity, aspect ratio và số đỉnh polygon xấp xỉ. Circularity/aspect ratio dùng làm phép đo lọc đơn giản, không phải classifier.
3. `segment_color_regions`: HSV threshold tạo `masks` thô; morphology tạo `cleaned_masks`; contour được lấy từ mask sạch rồi kiểm tra area min/max, circularity min và aspect ratio min/max. GUI cho biết area, circularity, vertices.
4. `create_hsv_trackbars`/`read_trackbar_values`: trackbar chọn một màu trong YAML và thay đổi lower/upper H/S/V. Giá trị chỉ override màu đang chọn; các màu khác giữ ngưỡng YAML. Màu đỏ vẫn có hai dải Hue. Khi chỉnh đỏ, hai đầu Hue điều khiển vùng đầu/cuối chu kỳ Hue; S/V áp dụng cho cả hai.
5. `make_comparison_panel`: hiển thị ảnh gốc + ảnh có contour đã lọc ở hàng trên; bốn mask thô + bốn mask morphology ở hàng dưới.
6. `--headless`: bỏ GUI, dùng để kiểm tra pipeline xác định được mà không cần camera. Trackbar chỉ có trong GUI.

### Tham số

- `kernel_size: 5`: kích thước lân cận; số lẻ giúp kernel có tâm rõ ràng.
- `iterations: 1`: số lượt mỗi phép morphology. Tăng lên làm hiệu ứng mạnh hơn.
- `minimum_contour_area_px: 500`: bỏ vùng bé hơn 500 px². Tùy độ phân giải 1280×720 và kích thước vật trên ảnh, cần quan sát rồi điều chỉnh.
- `maximum_contour_area_px: 300000`: chặn vùng màu lớn bất thường như mảng nền, có thể chỉnh trong YAML.
- `minimum_circularity: 0.0`: chưa loại theo độ tròn mặc định để không loại nhầm chai/hộp. Có thể tăng trong thử nghiệm.
- `aspect_ratio_range: [0.2, 5.0]`: dải rộng mặc định, chủ yếu chặn vùng quá dẹt/quá cao.

## 7. Chạy trên Windows PowerShell

Demo có nhiễu nhân tạo, không cần camera:

```powershell
.\.venv\Scripts\python.exe scripts\detect_color_blocks.py --demo
```

Chạy webcam C270 đã cấu hình index 1, 1280×720:

```powershell
.\.venv\Scripts\python.exe scripts\detect_color_blocks.py
```

Kéo `color index` để chọn red/yellow/green/blue, rồi kéo sáu thanh `lower/upper H/S/V`. Quan sát khác biệt giữa mask thô và mask morphology. Nhấn `q` hoặc `Esc` để thoát. Để xem kết quả đúng theo YAML không có trackbar, chạy `--no-trackbars`.

Kiểm tra không GUI:

```powershell
.\.venv\Scripts\python.exe scripts\detect_color_blocks.py --demo --headless --max-frames 1
```

## 8. Kết quả mong đợi và bài tập

- Mask thô bộc lộ những vùng da/nền cùng hue đỏ và các đốm nhiễu.
- Mask sau opening thường bỏ vài chấm nhỏ; closing làm đầy khe/lỗ nhỏ trong vật màu.
- Hình có ảnh gốc, ảnh annotation, mask thô và mask sạch cùng lúc để so sánh.
- Trackbar làm số pixel trắng và contour thay đổi tức thời; nới S/V quá thấp thường làm nền/da lọt thêm.

Bài tập: thử kernel `3`, `5`, `9`; ghi số contour và số pixel trắng trước/sau. Tăng `minimum_contour_area_px` để xem nhiễu biến mất nhưng vật nhỏ nào bị mất. Quan sát `circularity`, `aspect ratio`, `vertices` trên khối vuông và vật tròn. Không kết luận shape chỉ từ HSV.

## 9. Áp dụng vào robot và giới hạn

Màu/hình dạng có thể là thuộc tính phụ cho luật chọn mục tiêu; class 5 loại đồ vật vẫn do detector YOLO phân loại, không tạo class theo mỗi tổ hợp màu/shape. Contour center còn là tọa độ pixel, không phải tọa độ centimet. Camera RGB đơn cần calibration/homography sau này; không điều khiển gắp từ tọa độ pixel bài này.

## 10. Tiêu chí hoàn thành

1. Giải thích được khác biệt giữa erosion/dilation và Opening/Closing.
2. Dùng trackbar chỉnh đúng màu đang chọn, quan sát các màu khác không đổi.
3. Chỉ ra ít nhất một nhiễu được opening loại và một vùng Closing có thể làm liền/lấp.
4. Giải thích vì sao area/circularity/aspect ratio chỉ là heuristic, không nhận diện class.
5. Chạy GUI trên C270 và thoát sạch; student visual run cần người học xác nhận để ghi nhận.

## 11. Chuẩn bị Phase 2

Sau khi hoàn tất bài 1C, phần OpenCV bổ sung trong Phase 1 dừng ở mức cần thiết cho camera/mask/contour. Phase 2 quay về đúng trình tự tài liệu: image classification/localization/detection/segmentation ở slide Naive pp. 3–10; Naive sliding windows trong notebook cells 18–48; tiếp theo IoU/NMS theo notebook `nms_pytorch.ipynb` cells 2–4 và `TA_Object_Detection.pdf` pp. 9–18. Chưa chuyển bài cho đến khi GUI C270 được người học kiểm thử.
