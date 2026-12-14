"""Điện thoại giả để dùng thử và kiểm thử. Trả về văn bản giống lệnh adb thật,
nên đi qua đúng các parser/scanner/actions như khi dùng máy thật."""
from __future__ import annotations

import re
import time
from pathlib import Path

from .parsers import Device

LAUNCHER = "com.google.android.apps.nexuslauncher"
PLAY, SIDE = "com.android.vending", "com.google.android.packageinstaller"
OVL = "android.permission.SYSTEM_ALERT_WINDOW"
BOOT = "android.permission.RECEIVE_BOOT_COMPLETED"
INST = "android.permission.REQUEST_INSTALL_PACKAGES"
FULL = "android.permission.USE_FULL_SCREEN_INTENT"
NET = "android.permission.INTERNET"

# pkg: (installer, ngày trước, quyền, overlay, launcher, accessibility, admin, notif_listener)
APPS = {
    "com.zing.zalo": (PLAY, 400, [NET, "android.permission.CAMERA"], False, True, False, False, False),
    "com.facebook.orca": (PLAY, 380, [NET, OVL], True, True, False, False, False),
    "com.spotify.music": (PLAY, 200, [NET, BOOT], False, True, False, False, False),
    "com.shopee.vn": (PLAY, 150, [NET], False, True, False, False, False),
    "org.mozilla.firefox": (PLAY, 90, [NET], False, True, False, False, False),
    "org.fdroid.fdroid": (SIDE, 120, [NET, INST], False, True, False, False, False),
    "com.fastcharge.battery.saver.pro": (SIDE, 9, [NET, OVL, BOOT, FULL, INST], True, False, True, True, True),
    "com.super.cleaner.boost": (SIDE, 12, [NET, OVL, BOOT, INST], True, True, False, False, False),
    "com.hd.wallpaper.live4k": (PLAY, 20, [NET, OVL, FULL], True, True, False, False, False),
    "com.game.lucky.spin.reward": (SIDE, 6, [NET, FULL], False, False, False, False, True),
    "com.torch.led.flashlight": (PLAY, 60, [NET, "android.permission.CAMERA"], False, True, False, False, False),
}
ADWARE = "com.fastcharge.battery.saver.pro"
ACTIVITY = {
    "com.zing.zalo": (6, 80, 2, 0),            # ứng dụng nhắn tin hợp pháp: nhiều thông báo là bình thường
    "com.spotify.music": (1, 10, 1, 0),
    ADWARE: (5, 140, 2, 14),
    "com.super.cleaner.boost": (2, 45, 1, 4),
    "com.game.lucky.spin.reward": (3, 5, 0, 0),
}
UIDS = {p: 10100 + i for i, p in enumerate(APPS)}


def _ts(days: int) -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() - days * 86400))


