# Phase 1 — Bài 1A: Pixel, ma trận ảnh và BGR/RGB

## Mục tiêu

Đọc ảnh thành mảng NumPy, giải thích `height × width × channels`, phân biệt thứ tự RGB/BGR, đọc và thay đổi một pixel an toàn, lưu ảnh kết quả. Bài này chưa làm HSV/mask; đó là bài kế tiếp sau khi người học tự chạy được bài hiện tại.

## Tài liệu gốc của giảng viên

- `[colab]_Naive_Object_Detection.ipynb`, cell index 7: `Image.open(...)`; cell index 16: `np.array(dog_image).shape`; cell index 17: chuyển ảnh sang NumPy, lấy `h, w, _ = np_image.shape`, và cắt patch theo `np_image[y:y+patch_size, x:x+patch_size, :]`.
- `[slide]-Naive-Object-Detection.pdf`, pp. 3–10: phân biệt classification, localization, detection và segmentation. Phần này cho bối cảnh ảnh đầu vào/dự đoán không gian, không dạy OpenCV, BGR, HSV hay thao tác pixel.
- Phân trang cell ở trên dùng chỉ số bắt đầu từ 0 trong cấu trúc notebook. Trong Jupyter, cell Markdown cũng được tính vào thứ tự.

## Đọc code gốc trước khi chuyển đổi

```python
dog_image = Image.open("./sample/dog.jpeg")
np.array(dog_image).shape

np_image = np.array(img)
h, w, _ = np_image.shape
patch = np_image[y:y+patch_size, x:x+patch_size, :]
```

Giảng viên mở ảnh bằng PIL, sau đó chuyển sang NumPy. `shape` cho biết thứ tự chiều của mảng; code lấy chiều đầu là `h`, chiều kế là `w`, và `_` là số kênh không cần dùng ở đoạn đó. Cú pháp cắt mảng dùng thứ tự `[hàng, cột, kênh]`, tức `[y, x, channel]`. Các patch này phục vụ sliding-window classification; nhãn ImageNet trong notebook không phải năm class của robot.

## Lý thuyết và công thức

Ảnh màu thường được biểu diễn bằng tensor rời rạc:

\[
I \in \{0,\ldots,255\}^{H\times W\times C}
\]

Trong đó `H` là số hàng/chiều cao, `W` là số cột/chiều rộng, `C` là số kênh màu. Với ảnh 8-bit BGR, pixel tại cột `x`, hàng `y` là:

\[
I[y,x] = [B(y,x), G(y,x), R(y,x)]
\]

`uint8` có 256 giá trị nguyên (`0…255`) cho mỗi kênh. Ví dụ `shape=(480, 640, 3)` nghĩa là cao 480 pixel, rộng 640 pixel, ba kênh; số phần tử là `480×640×3`.

OpenCV `imread`/`imshow` dùng thứ tự BGR. PIL và phần lớn hiển thị RGB dùng `[R,G,B]`. Hai biểu diễn chỉ khác thứ tự kênh:

\[
[R,G,B] = [BGR_2, BGR_1, BGR_0]
\]

Trong NumPy, đọc phần tử theo `[y,x]`, không phải `[x,y]`; `x` là cột, `y` là hàng. Gán `[0,0,255]` cho ảnh BGR tạo pixel đỏ. Dùng `image.copy()` để sửa bản sao thay vì làm biến đổi ảnh gốc.

## So sánh code giảng viên và project

| Việc | Code notebook | Code project | Lý do |
|---|---|---|---|
| Đọc ảnh | `Image.open("./sample/dog.jpeg")` | `cv2.imread(str(path), cv2.IMREAD_COLOR)` | Thực hành OpenCV đang dùng cho camera robot; kiểm tra `None` để phát hiện đường dẫn sai. |
| Mảng/shape | `np.array(img).shape` | `image.shape` | `imread` đã trả về NumPy array. |
| Cắt pixel/patch | `np_image[y:y+h, x:x+w, :]` | `image[y, x]` | Cùng thứ tự hàng trước/cột sau; project đọc một pixel để hiểu giá trị kênh. |
| Màu | PIL thường là RGB | OpenCV là BGR | Chuyển BGR→RGB tường minh trước khi đưa sang thư viện cần RGB. |
| Hiển thị/lưu | Notebook hiển thị bằng Jupyter/Matplotlib | `cv2.imshow`/`cv2.imwrite` | Chạy cục bộ Windows, đường dẫn nhập qua CLI, ảnh gốc không bị ghi đè. |

`[slide]-Naive-Object-Detection.pdf` pp. 3–10 không dạy thao tác trên đây. BGR, OpenCV capture, NumPy pixel mutation và quy tắc màu là **KIẾN THỨC BỔ SUNG** để chuyển tư duy ảnh của notebook sang phần cứng camera.

## Code project

