"""Các hàm thuần (không gọi ADB) để đọc đầu ra của lệnh adb shell. Dễ kiểm thử."""
from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class Device:
    serial: str
    state: str          # device / unauthorized / offline
    model: str = ""

    @property
    def ready(self) -> bool:
        return self.state == "device"


def parse_devices(text: str) -> list[Device]:
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(("List of", "*")):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        m = re.search(r"model:(\S+)", line)
        out.append(Device(parts[0], parts[1], m.group(1).replace("_", " ") if m else ""))
    return out


def parse_package_list(text: str) -> dict[str, dict]:
    """`pm list packages -3 -i -f` -> {pkg: {installer, apk}} (chịu được nhiều định dạng)."""
    res: dict[str, dict] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("package:"):
            continue
        body = line[len("package:"):]
        installer = ""
        m = re.search(r"\s+installer=(\S+)", body)
        if m:
            installer = "" if m.group(1) == "null" else m.group(1)
            body = body[:m.start()]
        apk = ""
        if "=" in body:  # định dạng -f: /data/app/x/base.apk=com.pkg
            apk, body = body.rsplit("=", 1)
        pkg = body.strip()
        if pkg:
            res[pkg] = {"installer": installer, "apk": apk}
    return res


def parse_package_names(text: str) -> set[str]:
    return set(parse_package_list(text))


def parse_component_list(text: str) -> set[str]:
    """`settings get secure enabled_accessibility_services` -> tập package."""
    text = text.strip()
    if not text or text == "null":
        return set()
    pkgs = set()
    for item in text.split(":"):
        item = item.strip()
        if "/" in item:
            pkgs.add(item.split("/", 1)[0])
    return pkgs


def parse_device_admins(text: str) -> dict[str, str]:
    """`dumpsys device_policy` -> {package: component} của các Device Admin đang bật."""
    admins: dict[str, str] = {}
    base_indent = None
    for line in text.splitlines():
        if base_indent is None:
            if "Enabled Device Admins" in line:
                base_indent = len(line) - len(line.lstrip())
            continue
        if not line.strip():
            continue
        if len(line) - len(line.lstrip()) <= base_indent:
            break  # hết khối "Enabled Device Admins"
        m = re.search(r"ComponentInfo\{([\w.]+)/([^}\s]+)\}", line)
        if m:
            admins[m.group(1)] = f"{m.group(1)}/{m.group(2)}"
    return admins


def parse_launcher_packages(text: str) -> set[str]:
    return set(re.findall(r"^\s*(?:priority=\d+\s+)?([A-Za-z][\w.]*)/[\w.$]+", text, re.M))


@dataclass
class PackageDetail:
    version: str = ""
    first_install: str = ""
    last_update: str = ""
    installer: str = ""
    requested: list[str] = field(default_factory=list)
    granted: set[str] = field(default_factory=set)
    disabled: bool = False
    uid: int | None = None


def parse_dumpsys_package(text: str) -> PackageDetail:
    d = PackageDetail()
    if m := re.search(r"userId=(\d+)", text):
        d.uid = int(m.group(1))
    if m := re.search(r"versionName=(\S+)", text):
        d.version = m.group(1)
    if m := re.search(r"firstInstallTime=(.+)", text):
        d.first_install = m.group(1).strip()
    if m := re.search(r"lastUpdateTime=(.+)", text):
        d.last_update = m.group(1).strip()
    if m := re.search(r"installerPackageName=(\S+)", text):
        d.installer = "" if m.group(1) == "null" else m.group(1)
    # requested permissions: các dòng thụt vào ngay sau tiêu đề
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.strip().startswith("requested permissions:"):
            for sub in lines[i + 1:]:
                s = sub.strip()
                if not s or s.endswith(":") or "=" in s.split(":")[0]:
                    break
                d.requested.append(s.split(":")[0].strip())
            break
    for m in re.finditer(r"([\w.]+): granted=(true|false)", text):
        if m.group(2) == "true":
            d.granted.add(m.group(1))
    if m := re.search(r"User 0:.*?enabled=(\d)", text):
        d.disabled = m.group(1) in ("2", "3")
    return d


