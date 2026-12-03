# Logitech C270: trường nhìn và thiết lập capture

## Kết quả kiểm tra trên máy Windows này

- Thiết bị được nhận diện là `Logi C270 HD WebCam`, Windows driver Logitech 2.3.7.x.
- Backend project đang chọn là OpenCV `CAP_DSHOW` (DirectShow), backend ID `700`.
- DirectShow mở được C270 và trả frame thật theo shape yêu cầu `1280×720` (16:9). Mode `640×480` (4:3), `800×600` và `320×240` cũng mở được khi thử trực tiếp. Project tiếp tục yêu cầu `1280×720`, là mode widescreen cao nhất C270 công bố.
- FOURCC mặc định DirectShow được đọc là `YUY2`.
- `CAP_PROP_ZOOM`: project hiện yêu cầu mức `0`; DirectShow chấp nhận và trả lại `0`. Trong phiên kiểm tra, `0`, `1`, `2`, `5`, `10` và `100` đều được chấp nhận và trả đúng giá trị yêu cầu. Camera được để lại ở mức `0`.
- `CAP_PROP_SETTINGS` trả thành công khi yêu cầu mở hộp thoại thuộc tính DirectShow. Để người dùng quan sát tùy chọn driver trên desktop, chạy script với `--camera-settings`.
- Media Foundation mở thiết bị ban đầu ở 640×480 nhưng khi thử đổi mode phát cảnh báo stream và lỗi frame; không dùng backend này cho cấu hình đã xác nhận. Đây không phải bằng chứng về FOV rộng hơn.

## Phân biệt FOV thật và kích thước cửa sổ

Resize frame chỉ thay số pixel trên màn hình. Nó không thay đổi góc nhìn của ống kính. Việc mở rộng FOV chỉ có thể đến từ thiết lập camera/driver, chọn mode cảm biến không crop hơn, hoặc thay đổi quang học. Script không crop frame đầu vào; `make_comparison_panel` thu nhỏ để xếp các ảnh thành panel và giữ nguyên tỉ lệ khung hình.

Logitech công bố C270 là webcam widescreen 720p/30 và nêu FOV đường chéo 55° ở trang sản phẩm. Trang thông số kỹ thuật của hãng ghi fixed focus, FOV 60° và các mode video 16:9 đến 720p; thông số tiếp thị khác nhau giữa các trang nhưng đều mô tả camera góc nhìn cố định, không phải ống kính zoom quang học. Nguồn: [Logitech C270 product page](https://www.logitech.com/en-us/shop/p/c270-hd-webcam.960-000694), [Logitech C270 technical specifications](https://support.logi.com/hc/en-us/articles/360023462093-Logitech-HD-Webcam-C270-Technical-Specifications).

## Dùng camera config

`configs/camera.yaml` giữ `backend: dshow`, `requested_width: 1280`, `requested_height: 720`, `minimum_zoom: 0` và `flip_horizontal: true`. Mỗi lần mở camera, code đặt zoom 0 và log giá trị được driver trả lại. Không đổi độ phân giải hoặc resize để giả lập trường nhìn rộng hơn.

Frame của C270 bị mirror trái–phải trong quan sát người dùng. `flip_horizontal: true` gọi `cv2.flip(frame, 1)` ngay sau capture và trước mask/contour; đây là sửa hướng ảnh đầu vào, không phải sửa thuật toán nhận diện. Vì tọa độ pixel cũng bị phản chiếu, camera calibration/homography về sau phải dùng đúng cùng thiết lập lật này.

Mở hộp thoại thuộc tính DirectShow để kiểm tra driver:

```powershell
.\.venv\Scripts\python.exe scripts\detect_color_blocks.py --camera-settings
```

Thoát hộp thoại/cửa sổ bằng `q` hoặc `Esc`. Hộp thoại đã mở được qua DirectShow; mức zoom 0 hiện đã được đặt từ cấu hình.

Chạy bình thường vẫn dùng 1280×720:

```powershell
.\.venv\Scripts\python.exe scripts\detect_color_blocks.py
```

## Phạm vi

Thay đổi trong project bổ sung chẩn đoán camera, yêu cầu zoom 0 và lật ngang theo cấu hình. Độ phân giải giữ nguyên 1280×720. HSV, morphology, contour và logic nhận diện không đổi; không dùng resize để tuyên bố FOV rộng hơn.
