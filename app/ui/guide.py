"""Nội dung hướng dẫn kết nối từng bước, theo hãng điện thoại.

Mỗi bước gồm (ý chính, ý phụ): ý chính hiển thị lớn, ý phụ hiển thị nhỏ hơn.
Tên menu có thể khác đôi chút tuỳ phiên bản Android và giao diện của hãng.
"""

BRANDS = ["Samsung", "Xiaomi", "OPPO", "Vivo", "Pixel", "Huawei", "Khác"]
BRAND_NOTE = {
    "Samsung": "Áp dụng cho: điện thoại Samsung Galaxy",
    "Xiaomi": "Áp dụng cho: Xiaomi, Redmi, POCO",
    "OPPO": "Áp dụng cho: OPPO, Realme, OnePlus",
    "Vivo": "Áp dụng cho: Vivo, iQOO",
    "Pixel": "Áp dụng cho: Google Pixel, Motorola, Nokia",
    "Huawei": "Áp dụng cho: Huawei, Honor",
    "Khác": "Áp dụng cho: Sony, Asus, LG, Tecno, Infinix và các hãng còn lại",
}

_POWER_MENU = [
    ("Nhấn giữ nút Nguồn", "Là nút bên cạnh thân điện thoại. Menu tắt nguồn sẽ hiện ra."),
    ("Chạm và giữ chữ “Tắt nguồn”", "Giữ khoảng 2–3 giây, đừng chạm nhanh."),
    ("Chọn “Chế độ an toàn” (hoặc OK)", "Máy tự khởi động lại. Khi thấy chữ “Chế độ an toàn” ở góc màn hình là đã xong."),
]


def _alt(logo: str, extra: str = "") -> list[tuple[str, str]]:
    return [
        ("Tắt hẳn điện thoại", "Nếu quảng cáo che màn hình, giữ nút Nguồn khoảng 10–15 giây để máy tự tắt."),
        ("Bật máy lên lại", "Nhấn giữ nút Nguồn cho tới khi màn hình sáng."),
        (f"Khi hiện logo {logo}, giữ nút Giảm âm lượng",
         "Nút Giảm âm lượng là nút nhỏ bên cạnh máy (có dấu “–”). Giữ liên tục cho tới khi vào màn hình chính." + extra),
    ]


SAFE_MODE = {
    "Samsung": ([
        ("Nhấn giữ nút Nguồn", "Nếu hiện trợ lý Bixby thay vì menu tắt nguồn: kéo thanh thông báo xuống rồi chạm biểu tượng nguồn ⏻."),
        _POWER_MENU[1],
        ("Chạm “Chế độ an toàn”", "Máy tự khởi động lại. Khi thấy chữ “Chế độ an toàn” ở góc dưới màn hình là đã xong."),
    ], _alt("Samsung")),
    "Xiaomi": (_POWER_MENU, _alt("Xiaomi", " Nếu không được, thử lại và giữ nút Tăng âm lượng, hoặc giữ cả hai nút.")),
    "OPPO": (_POWER_MENU, _alt("hãng")),
    "Vivo": (_POWER_MENU, _alt("vivo")),
    "Pixel": (_POWER_MENU, _alt("hãng")),
    "Huawei": ([
        ("Tắt hẳn điện thoại", "Nhấn giữ nút Nguồn rồi chọn Tắt nguồn."),
        ("Bật máy lên lại", "Nhấn giữ nút Nguồn cho tới khi màn hình sáng."),
        ("Khi hiện logo, giữ nút Giảm âm lượng", "Giữ liên tục cho tới khi vào màn hình chính. Nếu không được, thử giữ cả hai nút Tăng và Giảm âm lượng."),
    ], _alt("hãng", " Nếu không được, thử giữ cả hai nút Tăng và Giảm âm lượng.")),
    "Khác": (_POWER_MENU, _alt("hãng")),
}

