from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QButtonGroup, QFrame, QHBoxLayout, QMainWindow, QPushButton, QStackedWidget,
                               QVBoxLayout, QWidget)

from .page_connect import ConnectPage
from .page_hunter import HunterPage
from .page_misc import LogPage, SettingsPage
from .page_scan import ScanPage
from .state import AppState
from .theme import BLUE, SUB, make_icon
from .widgets import Dot, Toast, button, label, wait_all

# Chỉ số các trang trong khu vực làm việc (chỉ truy cập được sau khi đã kết nối thiết bị)
PAGE_SCAN, PAGE_HUNTER, PAGE_LOG, PAGE_SETTINGS = range(4)
NAV = [("Quét ứng dụng", "scan"), ("Giám sát trực tiếp", "eye"), ("Nhật ký thao tác", "log"), ("Cài đặt", "gear")]
SIDEBAR_W = 230


class MainWindow(QMainWindow):
    def closeEvent(self, e) -> None:
        self.p_connect.timer.stop()
        wait_all()
        super().closeEvent(e)

    """Chưa kết nối: chỉ hiện màn hình Kết nối. Đã kết nối: hiện khu vực làm việc, ẩn màn hình Kết nối."""

    def __init__(self, state: AppState | None = None) -> None:
        super().__init__()
        self.setWindowTitle("Dọn Pop-up")
        self.resize(1240, 800)
        self.setMinimumSize(1020, 680)
        self.state = state or AppState()
        s = self.state

        central = QWidget()
        central.setObjectName("root")
        self.setCentralWidget(central)
        cl = QVBoxLayout(central)
        cl.setContentsMargins(0, 0, 0, 0)
        self.root = QStackedWidget()
        cl.addWidget(self.root)
        self.toast = Toast(central)

        # trang 0: kết nối thiết bị (toàn cửa sổ)
        self.p_connect = ConnectPage(s, self.toast.show_msg)
        self.root.addWidget(self.p_connect)

        # trang 1: khu vực làm việc = thanh bên + nội dung
        shell = QWidget()
        sh = QHBoxLayout(shell)
        sh.setContentsMargins(0, 0, 0, 0)
        sh.setSpacing(0)
        sh.addWidget(self._build_sidebar())
        self.stack = QStackedWidget()
        t = self.toast.show_msg
        self.p_scan, self.p_hunter = ScanPage(s, t), HunterPage(s, t)
        self.p_log, self.p_set = LogPage(s, t), SettingsPage(s, t)
        self.p_hunter.inspect_requested = self.inspect
        for p in (self.p_scan, self.p_hunter, self.p_log, self.p_set):
            self.stack.addWidget(p)
        sh.addWidget(self.stack, 1)
        self.root.addWidget(shell)

        s.goto.connect(self.go)
        s.device_changed.connect(self.sync)
        self.sync()

    # --- thanh bên ----------------------------------------------------------------------
    def _build_sidebar(self) -> QWidget:
        side = QWidget()
        side.setObjectName("sidebar")
        side.setFixedWidth(SIDEBAR_W)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(14, 30, 14, 16)
        sl.setSpacing(4)

        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.nav = []
        for i, (text, icon) in enumerate(NAV):
            b = QPushButton("  " + text)
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setProperty("icon_name", icon)
            b.clicked.connect(lambda _=False, i=i: self.go(i))
            self.group.addButton(b, i)
            sl.addWidget(b)
            self.nav.append(b)
        sl.addStretch()

        card = QFrame()
        card.setObjectName("devicecard")
        v = QVBoxLayout(card)
        v.setContentsMargins(14, 12, 14, 10)
        v.setSpacing(2)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.chip_dot = Dot("#34C759", 9)
        self.chip_name = label("")
        self.chip_name.setStyleSheet("font-weight:600;")
        row.addWidget(self.chip_dot)
        row.addWidget(self.chip_name, 1)
        v.addLayout(row)
        self.chip_sub = label("", "caption")
        v.addWidget(self.chip_sub)
        v.addSpacing(4)
        self.b_disc = button("Ngắt kết nối", "plain")
        self.b_disc.setStyleSheet("text-align:left;padding:4px 0;")
        self.b_disc.clicked.connect(lambda: self.state.disconnect_device(manual=True))
        v.addWidget(self.b_disc, 0, Qt.AlignLeft)
        sl.addWidget(card)
        return side

    # --- luồng hiển thị --------------------------------------------------------------------
    def sync(self) -> None:
        """Đồng bộ màn hình theo trạng thái kết nối."""
        s = self.state
        if s.connected:
            name = s.info.get("model") or "Điện thoại"
            self.chip_name.setText(name)
            self.chip_sub.setText(f"Android {s.info.get('android', '?')} · đã kết nối")
            if self.root.currentIndex() != 1:
                self.root.setCurrentIndex(1)
                self.toast.offset = SIDEBAR_W // 2
                self.go(PAGE_SCAN)
                self.toast.show_msg(f"Đã kết nối {name}.", True)
        else:
            self.toast.offset = 0
            self.root.setCurrentIndex(0)

    def go(self, i: int) -> None:
        self.stack.setCurrentIndex(i)
        for j, b in enumerate(self.nav):
            b.setChecked(i == j)
            b.setIcon(make_icon(b.property("icon_name"), BLUE if i == j else SUB))
        if i == PAGE_LOG:
            self.p_log.refresh()

    def inspect(self, pkg: str) -> None:
        self.state.reassess()
        self.go(PAGE_SCAN)
        self.p_scan.focus_package(pkg)
