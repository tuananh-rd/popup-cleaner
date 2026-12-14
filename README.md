# Dọn Pop-up cho Android

Phần mềm máy tính (Windows/macOS/Linux) giúp **phát hiện và xử lý ứng dụng gây quảng cáo pop-up** trên điện thoại Android qua cáp USB (ADB).
Giao diện theo phong cách Apple, tiếng Việt. **Phần mềm chỉ phát hiện và đề xuất; người dùng là người xác nhận mọi thao tác vô hiệu hoá hoặc gỡ cài đặt.**

## Tải xuống
Sau khi đặt mã nguồn lên GitHub và tạo tag phát hành (ví dụ `v1.0.0`), quy trình trong `.github/workflows/build.yml` tự dựng bản Windows
và đính kèm `DonPopup-windows.zip` vào mục **Releases**. Liên kết tải trực tiếp luôn trỏ tới bản mới nhất:
`https://github.com/<tài-khoản>/<kho>/releases/latest/download/DonPopup-windows.zip`
Giải nén và chạy `DonPopup.exe`, không cần cài Python.

## Chạy
```
pip install -r requirements.txt
python -m app            # kết nối điện thoại thật
python -m app --demo     # chế độ dùng thử với thiết bị mô phỏng (không tác động thiết bị thật)
```
Windows: bấm đúp `run.bat`. Muốn ra file `.exe`: `build_exe.bat`.
ADB: phần mềm tự tìm; nếu chưa có, chọn **Tải ADB tự động** tại màn hình Kết nối thiết bị.

## Chuẩn bị điện thoại
Bật *Tuỳ chọn nhà phát triển* (nhấn 7 lần vào “Số hiệu bản dựng”) → bật *Gỡ lỗi USB* → kết nối cáp → chọn *Cho phép*.

## Tính năng
| Màn hình | Chức năng |
|---|---|
| Kết nối thiết bị | Tự động nhận diện điện thoại, hướng dẫn bật Gỡ lỗi USB, tải ADB |
| Quét ứng dụng | Đánh giá rủi ro từng ứng dụng dựa trên bằng chứng kỹ thuật (quyền hiển thị trên ứng dụng khác, Hỗ trợ tiếp cận, quản trị thiết bị, ẩn biểu tượng, nguồn cài đặt…) kèm **căn cứ đánh giá**. Thẻ **Kết quả phân tích** tổng hợp số lượng theo mức rủi ro (cao / trung bình / thấp). Hiển thị **thời gian cài đặt và cập nhật**, bộ lọc **Cài gần đây (14 ngày)** và mục **Hoạt động gần đây**: số lần ứng dụng tự mở giao diện khi chạy nền, thông báo đang hiển thị, số lần đánh thức thiết bị, dịch vụ chạy nền |
| Giám sát trực tiếp | Theo dõi cửa sổ trên cùng và cửa sổ chồng lên màn hình; chọn “Ghi nhận quảng cáo vừa xuất hiện” để xác định ứng dụng gây ra |
| Nhật ký thao tác | Lịch sử mọi thao tác, kèm nút **Hoàn tác** |
| Cài đặt | Đường dẫn ADB, khoá API cho AI (tuỳ chọn), danh sách ứng dụng tin cậy |

Các thao tác xử lý theo mức độ từ nhẹ đến nặng: *Thu hồi quyền hiển thị* → *Tắt Hỗ trợ tiếp cận* → *Vô hiệu hoá* → *Gỡ cài đặt* (gỡ cho người dùng hiện tại, có sao lưu tệp APK, có thể khôi phục).
Các thành phần hệ thống (`com.android.*`, Google Play services…) bị khoá, không cho phép thao tác.

## AI (tuỳ chọn)
Nhập khoá API Anthropic trong Cài đặt. Nút **Phân tích bằng AI** chỉ gửi tên gói, quyền, nguồn cài đặt và các dấu hiệu kỹ thuật (không gửi dữ liệu cá nhân) và yêu cầu xác nhận trước lần đầu sử dụng.
Kết quả AI chỉ mang tính tham khảo; điểm rủi ro được tính từ bằng chứng kỹ thuật, không phụ thuộc vào AI.

## Cấu trúc
```
app/adb.py        gọi ADB, tìm/tải platform-tools
app/parsers.py    đọc đầu ra adb shell (hàm thuần, có test)
app/scoring.py    luật chấm điểm + danh sách tin cậy/bảo vệ
app/scanner.py    quét máy
app/actions.py    thu hồi quyền / tắt / xoá / khôi phục (+ nhật ký)
app/hunter.py     giám sát trực tiếp
app/ai.py         hỏi AI (tuỳ chọn)
app/mock.py       thiết bị mô phỏng để dùng thử và kiểm thử
app/ui/           giao diện PySide6
tests/            pytest
```
`python -m pytest tests`

## Hạn chế
- Đã kiểm thử bằng thiết bị **mô phỏng** (mock) tái hiện đầu ra của ADB. **Chưa kiểm thử trên thiết bị thật**: định dạng `dumpsys` khác nhau giữa các phiên bản Android và nhà sản xuất (Samsung, Xiaomi, Oppo…) nên có thể cần điều chỉnh `parsers.py`.
- Giám sát trực tiếp hoạt động theo nguyên tắc nỗ lực tối đa; quảng cáo đến từ **thông báo của trình duyệt** sẽ không được ghi nhận (cần tắt quyền thông báo của trang web trong trình duyệt).
- Một số hãng giới hạn thao tác ADB (ví dụ Xiaomi cần bật thêm “Gỡ lỗi USB (Cài đặt bảo mật)”); ứng dụng quản trị thiết bị có thể phải tắt thủ công tại Cài đặt → Bảo mật.
- Mục “Hoạt động gần đây” đọc từ `logcat`, `dumpsys notification/alarm/activity services`. Nhật ký hệ thống chỉ giữ một khoảng ngắn và một số máy từ chối quyền đọc; khi đó phần mềm hiển thị “Không thể đọc dữ liệu” (không coi là 0) và dựa vào các bằng chứng còn lại. Định dạng các lệnh này khác nhau giữa các hãng, chưa thử trên máy thật.
- Đây không phải phần mềm diệt virus. Mức rủi ro cao nghĩa là *có dấu hiệu bất thường cần xem xét*, không phải *kết luận chắc chắn là mã độc*.
