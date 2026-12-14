from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QButtonGroup, QHBoxLayout, QMainWindow, QPushButton, QStackedWidget,
                               QVBoxLayout, QWidget)

from .page_connect import ConnectPage
from .page_hunter import HunterPage
from .page_misc import LogPage, SettingsPage
from .page_scan import ScanPage
from .state import AppState
from .theme import BLUE, SUB, make_icon
from .widgets import Dot, Tile, Toast, label

NAV = [("Kết nối thiết bị", "phone"), ("Quét ứng dụng", "scan"), ("Giám sát trực tiếp", "eye"),
       ("Nhật ký thao tác", "log"), ("Cài đặt", "gear")]


class MainWindow(QMainWindow):
    def __init__(self, state: AppState | None = None) -> None:
        super().__init__()
        self.setWindowTitle("Dọn Pop-up")
        self.resize(1200, 780)
        self.setMinimumSize(1000, 660)
        self.state = state or AppState()
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        h = QHBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)

        side = QWidget()
        side.setObjectName("sidebar")
        side.setFixedWidth(230)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(14, 22, 14, 16)
        sl.setSpacing(3)
        brand = QHBoxLayout()
        brand.setSpacing(10)
        brand.addWidget(Tile("popup", 34, "✦"))
        bc = QVBoxLayout()
        bc.setSpacing(0)
        bc.addWidget(label("Dọn Pop-up", "appname"))
        bc.addWidget(label("dành cho Android", "appsub"))
        brand.addLayout(bc)
        brand.addStretch()
        sl.addLayout(brand)
        sl.addSpacing(18)

        self.stack = QStackedWidget()
        s = self.state
        self.toast = Toast(root)
        t = self.toast.show_msg
        self.p_connect, self.p_scan = ConnectPage(s, t), ScanPage(s, t)
        self.p_hunter, self.p_log, self.p_set = HunterPage(s, t), LogPage(s, t), SettingsPage(s, t)
        self.p_hunter.inspect_requested = self.inspect
        for p in (self.p_connect, self.p_scan, self.p_hunter, self.p_log, self.p_set):
            self.stack.addWidget(p)

        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.nav = []
        for i, (text, icon) in enumerate(NAV):
            b = QPushButton("  " + text)
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setIconSize(b.iconSize().expandedTo(b.iconSize()))
            b.setProperty("icon_name", icon)
            b.clicked.connect(lambda _=False, i=i: self.go(i))
            self.group.addButton(b, i)
            sl.addWidget(b)
            self.nav.append(b)
        sl.addStretch()

        self.chip = QWidget()
        cl = QHBoxLayout(self.chip)
        cl.setContentsMargins(10, 8, 10, 8)
        cl.setSpacing(8)
        self.chip_dot = Dot("#AEAEB2", 9)
        self.chip_lbl = label("Chưa kết nối", "muted")
        cl.addWidget(self.chip_dot)
        cl.addWidget(self.chip_lbl, 1)
        sl.addWidget(self.chip)

        h.addWidget(side)
        h.addWidget(self.stack, 1)

        s.goto.connect(self.go)
        s.device_changed.connect(self.update_chip)
        self.update_chip()
        self.go(0)

    def go(self, i: int) -> None:
        self.stack.setCurrentIndex(i)
        for j, b in enumerate(self.nav):
            b.setChecked(i == j)
            b.setIcon(make_icon(b.property("icon_name"), BLUE if i == j else SUB))
        if i == 3:
            self.p_log.refresh()

    def update_chip(self) -> None:
        s = self.state
        from PySide6.QtGui import QColor
        if s.connected:
            self.chip_dot.color = QColor("#34C759")
            name = "Thiết bị mô phỏng" if s.demo else (s.info.get("model") or "Điện thoại")
            self.chip_lbl.setText(name)
        else:
            self.chip_dot.color = QColor("#AEAEB2")
            self.chip_lbl.setText("Chưa kết nối")
        self.chip_dot.update()

    def inspect(self, pkg: str) -> None:
        self.state.reassess()
        self.go(1)
        self.p_scan.focus_package(pkg)

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