def parse_appop_overlay(text: str) -> bool | None:
    """`cmd appops get <pkg> SYSTEM_ALERT_WINDOW` -> True nếu allow; None nếu không đọc được."""
    m = re.search(r"SYSTEM_ALERT_WINDOW:\s*(\w+)", text)
    if not m:
        return None
    return m.group(1) == "allow"


_NON_APP = {"StatusBar", "NotificationShade", "NavigationBar", "Splash", "ScreenDecor"}


def parse_focus(text: str) -> str | None:
    """Gói của cửa sổ đang có focus (hoặc activity đang chạy)."""
    for pat in (r"mCurrentFocus=Window\{[^}]*?\s(?:u\d+\s)?([\w.]+)/[^}\s]+\}",
                r"(?:mResumedActivity|topResumedActivity)[^\n]*?\s(?:u\d+\s)([\w.]+)/"):
        m = re.search(pat, text)
        if m:
            return m.group(1)
    return None


_OVERLAY_TYPES = {"2002", "2003", "2006", "2007", "2010", "2038", "APPLICATION_OVERLAY",
                  "SYSTEM_ALERT", "PHONE", "PRIORITY_PHONE", "SYSTEM_OVERLAY", "TOAST"}


def parse_overlay_windows(text: str) -> set[str]:
    """`dumpsys window windows` -> các gói đang có cửa sổ kiểu overlay hiển thị trên màn hình."""
    found: set[str] = set()
    blocks = re.split(r"\n\s*Window #\d+ ", "\n" + text)
    for b in blocks[1:]:
        pkg_m = re.search(r"package=([\w.]+)", b) or re.match(r"Window\{[^}]*?\s(?:u\d+\s)?([\w.]+)[/}]", b)
        ty_m = re.search(r"\bty=(\w+)", b)
        if not pkg_m or not ty_m or ty_m.group(1) not in _OVERLAY_TYPES:
            continue
        if re.search(r"(mViewVisibility=0x0|isVisible=true|mHasSurface=true|isOnScreen=true)", b):
            found.add(pkg_m.group(1))
    return found


# --- Hoạt động đáng ngờ ---------------------------------------------------------------
def parse_notifications(text: str) -> dict[str, int]:
    """`dumpsys notification --noredact` -> số thông báo đang hiển thị theo gói."""
    out: dict[str, int] = {}
    for m in re.finditer(r"NotificationRecord\([^:\n]*:\s*pkg=([\w.]+)", text):
        out[m.group(1)] = out.get(m.group(1), 0) + 1
    return out


def parse_alarm_wakeups(text: str) -> dict[str, int]:
    """`dumpsys alarm` -> số lần app đánh thức máy (mục Alarm Stats)."""
    out: dict[str, int] = {}
    for m in re.finditer(r"u\d+a\d+:([\w.]+)\s+[^\n]*?(\d+) wakeups", text):
        out[m.group(1)] = max(out.get(m.group(1), 0), int(m.group(2)))
    return out


def parse_activity_starts(text: str) -> list[tuple[str, int]]:
    """logcat ActivityTaskManager: các lần mở activity -> [(gói được mở, uid của bên gọi)]."""
    res = []
    for m in re.finditer(r"START u\d+ \{[^}\n]*?cmp=([\w.]+)/[^\s}]+[^}\n]*\}[^\n]*?from uid (\d+)", text):
        res.append((m.group(1), int(m.group(2))))
    return res


def parse_running_services(text: str) -> dict[str, int]:
    """`dumpsys activity services` -> số dịch vụ đang chạy theo gói."""
    out: dict[str, int] = {}
    for m in re.finditer(r"ServiceRecord\{[0-9a-f]+ u\d+ ([\w.]+)/", text):
        out[m.group(1)] = out.get(m.group(1), 0) + 1
    return out
