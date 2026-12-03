# Phase 2 - Bài 2A: Classification, Localization, Detection và Segmentation

## 1. Mục tiêu

Phân biệt bốn dạng bài toán thị giác bằng chính đầu ra của chúng; đọc một bounding box theo tọa độ ảnh; hiểu score trong notebook ResNet18 là gì và chưa phải điều gì. Bài thực hành hiển thị cùng một cảnh dưới bốn dạng đầu ra.

## 2. Tài liệu giảng viên mở trước

- `[slide]-Naive-Object-Detection.pdf`, pp. 3-10: phân biệt image classification, object localization, object detection và image segmentation. Đây là nguồn lý thuyết chính của bài.
- `[colab]_Naive_Object_Detection.ipynb`, cells 7, 9-14: đọc ảnh, preprocessing, ResNet18 pretrained và hàm `predict` cho image classification.
- Cùng notebook, cells 16-17: đọc shape `(H,W,C)` và sinh các patch/slide-window kèm tọa độ `x,y`.
- Cell 15 mở đầu phần Naive Object Detection bằng sliding window. Bài 2A chỉ dùng những cell đó để nối khái niệm; chưa triển khai quét cửa sổ hay chạy model.

## 3. Đọc code gốc của thầy trước

Notebook tải và mở ảnh tĩnh ở cell 7:

```python
dog_image = Image.open("./sample/dog.jpeg")
```

Cell 9 resize về `224x224`, chuyển ảnh sang tensor và chuẩn hóa từng kênh. Cell 10 nạp ResNet18 với weights ImageNet-1K, cell 11 chọn CUDA khi có. Hàm ở cell 13 thực hiện các bước:

```python
preprocess_img = transform(img)
preprocess_img = preprocess_img.unsqueeze(0).to(device)
with torch.no_grad():
    output = model(preprocess_img)
output = torch.nn.functional.softmax(output, dim=-1)
prediction = output.argmax(1)
prob = output[0][prediction].item()
label = labels[prediction.item()]
```

ResNet18 trả 1000 logits ImageNet cho **một ảnh**. Softmax đổi chúng thành tổng xác suất bằng 1 trên 1000 lớp; `argmax` chọn lớp lớn nhất. Cell 14 hiển thị `(prob, label)`. Đây là classification: label nói nội dung ảnh/patch có khả năng thuộc lớp nào, nhưng không chỉ ra vật ở đâu.

Cell 17 tạo patch vuông và giữ góc trái-trên `(x,y)`:

```python
patch = np_image[y:y+patch_size, x:x+patch_size, :]
patches.append({"x": x, "y": y, "image": Image.fromarray(patch)})
```

Sau đó notebook áp dụng classification cho nhiều crop. Tọa độ crop giúp project có thể vẽ box bao patch đó; đây là cách Naive Detection xây localization từ classifier. Cell 13's softmax score ở đây là mức tin cậy của **lớp ImageNet trong crop**, không phải xác suất hiệu chuẩn rằng có một vật thể thật nằm trong toàn bộ box.

## 4. Lý thuyết và công thức

- **Image classification:** `f(I) = c`. Một nhãn cho toàn ảnh; không cần tọa độ.
- **Object localization:** `f(I) = (c, b)`. Một lớp và một box cho vật chính.
- **Object detection:** `f(I) = {(c_i, s_i, b_i)}_{i=1..N}`. Nhiều vật, mỗi vật có lớp, score và box.
- **Image segmentation:** `f(I) = M`. Mỗi pixel được gán class (semantic mask), hoặc một mask riêng cho từng instance.

Bounding box dùng trong notebook có thể viết dạng góc:

`b = (x_min, y_min, x_max, y_max)`

Cell 17 lưu `(x,y)` là góc trái-trên patch 224×224, nên box minh họa là `(x, y, x+224, y+224)`. `x` chạy theo cột (trục ngang), `y` theo hàng (trục dọc); ảnh có shape `(H,W,C)`, nhưng tọa độ điểm thường viết `(x,y)`. Đừng đảo H/W hoặc x/y.

Với logits `z_k`, softmax là:

`p_k = exp(z_k) / sum_j exp(z_j)`

và score của nhãn được chọn `c*` là `s = max_k p_k`. Trong notebook, đây là score phân lớp crop. Với một detector, score có thể kết hợp thông tin class/objectness tùy kiến trúc. Score cao không tự chứng minh tọa độ box chính xác; box còn cần được đánh giá riêng, ví dụ bằng IoU ở bài sau.

