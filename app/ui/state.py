from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from ..actions import Actions
from ..hunter import Hunter
from ..scoring import assess
from ..store import ActionLog, Config


class AppState(QObject):
    device_changed = Signal()
    apps_changed = Signal()
    log_changed = Signal()
    toast = Signal(str, bool)
    goto = Signal(int)

    def __init__(self) -> None:
        super().__init__()
        self.config = Config.load()
        self.log = ActionLog()
        self.adb = None
        self.demo = False
        self.info: dict[str, str] = {}
        self.apps: list = []
        self.scanned = False
        self.hunter: Hunter | None = None
        self.actions: Actions | None = None

    @property
    def connected(self) -> bool:
        return self.adb is not None

    def set_device(self, adb, info: dict, demo: bool = False) -> None:
        same = self.adb is not None and getattr(self.adb, "serial", None) == getattr(adb, "serial", 0) and self.demo == demo
        self.adb, self.info, self.demo = adb, info, demo
        if not same:
            self.apps, self.scanned = [], False
            self.hunter = Hunter(adb)
        self.actions = Actions(adb, self.log)
        self.device_changed.emit()
        self.apps_changed.emit()

    def disconnect_device(self) -> None:
        self.adb = self.actions = self.hunter = None
        self.demo = False
        self.info, self.apps, self.scanned = {}, [], False
        self.device_changed.emit()
        self.apps_changed.emit()

    def reassess(self) -> None:
        hits = self.hunter.hits() if self.hunter else None
        for a in self.apps:
            a.assessment = assess(a, hits, self.config.whitelist)
        self.apps.sort(key=lambda a: (-a.score, a.package))
        self.apps_changed.emit()
