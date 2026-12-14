"""Giám sát trực tiếp: theo dõi cửa sổ trên cùng và các cửa sổ chồng lên màn hình để xác định ứng dụng gây ra pop-up."""
from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field

from . import parsers as P

IGNORED = {"com.android.systemui", "com.android.settings", "android", "com.google.android.apps.nexuslauncher",
           "com.sec.android.app.launcher", "com.miui.home", "com.android.launcher3"}


@dataclass
class Sighting:
    package: str
    focus: int = 0
    overlay: int = 0
    last_seen: float = 0.0


class Hunter:
    def __init__(self, adb, keep_seconds: int = 120) -> None:
        self.adb = adb
        self.keep = keep_seconds
        self.samples: deque[tuple[float, str | None, frozenset[str]]] = deque()

    def sample(self) -> tuple[str | None, set[str]]:
        focus_txt = self.adb.shell("dumpsys window | grep -E 'mCurrentFocus|mFocusedApp'", timeout=15)
        if not P.parse_focus(focus_txt):
            focus_txt += self.adb.shell("dumpsys activity activities | grep -E 'ResumedActivity'", timeout=15)
        focus = P.parse_focus(focus_txt)
        overlays = P.parse_overlay_windows(self.adb.shell("dumpsys window windows", timeout=20))
        now = time.time()
        self.samples.append((now, focus, frozenset(overlays)))
        while self.samples and now - self.samples[0][0] > self.keep:
            self.samples.popleft()
        return focus, overlays

    def report(self, window: int = 20, system_pkgs: set[str] | None = None) -> list[Sighting]:
        """Các gói xuất hiện trong `window` giây gần nhất (trừ hệ thống), mạnh nhất lên đầu."""
        ignore = IGNORED | (system_pkgs or set())
        cutoff = time.time() - window
        seen: dict[str, Sighting] = {}
        for ts, focus, overlays in self.samples:
            if ts < cutoff:
                continue
            if focus and focus not in ignore:
                s = seen.setdefault(focus, Sighting(focus))
                s.focus += 1
                s.last_seen = ts
            for pkg in overlays:
                if pkg in ignore:
                    continue
                s = seen.setdefault(pkg, Sighting(pkg))
                s.overlay += 1
                s.last_seen = ts
        return sorted(seen.values(), key=lambda s: (-s.overlay, -s.focus, s.package))

    def hits(self, window: int = 3600) -> dict[str, set[str]]:
        out = {"overlay": set(), "focus": set()}
        for s in self.report(window):
            (out["overlay"] if s.overlay else out["focus"]).add(s.package)
        return out