File: [`scripts/lesson01_pixels.py`](../scripts/lesson01_pixels.py)

- `make_demo_image`: tạo ảnh kiểm tra có các vùng màu đã biết; đây là dữ liệu tổng hợp, không phải ảnh camera.
- `load_bgr_image`: đọc ảnh bằng OpenCV và báo lỗi nếu đường dẫn không đọc được.
- `capture_one_frame`: mở camera theo index do người chạy truyền, đọc một frame, rồi luôn `release()` thiết bị trong `finally`.
- `describe_and_edit_pixel`: xác thực `HxWx3` và biên `(x,y)`, đọc BGR, chuyển sang RGB để so sánh, sao chép ảnh và tô pixel được chọn thành đỏ.
- `parse_args`/`main`: nhận ảnh, camera index hoặc ảnh demo; lưu ảnh mới vào `outputs/` và chỉ mở cửa sổ hiển thị nếu không bật `--headless`.

Tham số:

- `--image PATH`: dùng ảnh tĩnh.
- `--camera-index N`: đọc một frame từ camera N; không chọn index mặc định trong code.
- `--demo`: tạo ảnh 240×320, thuận tiện kiểm tra khi chưa kết nối C270.
- `--pixel-x`, `--pixel-y`: tọa độ cột/hàng. Mặc định `(80,80)` để nằm trong vùng đỏ của ảnh demo.
- `--output PATH`: đường dẫn ảnh kết quả; mặc định `outputs/lesson01_pixel_modified.png`.
- `--headless`: không mở cửa sổ GUI, vẫn lưu ảnh.

## Windows PowerShell

Từ thư mục project:

```powershell
\.venv\Scripts\Activate.ps1
python scripts\lesson01_pixels.py --demo --pixel-x 80 --pixel-y 80
```

Môi trường `.venv` đang dùng python.org CPython 3.14.10 x64, interpreter độc lập với Python MSYS2. Python 3.15 là dòng feature mới hơn nhưng nằm ngoài dải PyTorch hiện công bố cho Windows; PyTorch hỗ trợ 3.10–3.14. OpenCV có wheel Windows cho Python 3.14 và Ultralytics hiện yêu cầu OpenCV từ 4.7 trở lên. Vì vậy chọn 3.14.10, không chọn 3.15.x. Ta chưa cài PyTorch/CUDA/Ultralytics vì chưa cần cho bài pixel; kiểm tra khả năng CUDA và cài lệnh PyTorch đúng cấu hình GPU ở phase training.

Hoặc chạy không cần activate:

```powershell
.\.venv\Scripts\python.exe scripts\lesson01_pixels.py --image "C:\path\to\photo.jpg" --pixel-x 120 --pixel-y 90
```

Với camera, thay nguồn ảnh bằng `--camera-index N`; có thể truyền `--camera-width`, `--camera-height` và `--camera-backend` nếu camera cần độ phân giải/backend cụ thể. Trên máy này, index 0 là camera tích hợp; Logitech C270 là index 1 và cần yêu cầu 1280×720 (640×480 trả frame đen).

```powershell
.\.venv\Scripts\python.exe scripts\lesson01_pixels.py --camera-index 1 --camera-width 1280 --camera-height 720 --camera-backend dshow
```

## Kết quả đã kiểm tra trong project

- Ảnh demo báo `shape=(240, 320, 3)`, `dtype=uint8`.
- Tại `(80,80)`, kết quả trước khi tô là `BGR=(0,0,255)`, `RGB=(255,0,0)`.
- Bản lưu có pixel `(80,80)` màu đỏ và pixel ngoài vùng sửa giữ nguyên.
- OpenCV 4.14.0 đọc được frame từ index 0 ở `(480,640,3)`; sau đó C270 được xác nhận là index 1 và trả frame ở 1280×720.
- Người học đã xác nhận cả hai cửa sổ `Original image` và `Edited copy` hiển thị. Chế độ `--headless` cũng đã được kiểm tra. C270 chụp được ở 720p sau khi yêu cầu backend/độ phân giải tường minh.

## Bài tập và tiêu chí hoàn thành

1. Chạy lệnh demo; tự giải thích vì sao shape là `(240,320,3)` chứ không phải `(320,240,3)`.
2. Đổi pixel sang `(50,50)` và `(200,170)`, ghi lại BGR/RGB ban đầu.
3. Thay `--pixel-x 320` để chủ động xem kiểm tra biên báo lỗi gì.
4. Khi C270 được kết nối, xác nhận tên thiết bị và camera index, chụp frame, ghi shape và thử chọn một pixel.

Hoàn thành phần này khi người học giải thích được `H,W,C`, `uint8`, BGR/RGB, chỉ số `[y,x]`, và chạy được ảnh demo hoặc ảnh camera mà không ghi đè đầu vào. Sau đó mới học HSV và threshold mask.
