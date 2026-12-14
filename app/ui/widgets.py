"""Các thành phần giao diện dùng chung."""
from __future__ import annotations

import zlib

from PySide6.QtCore import QObject, QPointF, QRectF, Qt, QThread, QTimer, Signal, Slot
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import (QDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel,
                               QPushButton, QVBoxLayout, QWidget)

from .theme import LEVEL_COLOR, TILE_COLORS


# --- chạy việc nặng ở luồng nền ------------------------------------------------------
class Worker(QThread):
    done = Signal(object)
    failed = Signal(str)
    progress = Signal(float, str)

    def __init__(self, fn) -> None:
        super().__init__()
        self.fn = fn
        self.cancelled = False

    def run(self) -> None:
        try:
            self.done.emit(self.fn(self))
        except Exception as e:  # noqa: BLE001 - hiển thị lỗi cho người dùng
            self.failed.emit(str(e) or e.__class__.__name__)


class _Relay(QObject):
    """Sống ở luồng chính: đảm bảo callback chạy trên luồng giao diện."""
    def __init__(self, on_done, on_fail, on_progress) -> None:
        super().__init__()
        self.cb = (on_done, on_fail, on_progress)

    @Slot(object)
    def done(self, r):
        if self.cb[0]:
            self.cb[0](r)

    @Slot(str)
    def failed(self, m):
        if self.cb[1]:
            self.cb[1](m)

    @Slot(float, str)
    def progress(self, f, m):
        if self.cb[2]:
            self.cb[2](f, m)


_alive: set = set()


def run_async(fn, on_done=None, on_fail=None, on_progress=None) -> Worker:
    w = Worker(fn)
    relay = _Relay(on_done, on_fail, on_progress)
    w.done.connect(relay.done)
    w.failed.connect(relay.failed)
    w.progress.connect(relay.progress)
    token = (w, relay)
    _alive.add(token)
    w.finished.connect(lambda: QTimer.singleShot(0, lambda: _alive.discard(token)))
    w.start()
    return w


def wait_all(ms: int = 8000) -> None:
    """Chờ các luồng nền kết thúc (dùng khi đóng cửa sổ để thoát sạch)."""
    for w, _ in list(_alive):
        w.wait(ms)


# --- thành phần nhỏ ------------------------------------------------------------------
def button(text: str, role: str = "secondary", parent=None) -> QPushButton:
    b = QPushButton(text, parent)
    b.setProperty("role", role)
    b.setCursor(Qt.PointingHandCursor)
    return b


def label(text: str = "", name: str = "", wrap: bool = False) -> QLabel:
    l = QLabel(text)
    if name:
        l.setObjectName(name)
    l.setWordWrap(wrap)
    return l


def card(layout_cls=QVBoxLayout, margins=(20, 18, 20, 18), spacing=10) -> tuple[QFrame, object]:
    f = QFrame()
    f.setObjectName("card")
    lay = layout_cls(f)
    lay.setContentsMargins(*margins)
    lay.setSpacing(spacing)
    return f, lay


def separator() -> QFrame:
    f = QFrame()
    f.setObjectName("sep")
    f.setFixedHeight(1)
    return f


class Pill(QLabel):
    def __init__(self, text: str = "", level: str = "gray") -> None:
        super().__init__(text)
        self.setObjectName("pill")
        self.set(text, level)
        self.setAlignment(Qt.AlignCenter)

    def set(self, text: str, level: str) -> None:
        self.setText(text)
        self.setProperty("level", level)
        self.style().unpolish(self)
        self.style().polish(self)


class Segmented(QFrame):
    changed = Signal(int)

    def __init__(self, items: list[str]) -> None:
        super().__init__()
        self.setObjectName("segmented")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(3, 3, 3, 3)
        lay.setSpacing(2)
        self.buttons = []
        for i, t in enumerate(items):
            b = QPushButton(t)
            b.setObjectName("seg")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, i=i: self.select(i))
            lay.addWidget(b)
            self.buttons.append(b)
        self.select(0, emit=False)

    def select(self, i: int, emit: bool = True) -> None:
        for j, b in enumerate(self.buttons):
            b.setChecked(i == j)
        self.index = i
        if emit:
            self.changed.emit(i)


class Tile(QWidget):
    """Ô vuông bo góc kiểu biểu tượng ứng dụng, màu theo tên gói."""
    def __init__(self, key: str = "", size: int = 40, text: str = "") -> None:
        super().__init__()
        self.setFixedSize(size, size)
        self.set(key, text)

    def set(self, key: str, text: str = "") -> None:
        self.color = QColor(TILE_COLORS[zlib.crc32(key.encode()) % len(TILE_COLORS)])
        self.text = (text or key.split(".")[-1][:1] or "?").upper()
        self.update()

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        g = QLinearGradient(0, 0, 0, self.height())
        g.setColorAt(0, self.color.lighter(112))
        g.setColorAt(1, self.color.darker(105))
        p.setBrush(g)
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(self.rect()), self.width() * .23, self.width() * .23)
        p.setPen(QColor("white"))
        f = QFont(self.font())
        f.setPixelSize(int(self.width() * .46))
        f.setBold(True)
        p.setFont(f)
        p.drawText(self.rect(), Qt.AlignCenter, self.text)


