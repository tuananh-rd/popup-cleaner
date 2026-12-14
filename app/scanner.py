"""Quét thiết bị qua ADB: liệt kê ứng dụng cài thêm và thu thập các dấu hiệu rủi ro."""
from __future__ import annotations

import re
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from . import parsers as P
from .scoring import Assessment, Signal, assess

GENERIC_SEGMENTS = {"com", "org", "net", "io", "app", "apps", "android", "mobile", "vn", "co", "me"}


def pretty_name(pkg: str) -> str:
    parts = [p for p in pkg.split(".") if p.lower() not in GENERIC_SEGMENTS] or pkg.split(".")
    words = [w for part in parts[-2:] for w in re.split(r"[_-]", part) if w]
    return " ".join(w.capitalize() for w in words)


@dataclass
class AppInfo:
    package: str
    name: str = ""
    installer: str = ""
    apk: str = ""
    version: str = ""
    first_install: str = ""
    last_update: str = ""
    permissions: list[str] = field(default_factory=list)
    granted: set[str] = field(default_factory=set)
    has_overlay: bool = False
    accessibility: bool = False
    device_admin: bool = False
    notif_listener: bool = False
    has_launcher: bool | None = None
    disabled: bool = False
    days_since_install: int | None = None
    uid: int | None = None
    notif_count: int | None = None      # None = không đọc được
    alarm_wakeups: int | None = None
    bg_starts: int | None = None
    services: int | None = None
    assessment: Assessment = field(default_factory=Assessment)

    @property
    def install_ago(self) -> str:
        return human_ago(self.days_since_install)

    @property
    def install_text(self) -> str:
        return _fmt(self.first_install) + (f"  ·  {self.install_ago}" if self.days_since_install is not None else "")

    @property
    def update_text(self) -> str:
        return _fmt(self.last_update)

    @property
    def score(self) -> int:
        return self.assessment.score

    @property
    def level(self) -> str:
        return self.assessment.level

    @property
    def signals(self) -> list[Signal]:
        return self.assessment.signals


def human_ago(days: int | None) -> str:
    if days is None:
        return "không rõ"
    if days == 0:
        return "hôm nay"
    if days == 1:
        return "hôm qua"
    if days < 30:
        return f"{days} ngày trước"
    if days < 365:
        return f"{days // 30} tháng trước"
    return f"{days // 365} năm trước"


def _fmt(stamp: str) -> str:
    try:
        return time.strftime("%d/%m/%Y %H:%M", time.strptime(stamp[:19], "%Y-%m-%d %H:%M:%S"))
    except ValueError:
        return stamp or "Không rõ"


def _days_since(stamp: str) -> int | None:
    try:
        t = time.mktime(time.strptime(stamp[:19], "%Y-%m-%d %H:%M:%S"))
        return max(0, int((time.time() - t) // 86400))
    except (ValueError, OverflowError):
        return None


class _Context:
    """Dữ liệu dùng chung cho cả máy (đọc một lần)."""
    def __init__(self, adb) -> None:
        self.listing = P.parse_package_list(adb.shell("pm list packages -3 -i -f"))
        if not self.listing:
            self.listing = P.parse_package_list(adb.shell("pm list packages -3"))
        self.disabled = P.parse_package_names(adb.shell("pm list packages -3 -d"))
        for pkg in self.disabled:
            self.listing.setdefault(pkg, {"installer": "", "apk": ""})
        self.acc = P.parse_component_list(adb.shell("settings get secure enabled_accessibility_services"))
        self.notif = P.parse_component_list(adb.shell("settings get secure enabled_notification_listeners"))
        self.admins = P.parse_device_admins(adb.shell("dumpsys device_policy"))
        self.launcher = P.parse_launcher_packages(adb.shell(
            "cmd package query-activities --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER"))
        # hoạt động: mỗi nguồn có thể bị máy từ chối -> None (UI hiện "không đọc được")
        self.notifs = self._read(adb, "dumpsys notification --noredact", P.parse_notifications)
        self.alarms = self._read(adb, "dumpsys alarm", P.parse_alarm_wakeups)
        self.services = self._read(adb, "dumpsys activity services", P.parse_running_services)
        self.starts = self._read(
            adb, "logcat -d -t 4000 -b main,system ActivityTaskManager:I ActivityManager:I '*:S'", P.parse_activity_starts)

    @staticmethod
    def _read(adb, cmd: str, parse):
        try:
            out = adb.shell(cmd, timeout=40)
        except Exception:  # noqa: BLE001 - nguồn không đọc được thì bỏ qua
            return None
        if not out.strip() or re.search(r"Permission Denial|SecurityException|not allowed", out[:400]):
            return None
        return parse(out)


def _inspect(adb, pkg: str, ctx: _Context, whitelist, hunter) -> AppInfo:
    d = P.parse_dumpsys_package(adb.shell(f"dumpsys package {pkg}", timeout=40))
    overlay = P.parse_appop_overlay(adb.shell(f"cmd appops get {pkg} SYSTEM_ALERT_WINDOW"))
    if overlay is None:
        overlay = "android.permission.SYSTEM_ALERT_WINDOW" in d.granted
    entry = ctx.listing[pkg]
    info = AppInfo(
        package=pkg, name=pretty_name(pkg),
        installer=entry["installer"] or d.installer, apk=entry["apk"],
        version=d.version, first_install=d.first_install, last_update=d.last_update,
        permissions=d.requested, granted=d.granted, has_overlay=overlay,
        accessibility=pkg in ctx.acc, device_admin=pkg in ctx.admins, notif_listener=pkg in ctx.notif,
        has_launcher=(pkg in ctx.launcher) if ctx.launcher else None,
        disabled=pkg in ctx.disabled or d.disabled,
        days_since_install=_days_since(d.first_install), uid=d.uid,
        notif_count=None if ctx.notifs is None else ctx.notifs.get(pkg, 0),
        alarm_wakeups=None if ctx.alarms is None else ctx.alarms.get(pkg, 0),
        services=None if ctx.services is None else ctx.services.get(pkg, 0),
        bg_starts=None if ctx.starts is None or d.uid is None
        else sum(1 for p, u in ctx.starts if p == pkg and u == d.uid),
    )
    info.assessment = assess(info, hunter, whitelist)
    return info


def scan(adb, whitelist=(), hunter=None, progress=None, cancelled=lambda: False) -> list[AppInfo]:
    """Trả về danh sách AppInfo đã chấm điểm, sắp xếp từ đáng ngờ nhất."""
    def step(frac: float, msg: str) -> None:
        if progress:
            progress(frac, msg)

    step(0.03, "Đang đọc danh sách ứng dụng và cấu hình hệ thống…")
    ctx = _Context(adb)
    pkgs = sorted(ctx.listing)
    total = max(1, len(pkgs))
    results: list[AppInfo] = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        for done, info in enumerate(ex.map(lambda p: _inspect(adb, p, ctx, whitelist, hunter), pkgs), 1):
            results.append(info)
            step(0.1 + 0.9 * done / total, f"Đang phân tích {done}/{total}: {info.name}")
            if cancelled():
                break
    results.sort(key=lambda a: (-a.score, a.package))
    return results


def rescan_one(adb, pkg: str, whitelist=(), hunter=None) -> AppInfo | None:
    """Đọc lại một ứng dụng sau khi thao tác. Trả về None nếu ứng dụng không còn trên thiết bị."""
    ctx = _Context(adb)
    return _inspect(adb, pkg, ctx, whitelist, hunter) if pkg in ctx.listing else None
