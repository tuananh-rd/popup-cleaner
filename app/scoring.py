"""Chấm điểm nghi ngờ dựa trên bằng chứng kỹ thuật. Không phải kết luận tuyệt đối."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

TRUSTED_INSTALLERS = {
    "com.android.vending", "com.sec.android.app.samsungapps", "com.xiaomi.mipicks",
    "com.huawei.appmarket", "com.heytap.market", "com.oppo.market", "com.vivo.appstore",
    "com.amazon.venezia", "com.google.android.feedback",
}

# Ứng dụng phổ biến: nếu cài từ kho ứng dụng chính thức thì không bị đánh dấu rủi ro.
POPULAR_PREFIXES = (
    "com.facebook.", "com.instagram.", "com.whatsapp", "com.zing.zalo", "org.telegram.",
    "com.spotify.", "com.shopee.", "com.grabtaxi.", "com.microsoft.", "com.google.",
    "org.mozilla.", "com.brave.", "com.netflix.", "com.zhiliaoapp.", "com.ss.android.ugc.",
    "com.tinder", "com.viber.", "com.skype.", "com.discord", "com.twitter.", "com.linkedin.",
    "com.lazada.", "vn.com.", "com.vng.", "com.mservice.", "com.tiki.", "com.samsung.",
)

# Không bao giờ cho thao tác (hệ thống / thành phần cốt lõi).
PROTECTED_PREFIXES = (
    "com.android.", "android", "com.google.android.gms", "com.google.android.gsf",
    "com.google.android.packageinstaller", "com.google.android.permissioncontroller",
    "com.google.android.apps.nexuslauncher", "com.sec.android.app.launcher",
    "com.miui.home", "com.miui.securitycenter", "com.samsung.android.", "com.qualcomm.",
    "com.mediatek.", "com.oppo.launcher", "com.huawei.android.launcher", "com.coloros.",
)

SUSPICIOUS_NAME = re.compile(
    r"(cleaner|clean|booster|boost|speed|battery|saver|antivirus|virus|flashlight|torch|"
    r"wallpaper|junk|optimi[sz]|memory|ram\b|charge|cooler|cooling)", re.I)

LEVELS = {"high": "Rủi ro cao", "medium": "Rủi ro trung bình", "low": "Rủi ro thấp"}
LEVELS_SHORT = {"high": "Cao", "medium": "Trung bình", "low": "Thấp"}   # nhãn gọn cho danh sách


@dataclass
class Signal:
    key: str
    text: str
    weight: int
    kind: str = "warn"   # evidence | warn | info


@dataclass
class Assessment:
    score: int = 0
    level: str = "low"
    signals: list[Signal] = field(default_factory=list)
    protected: bool = False
    trusted: bool = False


def is_protected(pkg: str) -> bool:
    return pkg == "android" or pkg.startswith(PROTECTED_PREFIXES)


def level_for(score: int) -> str:
    return "high" if score >= 60 else "medium" if score >= 30 else "low"


def assess(app, hunter: dict[str, set[str]] | None = None, whitelist=()) -> Assessment:
    """app: AppInfo (xem scanner). hunter: {'overlay': {...pkg}, 'focus': {...pkg}} từ chức năng Giám sát trực tiếp."""
    a = Assessment(protected=is_protected(app.package))
    sig = a.signals
    hunter = hunter or {}

    if app.package in hunter.get("overlay", ()):
        sig.append(Signal("hunter_overlay", "Đã ghi nhận hiển thị cửa sổ chồng lên màn hình trong lúc giám sát", 60, "evidence"))
    elif app.package in hunter.get("focus", ()):
        sig.append(Signal("hunter_focus", "Tự xuất hiện ở lớp trên cùng của màn hình trong lúc giám sát", 25, "evidence"))
    if app.has_overlay:
        sig.append(Signal("overlay", "Có quyền hiển thị trên các ứng dụng khác", 30))
    if app.accessibility:
        sig.append(Signal("accessibility", "Đang bật dịch vụ Hỗ trợ tiếp cận (có thể đọc và điều khiển nội dung màn hình)", 25))
    if app.device_admin:
        sig.append(Signal("device_admin", "Đang là quản trị viên thiết bị (khó gỡ cài đặt)", 30))
    if app.notif_listener:
        sig.append(Signal("notif_listener", "Có quyền đọc nội dung thông báo", 10))
    if app.has_launcher is False:
        sig.append(Signal("no_launcher", "Không có biểu tượng trên màn hình chính (ẩn khỏi người dùng)", 20))
    if app.installer not in TRUSTED_INSTALLERS:
        sig.append(Signal("sideload", "Không cài đặt từ kho ứng dụng chính thức (cài từ tệp APK hoặc nguồn không xác định)", 15))
    perms = set(app.granted) | set(app.permissions)
    if "android.permission.REQUEST_INSTALL_PACKAGES" in perms:
        sig.append(Signal("install_pkgs", "Có quyền cài đặt thêm ứng dụng khác", 10))
    if "android.permission.USE_FULL_SCREEN_INTENT" in perms:
        sig.append(Signal("fullscreen", "Có quyền hiển thị giao diện toàn màn hình đột ngột", 5))
    if ("android.permission.RECEIVE_BOOT_COMPLETED" in perms
            and (app.has_overlay or app.has_launcher is False)):
        sig.append(Signal("boot", "Tự khởi chạy khi thiết bị khởi động", 5))
    if SUSPICIOUS_NAME.search(app.package):
        sig.append(Signal("name", "Tên gói thuộc nhóm thường bị lạm dụng (dọn dẹp, tăng tốc, tiết kiệm pin, đèn pin…)", 8))
    if app.days_since_install is not None:
        if app.days_since_install <= 7:
            sig.append(Signal("recent", f"Mới cài đặt {app.install_ago}. Nếu quảng cáo bắt đầu xuất hiện trong khoảng thời gian này, đây là đối tượng cần ưu tiên kiểm tra", 5))
        elif app.days_since_install <= 14:
            sig.append(Signal("recent", f"Cài đặt {app.install_ago}", 0, "info"))
    # hoạt động bất thường (đọc từ nhật ký hệ thống; None = không đọc được)
    if app.bg_starts:
        if app.bg_starts >= 10:
            sig.append(Signal("bg_starts", f"Tự mở giao diện của chính nó {app.bg_starts} lần trong nhật ký gần đây (đặc trưng của ứng dụng quảng cáo)", 30))
        elif app.bg_starts >= 3:
            sig.append(Signal("bg_starts", f"Tự mở giao diện của chính nó {app.bg_starts} lần trong nhật ký gần đây", 20))
    if app.notif_count and app.notif_count >= 3:
        sig.append(Signal("notif_many", f"Đang hiển thị đồng thời {app.notif_count} thông báo", 12 if app.notif_count >= 6 else 8))
    if app.alarm_wakeups and app.alarm_wakeups >= 30:
        sig.append(Signal("alarms", f"Thường xuyên đánh thức thiết bị ({app.alarm_wakeups} lần)", 8))
    if app.services and (app.has_overlay or app.has_launcher is False):
        sig.append(Signal("services", f"Chạy {app.services} dịch vụ nền dù không phải ứng dụng được sử dụng thường xuyên", 5))

    a.trusted = (app.installer in TRUSTED_INSTALLERS and app.package.startswith(POPULAR_PREFIXES)
                 and not any(s.kind == "evidence" for s in sig))
    if app.package in whitelist:
        a.trusted = True
    if a.trusted:
        sig.append(Signal("trusted", "Đã được người dùng đánh dấu tin cậy" if app.package in whitelist
                          else "Ứng dụng phổ biến, cài đặt từ kho ứng dụng chính thức", 0, "info"))
        a.score = min(15, sum(s.weight for s in sig))
    else:
        a.score = min(100, sum(s.weight for s in sig))
    a.level = level_for(a.score)
    sig.sort(key=lambda s: (-{"evidence": 2, "warn": 1, "info": 0}[s.kind], -s.weight))
    return a