# Vị trí “Số hiệu bản dựng” (chạm 7 lần để bật Tuỳ chọn nhà phát triển)
DEV_PATH = {
    "Samsung": ("Cài đặt → Giới thiệu điện thoại → Thông tin phần mềm → Số hiệu bản dựng", "Số hiệu bản dựng"),
    "Xiaomi": ("Cài đặt → Giới thiệu điện thoại → Phiên bản MIUI (hoặc Phiên bản HyperOS)", "Phiên bản MIUI / HyperOS"),
    "OPPO": ("Cài đặt → Giới thiệu thiết bị → Phiên bản → Số hiệu bản dựng", "Số hiệu bản dựng"),
    "Vivo": ("Cài đặt → Giới thiệu điện thoại → Thông tin phiên bản → Số hiệu bản dựng (hoặc Phiên bản phần mềm)", "Số hiệu bản dựng"),
    "Pixel": ("Cài đặt → Giới thiệu điện thoại → Số hiệu bản dựng", "Số hiệu bản dựng"),
    "Huawei": ("Cài đặt → Giới thiệu điện thoại → Số hiệu bản dựng", "Số hiệu bản dựng"),
    "Khác": ("Cài đặt → Giới thiệu điện thoại → Số hiệu bản dựng (có thể nằm trong “Thông tin phần mềm”)", "Số hiệu bản dựng"),
}
DEV_MENU = {
    "Samsung": "Cài đặt → Tuỳ chọn nhà phát triển (ở cuối danh sách Cài đặt)",
    "Xiaomi": "Cài đặt → Cài đặt bổ sung → Tuỳ chọn nhà phát triển",
    "OPPO": "Cài đặt → Cài đặt bổ sung (hoặc Hệ thống) → Tuỳ chọn nhà phát triển",
    "Vivo": "Cài đặt → Hệ thống (hoặc Quản lý hệ thống) → Tuỳ chọn nhà phát triển",
    "Pixel": "Cài đặt → Hệ thống → Tuỳ chọn nhà phát triển",
    "Huawei": "Cài đặt → Hệ thống và cập nhật → Tuỳ chọn nhà phát triển",
    "Khác": "Cài đặt → Hệ thống → Tuỳ chọn nhà phát triển",
}

BIG, SMALL, GRAY = 18, 13, "#6E6E73"


def ol(items: list[tuple[str, str]]) -> str:
    """Ý chính cỡ lớn, đậm; ý phụ cỡ nhỏ, màu xám."""
    out = []
    for i, (main, detail) in enumerate(items, 1):
        out.append(
            f"<p style='margin:0 0 16px 0'><span style='font-size:{BIG}px;font-weight:600'>"
            f"<span style='color:#0071E3'>{i}.</span>&nbsp;&nbsp;{main}</span><br>"
            f"<span style='font-size:{SMALL}px;color:{GRAY}'>{detail}</span></p>")
    return "".join(out)


def safe_mode_html(brand: str, alt: bool = False) -> str:
    main, other = SAFE_MODE[brand]
    return ol(other if alt else main)


def dev_html(brand: str) -> str:
    path, short = DEV_PATH[brand]
    return ol([
        (f"Tìm mục “{short}”", f"Đường đi: {path}"),
        ("Chạm liên tục 7 lần vào mục đó", "Chạm nhanh tay. Khi hiện “Bạn đã là nhà phát triển” là được. Có thể phải nhập mã mở khoá màn hình."),
        ("Mở menu “Tuỳ chọn nhà phát triển”", f"Đường đi: {DEV_MENU[brand]}"),
    ])


USB_HTML = ol([
    ("Bật công tắc “Gỡ lỗi USB”", "Nằm trong Tuỳ chọn nhà phát triển. Chạm OK nếu có hộp thoại cảnh báo hiện ra."),
    ("Chọn “Truyền tệp” cho chế độ USB", "Nếu không thấy mục này thì bỏ qua. Một số máy Xiaomi yêu cầu đăng nhập tài khoản Mi mới bật được."),
])

CONNECT_HTML = ol([
    ("Cắm điện thoại vào máy tính bằng cáp USB", "Dùng cáp có truyền dữ liệu. Một số cáp rẻ tiền chỉ sạc được, máy tính sẽ không nhận thiết bị."),
    ("Chạm “Cho phép” trên điện thoại", "Hộp thoại “Cho phép gỡ lỗi USB?” sẽ hiện lên. Tích “Luôn cho phép từ máy tính này” để lần sau không phải hỏi lại."),
    ("Chờ vài giây", "Khi trạng thái bên dưới chuyển sang màu xanh, ứng dụng sẽ tự vào màn hình chính. Nếu báo cần ADB, hãy bấm “Tải ADB tự động”."),
])

TIP_AIRPLANE = ("Mẹo: nếu quảng cáo hiện quá nhanh, hãy kéo thanh thông báo xuống và bật <b>Chế độ máy bay</b> trước. "
                "Quảng cáo cần Internet nên thường sẽ ngừng hiện.")

AFTER_NOTE = ("<b>Quan trọng:</b> khi đang ở Chế độ an toàn, các ứng dụng rác bị tắt tạm thời. "
              "Sau khi gỡ xong, hãy <b>khởi động lại điện thoại bình thường</b> (nhấn giữ nút Nguồn → Khởi động lại) để thoát Chế độ an toàn.")
SAFE_BANNER = ("<b>Điện thoại đang ở Chế độ an toàn.</b> Các ứng dụng đã cài đang bị tạm tắt nên chưa hoạt động. "
               "Gỡ xong, hãy khởi động lại điện thoại bình thường (nhấn giữ nút Nguồn → Khởi động lại) để thoát chế độ này.")

STEP_NAMES = ["Hãng máy", "Chế độ an toàn", "Nhà phát triển", "Gỡ lỗi USB", "Kết nối"]
