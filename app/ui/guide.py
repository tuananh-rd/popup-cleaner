"""Nội dung hướng dẫn kết nối từng bước, theo hãng điện thoại.

Tên menu có thể khác đôi chút tuỳ phiên bản Android và giao diện của hãng.
"""

BRANDS = ['Samsung', 'Xiaomi', 'OPPO', 'Vivo', 'Pixel', 'Huawei', 'Khác']
BRAND_NOTE = {'Samsung': 'Áp dụng cho: Samsung', 'Xiaomi': 'Áp dụng cho: Xiaomi, Redmi, POCO', 'OPPO': 'Áp dụng cho: OPPO, Realme, OnePlus', 'Vivo': 'Áp dụng cho: Vivo, iQOO', 'Pixel': 'Áp dụng cho: Pixel, Motorola, Nokia', 'Huawei': 'Áp dụng cho: Huawei, Honor', 'Khác': 'Áp dụng cho: Sony, Asus, LG, Tecno, Infinix và các hãng còn lại'}

# Cách vào Chế độ an toàn: (cách chính, cách dự phòng khi menu nguồn bị quảng cáo che hoặc không có mục này)
SAFE_MODE = {
    "Samsung": (
        ["Nhấn giữ nút <b>Nguồn</b> (hoặc nút Nguồn + Giảm âm lượng trên máy mới, hoặc kéo thanh thông báo xuống và chạm biểu tượng nguồn).",
         "Chạm và <b>giữ</b> mục “Tắt nguồn” cho tới khi hiện “Chế độ an toàn”, rồi chạm vào đó."],
        ["Tắt hẳn máy, sau đó bấm nút Nguồn để mở.",
         "Ngay khi hiện logo <b>Samsung</b>, nhả nút Nguồn và <b>giữ nút Giảm âm lượng</b> cho tới khi lên màn hình khoá."],
    ),
    "Xiaomi": (
        ["Nhấn giữ nút <b>Nguồn</b>, chạm và <b>giữ</b> mục “Tắt nguồn” (một số máy dùng “Khởi động lại”) cho tới khi hiện lựa chọn Chế độ an toàn, rồi chọn OK."],
        ["Tắt hẳn máy, sau đó bấm nút Nguồn để mở.",
         "Khi hiện logo <b>Xiaomi/Mi</b>, <b>giữ nút Giảm âm lượng</b> cho tới khi lên màn hình khoá. Nếu không được, thử lại và giữ <b>Tăng âm lượng</b> hoặc giữ cả hai nút."],
    ),
    "OPPO": (
        ["Nhấn giữ nút <b>Nguồn</b>, chạm và <b>giữ</b> mục “Tắt nguồn” cho tới khi hiện “Khởi động lại ở chế độ an toàn”, rồi chọn OK."],
        ["Tắt hẳn máy, sau đó bấm nút Nguồn để mở.",
         "Khi hiện logo hãng, <b>giữ nút Giảm âm lượng</b> cho tới khi lên màn hình khoá."],
    ),
    "Vivo": (
        ["Nhấn giữ nút <b>Nguồn</b>, chạm và <b>giữ</b> mục “Tắt nguồn” cho tới khi hiện hộp thoại Chế độ an toàn, rồi chọn OK."],
        ["Tắt hẳn máy, sau đó bấm nút Nguồn để mở.",
         "Khi hiện logo <b>vivo</b>, <b>giữ nút Giảm âm lượng</b> cho tới khi lên màn hình khoá."],
    ),
    "Pixel": (
        ["Nhấn giữ nút <b>Nguồn</b> để mở menu nguồn.",
         "Chạm và <b>giữ</b> mục “Tắt nguồn” cho tới khi hiện “Khởi động lại ở chế độ an toàn”, rồi chọn OK."],
        ["Tắt hẳn máy, sau đó bấm nút Nguồn để mở.",
         "Khi hiện logo (hoạt hình), <b>giữ nút Giảm âm lượng</b> cho tới khi lên màn hình khoá."],
    ),
    "Huawei": (
        ["Tắt hẳn máy (nhấn giữ nút Nguồn → Tắt nguồn)."],
        ["Bấm nút Nguồn để mở máy.",
         "Khi hiện logo, <b>giữ nút Giảm âm lượng</b> cho tới khi lên màn hình khoá. Nếu không được, thử giữ cả <b>Tăng và Giảm âm lượng</b>."],
    ),
    "Khác": (
        ["Nhấn giữ nút <b>Nguồn</b>, chạm và <b>giữ</b> mục “Tắt nguồn” cho tới khi hiện “Khởi động lại ở chế độ an toàn”, rồi chọn OK."],
        ["Tắt hẳn máy, sau đó bấm nút Nguồn để mở.",
         "Khi hiện logo, <b>giữ nút Giảm âm lượng</b> cho tới khi lên màn hình khoá (Sony, Asus, LG, Tecno, Infinix… đều dùng cách này)."],
    ),
}

