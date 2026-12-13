
## Chia công việc review theo nhóm

Mở reviewer như trước, chọn nhóm rồi Bắt đầu review hoặc Xuất ZIP. Tám nhóm dựa trên metadata chụp, không dựa DINO; MULTI được ưu tiên trước class STOP. Quay lại chọn nhóm sẽ hỏi lưu thay đổi chưa lưu.

Thành viên giải nén toàn bộ ZIP, cài Python Windows có Tcl/Tk; chạy `py -m pip install pillow pyyaml` rồi `py scripts/review_labels.py --dataset dataset`. Không cần PyTorch/DINO. Sau khi lưu và đóng reviewer, ZIP lại toàn bộ thư mục chứa review_manifest.json cùng dataset/scripts/configs rồi gửi về.

Máy chính chọn Nhập nhãn, chọn ZIP trả về. Nhãn máy chính đã thay đổi từ lúc xuất sẽ gây xung đột; không nhập bất kỳ nhãn nào trong lần đó. Nhãn không đổi được bỏ qua; có xác nhận số nhãn trước nhập và backup annotations trước ghi. Chỉ nhận boxes/reviewed/background_confirmed, giữ metadata/image path máy chính và tái tạo TXT. Không chỉnh annotation đồng thời khi nhập. Ảnh thiếu annotation được báo, không tự tạo nhãn. ZIP chứa dữ liệu riêng tư, không đưa lên Git.

Review nhanh: kéo trái vùng trống để vẽ, trong khung để di chuyển, cạnh/góc để resize. Chuột phải chọn khung; nhấp phải lặp để chuyển giữa khung chồng nhau (Tab/listbox cũng dùng được). 1–6 đổi class khung chọn hoặc class vẽ; Delete xóa; CtrlZ/CtrlY undo/redo; trái/phải đổi ảnh. Tự lưu sau chỉnh sửa, trạng thái “Đã tự động lưu”; không cần Save. Nhóm/ảnh được nhớ trong .review_progress.json. Khi báo nhãn bị sửa bên ngoài, dừng và mở lại reviewer để tránh ghi đè.
