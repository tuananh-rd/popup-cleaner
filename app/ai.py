"""Phân tích một ứng dụng bằng AI (tuỳ chọn). Chỉ gửi tên gói, quyền, nguồn cài và các dấu hiệu — không gửi dữ liệu cá nhân."""
from __future__ import annotations

import json
import urllib.error
import urllib.request

API_URL = "https://api.anthropic.com/v1/messages"

SYSTEM = (
    "Bạn là chuyên gia bảo mật Android hỗ trợ người dùng phân biệt ứng dụng quảng cáo không mong muốn (adware) với ứng dụng hợp pháp. "
    "Trả lời bằng tiếng Việt, văn phong chuyên nghiệp, ngắn gọn (tối đa 6 câu), tránh thuật ngữ không cần thiết. "
    "Nếu không chắc chắn về một tên gói cụ thể, phải nêu rõ là không chắc chắn và không được suy đoán thành sự thật. "
    "Kết thúc bằng một dòng: 'Khuyến nghị: <Giữ lại | Vô hiệu hoá | Gỡ cài đặt>' và nêu độ tin cậy của đánh giá (thấp/trung bình/cao)."
)


class AiError(Exception):
    pass


def build_prompt(app) -> str:
    sig = "\n".join(f"- {s.text}" for s in app.signals) or "- (không phát hiện dấu hiệu nào)"
    perms = ", ".join(p.replace("android.permission.", "") for p in app.permissions[:40]) or "không rõ"
    return (
        f"Tên gói: {app.package}\nNguồn cài đặt: {app.installer or 'không xác định / cài từ tệp APK'}\n"
        f"Thời gian cài đặt: {app.first_install or 'không xác định'}\nPhiên bản: {app.version or 'không xác định'}\n"
        f"Quyền ứng dụng yêu cầu: {perms}\nDấu hiệu kỹ thuật đã phát hiện:\n{sig}\n\n"
        "Thiết bị của người dùng đang liên tục hiển thị quảng cáo pop-up. "
        "Hãy đánh giá ứng dụng này có phải ứng dụng chính thống hay không và khả năng là nguyên nhân gây quảng cáo."
    )


def explain(app, api_key: str, model: str, timeout: int = 60) -> str:
    if not api_key:
        raise AiError("Chưa cấu hình khoá API. Vui lòng thêm trong mục Cài đặt.")
    body = json.dumps({"model": model, "max_tokens": 600, "system": SYSTEM,
                       "messages": [{"role": "user", "content": build_prompt(app)}]}).encode()
    req = urllib.request.Request(API_URL, data=body, method="POST", headers={
        "content-type": "application/json", "x-api-key": api_key, "anthropic-version": "2023-06-01"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = json.loads(e.read().decode()).get("error", {}).get("message", "")
        except (ValueError, OSError):
            pass
        raise AiError(f"Dịch vụ AI trả về lỗi {e.code}. {detail}".strip()) from e
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise AiError(f"Không thể kết nối tới dịch vụ AI: {e}") from e
    text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text").strip()
    if not text:
        raise AiError("Dịch vụ AI không trả về nội dung.")
    return text
