"""Các thao tác trên điện thoại. Mọi thao tác đều do người dùng bấm, và được ghi nhật ký."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from . import parsers as P
from .scoring import is_protected
from .store import ActionLog, data_dir


@dataclass
class Result:
    ok: bool
    message: str
    output: str = ""
    detail: str = ""   # chỉ ghi vào nhật ký (vd. đường dẫn sao lưu)


class Actions:
    def __init__(self, adb, log: ActionLog | None = None) -> None:
        self.adb = adb
        self.log = log or ActionLog()

    def _done(self, action: str, pkg: str, res: Result) -> Result:
        self.log.add(action, pkg, res.ok, (res.message + " " + res.detail).strip())
        return res

    def _guard(self, action: str, pkg: str) -> Result | None:
        if not re.fullmatch(r"[A-Za-z][\w]*(\.[\w]+)+", pkg):
            return self._done(action, pkg, Result(False, "Tên gói không hợp lệ."))
        if is_protected(pkg):
            return self._done(action, pkg, Result(False, "Đây là thành phần hệ thống nên không được phép thao tác."))
        return None

    # --- nhẹ nhất: thu hồi quyền ---------------------------------------------------
    def revoke_overlay(self, pkg: str) -> Result:
        if (g := self._guard("revoke_overlay", pkg)):
            return g
        self.adb.shell(f"cmd appops set {pkg} SYSTEM_ALERT_WINDOW deny")
        now = P.parse_appop_overlay(self.adb.shell(f"cmd appops get {pkg} SYSTEM_ALERT_WINDOW"))
        ok = now is False
        return self._done("revoke_overlay", pkg, Result(
            ok, "Đã thu hồi quyền hiển thị trên các ứng dụng khác." if ok else "Không thể thu hồi quyền (thiết bị có thể đã chặn thao tác này)."))

    def allow_overlay(self, pkg: str) -> Result:
        self.adb.shell(f"cmd appops set {pkg} SYSTEM_ALERT_WINDOW allow")
        return self._done("allow_overlay", pkg, Result(True, "Đã cấp lại quyền hiển thị trên các ứng dụng khác."))

    def stop_accessibility(self, pkg: str) -> Result:
        if (g := self._guard("stop_accessibility", pkg)):
            return g
        cur = self.adb.shell("settings get secure enabled_accessibility_services").strip()
        items = [x for x in (cur.split(":") if cur and cur != "null" else []) if not x.startswith(pkg + "/")]
        if items:
            self.adb.shell(f"settings put secure enabled_accessibility_services {':'.join(items)}")
        else:
            self.adb.shell("settings delete secure enabled_accessibility_services")
        still = pkg in P.parse_component_list(self.adb.shell("settings get secure enabled_accessibility_services"))
        return self._done("stop_accessibility", pkg, Result(
            not still, "Đã tắt dịch vụ Hỗ trợ tiếp cận của ứng dụng." if not still else "Thiết bị không cho phép tắt dịch vụ Hỗ trợ tiếp cận từ máy tính."))

    # --- tắt thử / bật lại -------------------------------------------------------
    def disable(self, pkg: str) -> Result:
        if (g := self._guard("disable", pkg)):
            return g
        out = self.adb.shell(f"pm disable-user --user 0 {pkg}")
        ok = "disabled" in out.lower()
        return self._done("disable", pkg, Result(
            ok, "Đã vô hiệu hoá ứng dụng. Nếu quảng cáo không còn xuất hiện, có thể gỡ cài đặt hoàn toàn." if ok else f"Không thể vô hiệu hoá: {out.strip()[:120]}", out))

    def enable(self, pkg: str) -> Result:
        out = self.adb.shell(f"pm enable {pkg}")
        ok = "enabled" in out.lower()
        return self._done("enable", pkg, Result(ok, "Đã kích hoạt lại ứng dụng." if ok else f"Không thể kích hoạt lại: {out.strip()[:120]}", out))

    # --- xoá / khôi phục ---------------------------------------------------------
    def backup_apk(self, pkg: str) -> Path | None:
        paths = re.findall(r"package:(\S+)", self.adb.shell(f"pm path {pkg}"))
        if not paths:
            return None
        dest = data_dir() / "backups" / pkg
        dest.mkdir(parents=True, exist_ok=True)
        ok = all(self.adb.pull(p, str(dest / Path(p).name)) for p in paths)
        return dest if ok else None

    def remove_admin(self, pkg: str) -> bool:
        comp = P.parse_device_admins(self.adb.shell("dumpsys device_policy")).get(pkg)
        if not comp:
            return True
        self.adb.shell(f"dpm remove-active-admin --user 0 {comp}")
        return pkg not in P.parse_device_admins(self.adb.shell("dumpsys device_policy"))

    def uninstall(self, pkg: str, backup: bool = True) -> Result:
        """Gỡ cho người dùng hiện tại (--user 0). Khôi phục được bằng restore()."""
        if (g := self._guard("uninstall", pkg)):
            return g
        note = detail = ""
        if backup:
            d = self.backup_apk(pkg)
            note = " Đã sao lưu tệp APK." if d else " (Không sao lưu được tệp APK.)"
            detail = str(d or "")
        out = self.adb.shell(f"pm uninstall --user 0 {pkg}")
        if "DEVICE_POLICY" in out or "Failure" in out and "admin" in out.lower():
            if self.remove_admin(pkg):
                out = self.adb.shell(f"pm uninstall --user 0 {pkg}")
            else:
                return self._done("uninstall", pkg, Result(
                    False, "Ứng dụng đang là quản trị viên thiết bị. Vui lòng vào Cài đặt > Bảo mật > "
                           "Ứng dụng quản trị thiết bị, tắt quyền của ứng dụng này rồi gỡ cài đặt lại.", out))
        ok = "Success" in out
        return self._done("uninstall", pkg, Result(
            ok, ("Đã gỡ cài đặt ứng dụng." + note) if ok else f"Không thể gỡ cài đặt: {out.strip()[:140]}", out, detail))

    def restore(self, pkg: str) -> Result:
        out = self.adb.shell(f"cmd package install-existing --user 0 {pkg}")
        ok = "installed for user" in out.lower() or "success" in out.lower()
        if ok:
            self.adb.shell(f"pm enable {pkg}")
        return self._done("restore", pkg, Result(ok, "Đã khôi phục ứng dụng." if ok else f"Không thể khôi phục: {out.strip()[:140]}", out))