class MockAdb:
    is_mock = True

    def __init__(self) -> None:
        self.serial = "DEMO-0001"
        self.adb_path = "(demo)"
        self.removed: set[str] = set()
        self.disabled: set[str] = set()
        self.denied_overlay: set[str] = set()
        self.acc_off: set[str] = set()
        self.admins_off: set[str] = set()
        self.ticks = 0
        self.block_admin_removal = False   # máy thật thường chặn gỡ admin qua dpm

    # --- giao diện giống Adb ---------------------------------------------------
    def devices(self) -> list[Device]:
        return [Device(self.serial, "device", "Demo Phone")]

    def start_server(self) -> None:
        pass

    def pull(self, remote: str, local: str) -> bool:
        Path(local).write_bytes(b"demo apk")
        return True

    def _live(self):
        return [p for p in APPS if p not in self.removed]

    def shell(self, cmd: str, timeout: int = 30) -> str:
        time.sleep(0.01)
        c = cmd.strip()
        if c.startswith("getprop"):
            return {"ro.product.model": "Demo Phone 5G", "ro.product.manufacturer": "Demo",
                    "ro.build.version.release": "14",
                    "ro.sys.safemode": "1" if getattr(self, "safe_mode", False) else ""}.get(c.split()[-1], "") + "\n"
        if c.startswith("pm list packages -3 -d"):
            return "".join(f"package:{p}\n" for p in self._live() if p in self.disabled)
        if c.startswith("pm list packages -3"):
            return "".join(f"package:/data/app/~~x==/{p}-1==/base.apk={p}  installer={APPS[p][0]}\n"
                           for p in self._live())
        if c == "settings get secure enabled_accessibility_services":
            items = [f"{p}/{p}.A11yService" for p, a in APPS.items()
                     if a[5] and p not in self.acc_off and p not in self.removed]
            return (":".join(items) or "null") + "\n"
        if c == "settings get secure enabled_notification_listeners":
            items = [f"{p}/{p}.Notif" for p, a in APPS.items() if a[7] and p not in self.removed]
            return (":".join(items) or "null") + "\n"
        if c.startswith("settings put secure enabled_accessibility_services"):
            keep = c.split(None, 4)[-1].split(":")
            self.acc_off |= {p for p in APPS if APPS[p][5]} - {k.split("/")[0] for k in keep}
            return ""
        if c.startswith("settings delete secure enabled_accessibility_services"):
            self.acc_off |= {p for p in APPS if APPS[p][5]}
            return ""
        if c == "dumpsys device_policy":
            lines = "".join(f"    admin=ComponentInfo{{{p}/{p}.AdminReceiver}}:\n      uid=10200\n"
                            for p, a in APPS.items() if a[6] and p not in self.admins_off and p not in self.removed)
            return ("Device Policy Manager state:\n  Enabled Device Admins (User 0, provisioningState: 0):\n"
                    + lines + "  Password quality: 0\n")
        if c.startswith("cmd package query-activities"):
            rows = "".join(f"  {p}/.MainActivity\n" for p, a in APPS.items() if a[4] and p not in self.removed)
            return ("12 activities found:\n  Intent { act=android.intent.action.MAIN cat=[android.intent.category.LAUNCHER] }\n"
                    f"  {LAUNCHER}/.NexusLauncherActivity\n" + rows)
        if m := re.match(r"dumpsys package (\S+)", c):
            return self._dump_pkg(m.group(1))
        if m := re.match(r"cmd appops get (\S+) SYSTEM_ALERT_WINDOW", c):
            a = APPS.get(m.group(1))
            if not a:
                return "No operations.\n"
            allowed = a[3] and m.group(1) not in self.denied_overlay
            return f"SYSTEM_ALERT_WINDOW: {'allow' if allowed else 'default; rejectTime=+2d'}\n"
        if m := re.match(r"cmd appops set (\S+) SYSTEM_ALERT_WINDOW (\w+)", c):
            (self.denied_overlay.add if m.group(2) == "deny" else self.denied_overlay.discard)(m.group(1))
            return ""
        if m := re.match(r"pm disable-user --user 0 (\S+)", c):
            self.disabled.add(m.group(1))
            return f"Package {m.group(1)} new state: disabled-user\n"
        if m := re.match(r"pm enable (\S+)", c):
            self.disabled.discard(m.group(1))
            return f"Package {m.group(1)} new state: enabled\n"
        if m := re.match(r"pm path (\S+)", c):
            return f"package:/data/app/~~x==/{m.group(1)}-1==/base.apk\n"
        if m := re.match(r"dpm remove-active-admin --user 0 (\S+)", c):
            if self.block_admin_removal:
                return "Exception: Attempt to remove non-test admin\n"
            self.admins_off.add(m.group(1).split("/")[0])
            return "Success: Admin removed\n"
        if m := re.match(r"pm uninstall --user 0 (\S+)", c):
            p = m.group(1)
            if APPS.get(p, (0,) * 7)[6] and p not in self.admins_off:
                return "Failure [DELETE_FAILED_DEVICE_POLICY_MANAGER]\n"
            self.removed.add(p)
            return "Success\n"
        if m := re.match(r"cmd package install-existing --user 0 (\S+)", c):
            self.removed.discard(m.group(1))
            return f"Package {m.group(1)} installed for user: 0\n"
        if c.startswith("dumpsys notification"):
            rows = "".join(
                f"    NotificationRecord(0x0{i:04x}{k}: pkg={p} user=UserHandle{{0}} id={k} tag=null importance=3)\n"
                for i, p in enumerate(self._live()) for k in range(ACTIVITY.get(p, (0,))[0]))
            return "Current Notification Manager state:\n  Notification List:\n" + rows
        if c.startswith("dumpsys alarm"):
            rows = "".join(f"    u0a{UIDS[p] - 10000}:{p} +1s2ms running, {ACTIVITY[p][1]} wakeups:\n"
                           for p in self._live() if p in ACTIVITY)
            return "Alarm Stats:\n" + rows
        if c.startswith("dumpsys activity services"):
            rows = "".join(f"  * ServiceRecord{{ab{i} u0 {p}/.BgService}}\n"
                           for i, p in enumerate(self._live()) for _ in range(ACTIVITY.get(p, (0, 0, 0))[2]))
            return "ACTIVITY MANAGER SERVICES (dumpsys activity services)\n  Active services:\n" + rows
        if c.startswith("logcat"):
            lines = []
            for p in self._live():
                n = ACTIVITY.get(p, (0, 0, 0, 0))[3]
                if p in self.disabled or p in self.denied_overlay:
                    n = 0
                for k in range(n):
                    lines.append(f"12-14 09:{50 + k % 9:02d}:1{k % 10}.123  1000  1100 I ActivityTaskManager: START u0 "
                                 f"{{act=android.intent.action.MAIN flg=0x10000000 cmp={p}/.AdActivity}} from uid {UIDS[p]}")
            lines.append(f"12-14 09:59:01.000  1000  1100 I ActivityTaskManager: START u0 {{act=android.intent.action.MAIN "
                         f"cmp=com.zing.zalo/.Main}} from uid 10999")   # người dùng mở từ launcher
            return "\n".join(lines) + "\n"
        if c.startswith("dumpsys window windows"):
            return self._windows()
        if c.startswith("dumpsys window"):
            self.ticks += 1
            who = "com.zing.zalo" if self.ticks % 3 else LAUNCHER
            return f"  mCurrentFocus=Window{{a1b2c3 u0 {who}/{who}.Main}}\n"
        if c.startswith("dumpsys activity"):
            return ""
        return ""

    def _dump_pkg(self, p: str) -> str:
        a = APPS.get(p)
        if not a:
            return "Unable to find package: " + p + "\n"
        inst, days, perms, *_ = a
        req = "".join(f"      {x}\n" for x in perms)
        gr = "".join(f"      {x}: granted=true\n" for x in perms if x != OVL)
        en = 3 if p in self.disabled else 0
        return (f"Packages:\n  Package [{p}] (abc123):\n    userId={UIDS[p]}\n    versionName=1.{days % 9}.0\n"
                f"    firstInstallTime={_ts(days)}\n    lastUpdateTime={_ts(days)}\n"
                f"    installerPackageName={inst}\n    requested permissions:\n{req}"
                f"    install permissions:\n{gr}"
                f"    User 0: ceDataInode=1 installed=true hidden=false suspended=false enabled={en}\n")

    def _windows(self) -> str:
        out = ("  Window #1 Window{111 u0 com.zing.zalo/com.zing.zalo.Main}:\n"
               "    mOwnerUid=10100 package=com.zing.zalo appop=NONE\n"
               "    mAttrs={ ty=BASE_APPLICATION fmt=RGBA }\n    mViewVisibility=0x0 mHasSurface=true\n")
        if ADWARE not in self.removed and ADWARE not in self.denied_overlay and ADWARE not in self.disabled:
            out += (f"  Window #2 Window{{222 u0 {ADWARE}/{ADWARE}.AdActivity}}:\n"
                    f"    mOwnerUid=10200 package={ADWARE} appop=SYSTEM_ALERT_WINDOW\n"
                    "    mAttrs={ ty=APPLICATION_OVERLAY fmt=TRANSLUCENT }\n    mViewVisibility=0x0 mHasSurface=true\n")
        return out