class Dot(QWidget):
    def __init__(self, color: str, size: int = 8) -> None:
        super().__init__()
        self.setFixedSize(size, size)
        self.color = QColor(color)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(self.color)
        p.setPen(Qt.NoPen)
        p.drawEllipse(self.rect())


class Dialog(QDialog):
    """Hộp thoại kiểu alert của Apple: thẻ trắng bo góc nổi trên nền mờ."""
    def __init__(self, parent, title: str, text: str, ok: str, cancel: str | None = "Huỷ",
                 role: str = "primary", icon_color: str | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setModal(True)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 28)
        box = QFrame()
        box.setObjectName("card")
        box.setStyleSheet("QFrame#card{border-radius:16px;border:1px solid #D8D8DD;}")
        sh = QGraphicsDropShadowEffect(box)
        sh.setBlurRadius(40)
        sh.setOffset(0, 10)
        sh.setColor(QColor(0, 0, 0, 70))
        box.setGraphicsEffect(sh)
        outer.addWidget(box)
        lay = QVBoxLayout(box)
        lay.setContentsMargins(26, 24, 26, 20)
        lay.setSpacing(8)
        if icon_color:
            t = Tile(icon_color, 44, "!")
            t.color = QColor(icon_color)
            lay.addWidget(t, 0, Qt.AlignHCenter)
        h = label(title, "h2")
        h.setAlignment(Qt.AlignCenter)
        h.setWordWrap(True)
        lay.addWidget(h)
        b = label(text, "muted", wrap=True)
        b.setAlignment(Qt.AlignCenter)
        lay.addWidget(b)
        lay.addSpacing(10)
        row = QHBoxLayout()
        row.setSpacing(10)
        if cancel:
            c = button(cancel, "gray")
            c.clicked.connect(self.reject)
            row.addWidget(c)
        o = button(ok, role)
        o.setDefault(True)
        o.clicked.connect(self.accept)
        row.addWidget(o)
        lay.addLayout(row)
        self.setFixedWidth(400)

    @staticmethod
    def ask(parent, title: str, text: str, ok: str = "Tiếp tục", role: str = "primary",
            cancel: str | None = "Huỷ", icon_color: str | None = None) -> bool:
        d = Dialog(parent, title, text, ok, cancel, role, icon_color)
        return d.exec() == QDialog.Accepted


class Toast(QLabel):
    """Thông báo nổi ngắn ở dưới cùng cửa sổ."""
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setStyleSheet("background:rgba(44,44,46,0.94);color:white;border-radius:14px;"
                           "padding:10px 18px;font-weight:500;")
        self.setAlignment(Qt.AlignCenter)
        self.hide()
        self.offset = 0          # dịch ngang khi có thanh bên
        self._t = QTimer(self, singleShot=True, interval=3800)
        self._t.timeout.connect(self.hide)

    def show_msg(self, msg: str, ok: bool = True) -> None:
        self.setText(("✓  " if ok else "!  ") + msg)
        full = self.fontMetrics().horizontalAdvance(self.text()) + 48
        w = min(full, 560, max(300, self.parent().width() - 120))
        self.setWordWrap(full > w)
        self.setFixedWidth(w)
        self.adjustSize()
        self.move((self.parent().width() - self.width()) // 2 + self.offset, 16)
        self.show()
        self.raise_()
        self._t.start()


class PhoneGlyph(QWidget):
    """Hình điện thoại minh hoạ trạng thái kết nối: idle (xám) / warn (cam) / ok (xanh lá)."""
    COLORS = {"idle": "#AEAEB2", "warn": "#FF9500", "ok": "#34C759"}

    def __init__(self, size: int = 132) -> None:
        super().__init__()
        self.setFixedSize(size, size)
        self.kind = "idle"

    def set_kind(self, kind: str) -> None:
        self.kind = kind
        self.update()

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        s = self.width()
        body = QRectF(s * .27, s * .05, s * .46, s * .90)
        g = QLinearGradient(0, body.top(), 0, body.bottom())
        g.setColorAt(0, QColor("#FFFFFF"))
        g.setColorAt(1, QColor("#EFEFF4"))
        p.setBrush(g)
        p.setPen(QPen(QColor("#3A3A3C"), 3))
        p.drawRoundedRect(body, s * .09, s * .09)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#3A3A3C"))
        p.drawRoundedRect(QRectF(s * .43, s * .10, s * .14, s * .03), s * .015, s * .015)
        col = QColor(self.COLORS.get(self.kind, "#AEAEB2"))
        c, r = QPointF(s * .68, s * .70), s * .19
        p.setBrush(QColor("#F5F5F7"))
        p.drawEllipse(c, r + 4, r + 4)       # viền tách khỏi thân máy
        p.setBrush(col)
        p.drawEllipse(c, r, r)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor("white"), s * .028, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        if self.kind == "ok":
            p.drawPolyline([QPointF(c.x() - r * .45, c.y() + r * .02), QPointF(c.x() - r * .1, c.y() + r * .37),
                            QPointF(c.x() + r * .5, c.y() - r * .35)])
        elif self.kind == "warn":
            p.drawLine(QPointF(c.x(), c.y() - r * .45), QPointF(c.x(), c.y() + r * .08))
            p.drawPoint(QPointF(c.x(), c.y() + r * .42))
        else:
            for dx in (-.42, 0, .42):
                p.drawPoint(QPointF(c.x() + r * dx, c.y()))