# Vị trí “Số hiệu bản dựng” (nhấn 7 lần để bật Tuỳ chọn nhà phát triển)
DEV_PATH = {
    "Samsung": "Cài đặt → Giới thiệu điện thoại → Thông tin phần mềm → <b>Số hiệu bản dựng</b>",
    "Xiaomi": "Cài đặt → Giới thiệu điện thoại → <b>Phiên bản MIUI</b> (hoặc <b>Phiên bản HyperOS</b>)",
    "OPPO": "Cài đặt → Giới thiệu thiết bị → Phiên bản → <b>Số hiệu bản dựng</b>",
    "Vivo": "Cài đặt → Giới thiệu điện thoại → Thông tin phiên bản → <b>Số hiệu bản dựng</b> (hoặc <b>Phiên bản phần mềm</b>)",
    "Pixel": "Cài đặt → Giới thiệu điện thoại → <b>Số hiệu bản dựng</b>",
    "Huawei": "Cài đặt → Giới thiệu điện thoại → <b>Số hiệu bản dựng</b>",
    "Khác": "Cài đặt → Giới thiệu điện thoại → <b>Số hiệu bản dựng</b> (có thể nằm trong “Thông tin phần mềm”)",
}
DEV_MENU = {
    "Samsung": "Cài đặt → Tuỳ chọn nhà phát triển (nằm cuối danh sách Cài đặt)",
    "Xiaomi": "Cài đặt → Cài đặt bổ sung → Tuỳ chọn nhà phát triển",
    "OPPO": "Cài đặt → Cài đặt bổ sung (hoặc Hệ thống) → Tuỳ chọn nhà phát triển",
    "Vivo": "Cài đặt → Hệ thống (hoặc Quản lý hệ thống) → Tuỳ chọn nhà phát triển",
    "Pixel": "Cài đặt → Hệ thống → Tuỳ chọn nhà phát triển",
    "Huawei": "Cài đặt → Hệ thống và cập nhật → Tuỳ chọn nhà phát triển",
    "Khác": "Cài đặt → Hệ thống → Tuỳ chọn nhà phát triển",
}


def ol(items: list[str]) -> str:
    return "<br>".join(f"<b>{i}.</b>&nbsp;{t}" for i, t in enumerate(items, 1))


def safe_mode_html(brand: str, alt: bool = False) -> str:
    main, other = SAFE_MODE[brand]
    return ol(other if alt else main)


def dev_html(brand: str) -> str:
    return (ol([f"Mở {DEV_PATH[brand]}.",
                "Nhấn liên tiếp <b>7 lần</b> cho tới khi hiện “Bạn đã là nhà phát triển” (có thể cần nhập mã PIN/mật khẩu màn hình khoá).",
                f"Mở {DEV_MENU[brand]}."]))


USB_HTML = ol([
    "Trong Tuỳ chọn nhà phát triển, bật công tắc <b>Gỡ lỗi USB</b> (USB debugging), rồi chọn Cho phép/OK ở hộp thoại cảnh báo.",
    "Nếu thấy mục “Chế độ USB” hoặc “Sử dụng USB cho”, hãy chọn <b>Truyền tệp</b> (File transfer). Xiaomi có thể yêu cầu đăng nhập tài khoản Mi để bật.",
])

CONNECT_HTML = ol([
    "Dùng cáp USB <b>có hỗ trợ truyền dữ liệu</b> (một số cáp sạc rẻ tiền chỉ sạc được, không nhận thiết bị).",
    "Cắm điện thoại vào máy tính. Trên điện thoại sẽ hiện hộp thoại “Cho phép gỡ lỗi USB?”: tích <b>Luôn cho phép từ máy tính này</b> rồi chạm <b>Cho phép</b>.",
    "Nếu khung ADB bên dưới báo “ADB đã sẵn sàng” (hoặc bạn đã bấm “Tải ADB tự động” xong), ứng dụng sẽ tự nhận thiết bị trong vài giây.",
])

AFTER_HTML = ol([
    "Ứng dụng tự chuyển sang màn hình <b>Quét ứng dụng</b>. Hãy quét ngay trong Chế độ an toàn để quảng cáo không làm gián đoạn.",
    "Xem các ứng dụng có mức rủi ro cao, bấm <b>Gỡ cài đặt</b> (hoặc Vô hiệu hoá) với ứng dụng bạn chắc chắn là rác.",
    "Xong việc, <b>khởi động lại điện thoại bình thường</b> để thoát Chế độ an toàn.",
])

TIP_AIRPLANE = ("Mẹo: nếu quảng cáo hiện quá nhanh, kéo thanh thông báo xuống và bật <b>Chế độ máy bay</b> trước khi làm các bước trên. "
                "Quảng cáo cần Internet nên thường sẽ ngừng hiện.")


STEP_NAMES = ["Hãng máy", "Chế độ an toàn", "Nhà phát triển", "Gỡ lỗi USB", "Kết nối"]