## 5. Code project: cùng cảnh, bốn dạng đầu ra

File: [`scripts/lesson02_detection_tasks.py`](../scripts/lesson02_detection_tasks.py). Tạo sẵn ba hình đơn giản (`box`, `bottle`, `ball`), rồi dựng bốn panel:

1. Classification chỉ liệt kê lớp có mặt, không vẽ vị trí.
2. Localization chỉ khoanh chai được chọn.
3. Detection khoanh cả ba hình và ghi class/score minh họa.
4. Segmentation tô các pixel thuộc từng vùng.

Code project **không gọi model** và score được ghi rõ là minh họa. Mục đích là quan sát cấu trúc output trước khi gắn classifier của thầy. Hình do script tự tạo, không phải ảnh/model output từ khóa học.

### Đối chiếu source thầy và code project

| Trong tài liệu thầy | Code project | Lý do |
|---|---|---|
| Cell 13 trả `(prob,label)` từ ResNet18 trên một ảnh/patch | Panel classification chỉ có nhãn ở mức ảnh | Cho thấy classifier không có tọa độ. |
| Cell 17 giữ `x,y` của patch 224×224 | Panel localization vẽ box `(x,y,x+224,y+224)` theo cùng quy ước | Nối vị trí crop với localization. Kích thước minh họa được đổi để khớp hình tổng hợp. |
| Slide pp. 3-10 phân biệt detection và segmentation | Panel detection vẽ nhiều box; panel segmentation tô mask theo pixel | Thấy trực tiếp output khác nhau trên cùng cảnh. |
| Notebook ResNet18 score từ softmax | Panel detection ghi các score giả định, có chú thích | Không đánh tráo điểm minh họa thành dự đoán AI. |

## 6. Chạy trên Windows PowerShell

Mở cửa sổ so sánh:

```powershell
.\.venv\Scripts\python.exe scripts\lesson02_detection_tasks.py
```

Chạy không GUI và lưu ảnh vào `outputs/`:

```powershell
.\.venv\Scripts\python.exe scripts\lesson02_detection_tasks.py --headless
```

`q` hoặc `Esc` đóng cửa sổ. `--output <đường-dẫn.png>` đổi nơi lưu ảnh trong chế độ headless.

## 7. Bài tập thực hành

1. Chỉ vào panel classification và giải thích vì sao không thể biết chai nằm tại pixel nào.
2. Đọc box chai `(270,95,365,315)`: tính chiều rộng `x_max-x_min` và chiều cao `y_max-y_min` bằng pixel.
3. So sánh localization và detection: điều gì thay đổi khi scene có nhiều đồ vật?
4. Tìm segmentation mask của chai và chỉ ra vì sao box chứa thêm nền quanh đường viền vật.
5. Giải thích score `0.91` ở panel là giả lập; nếu score từ notebook, nó đại diện cho điều gì?
6. Đổi box chai trong script và quan sát box/segmentation khác nhau. Không sửa thuật toán nhận diện vì bài chưa có model.

## 8. Áp dụng vào robot

Robot cần detection output có nhiều `(class, score, box)` để chọn một target trong năm class. Màu và hình dạng vẫn là thuộc tính riêng, không tạo class tổ hợp. Bounding box và centroid trước hết nằm trong pixel camera; chưa phải tọa độ cm hay lệnh gắp. Segmentation có thể giúp lấy vùng biên/điểm gắp nhưng là một dạng output riêng, không được nhầm với detection box.

## 9. Tiêu chí hoàn thành

- Chạy visualizer và mô tả đúng đầu ra bốn bài toán.
- Đọc đúng thứ tự tọa độ box và tính được kích thước của box.
- Nêu rõ score softmax của ResNet18 là điểm lớp cho ảnh/patch, không phải độ chính xác tọa độ hay bảo đảm vật thật.
- Giải thích được vì sao cell 17 bổ sung vị trí patch cho classifier và giúp tạo baseline Naive Detection.

## 10. Bài tiếp theo

Sau khi bài này được người học chạy và giải thích đạt, bài 2B sẽ đọc trọn pipeline classification/ResNet18 của notebook cells 7-14 rồi chuyển preprocessing và `predict` sang một ảnh local của project. Kế đó mới triển khai sliding window theo cells 16-31. IoU/NMS sẽ học sau khi đã xem được các box chồng lấp trong Naive Detection; NMS đối chiếu `nms_pytorch.ipynb` cells 2-4 và `TA_Object_Detection.pdf` pp. 9-18.
