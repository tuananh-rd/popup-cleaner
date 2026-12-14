from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QFileDialog, QFrame, QGridLayout, QHBoxLayout, QProgressBar, QPushButton,
                               QLabel, QScrollArea, QStackedWidget, QVBoxLayout, QWidget)

from ..adb import Adb, download_platform_tools, find_adb
from ..device import device_info
from .guide import BRAND_NOTE, BRANDS, CONNECT_HTML, AFTER_NOTE, STEP_NAMES, TIP_AIRPLANE, USB_HTML, dev_html, safe_mode_html
from .widgets import Dot, PhoneGlyph, button, label, run_async

DOT = {"ok": "#34C759", "warn": "#FF9500", "idle": "#AEAEB2"}
LAST = len(STEP_NAMES) - 1


class ConnectPage(QWidget):
    """Màn hình đầu tiên: trình hướng dẫn từng bước, kết thúc bằng bước kết nối thiết bị."""

    def __init__(self, state, toast) -> None:
        super().__init__()
        self.setObjectName("page")
        self.state, self.toast = state, toast
        self.busy = False
        self.brand_index = -1
        self.step = 0
        self.max_step = 0

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setFrameShape(QFrame.NoFrame)
        outer.addWidget(sa)
        body = QWidget()
        body.setObjectName("page")
        sa.setWidget(body)
        hb = QHBoxLayout(body)
        hb.setContentsMargins(40, 36, 40, 32)
        hb.addStretch(1)
        colw = QWidget()
        colw.setObjectName("page")
        colw.setMinimumWidth(600)
        colw.setMaximumWidth(780)
        hb.addWidget(colw, 100)
        hb.addStretch(1)
        col = QVBoxLayout(colw)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)

        hero = label("Kết nối điện thoại Android", "hero")
        hero.setAlignment(Qt.AlignCenter)
        col.addWidget(hero)
        col.addSpacing(6)
        sub = label("Làm theo 5 bước ngắn dưới đây. Bạn có thể quay lại bất cứ lúc nào.", "subtitle", True)
        sub.setAlignment(Qt.AlignCenter)
        col.addWidget(sub)
        col.addSpacing(22)

        # thanh bước
        bar = QHBoxLayout()
        bar.setSpacing(4)
        self.dots: list[QPushButton] = []
        for i, name in enumerate(STEP_NAMES):
            b = QPushButton()
            b.setObjectName("stepdot")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, i=i: self.goto(i))
            bar.addWidget(b, 1)
            self.dots.append(b)
        col.addLayout(bar)
        col.addSpacing(10)

        # thẻ nội dung
        card = QFrame()
        card.setObjectName("card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(28, 26, 28, 22)
        cl.setSpacing(0)
        self.stack = QStackedWidget()
        self.stack.addWidget(self.page_brand())
        self.stack.addWidget(self.page_text("Vào Chế độ an toàn",
            "Chế độ an toàn tạm thời tắt mọi ứng dụng bạn đã cài, nên quảng cáo sẽ không còn hiện. "
            "Thành công khi góc màn hình có chữ “Chế độ an toàn”.", "g_safe", alt="g_alt", tip=TIP_AIRPLANE))
        self.stack.addWidget(self.page_text("Bật Tuỳ chọn nhà phát triển",
            "Đây là menu ẩn của Android, cần bật một lần để máy tính điều khiển được điện thoại.", "g_dev"))
        self.stack.addWidget(self.page_text("Bật Gỡ lỗi USB", "Cho phép máy tính trao đổi dữ liệu với điện thoại qua cáp.", None, html=USB_HTML))
        self.stack.addWidget(self.page_connect())
        nav = QHBoxLayout()
        self.b_back = button("‹  Quay lại", "plain")
        self.b_back.clicked.connect(lambda: self.goto(self.step - 1))
        self.b_next = button("Tiếp tục  ›", "primary")
        self.b_next.setMinimumWidth(150)
        self.b_next.clicked.connect(lambda: self.goto(self.step + 1))
        nav.addWidget(self.b_back)
        nav.addStretch()
        nav.addWidget(self.b_next)
        cl.addLayout(nav)
        cl.addSpacing(18)
        cl.addWidget(self.stack)
        col.addWidget(card)
        col.addStretch(1)

        state.device_changed.connect(self.on_state)
        self.timer = QTimer(self, interval=3000)
        self.timer.timeout.connect(self.poll)
        self.timer.start()
        self.status("idle", "Đang tìm thiết bị…", "Hãy kết nối điện thoại bằng cáp USB.")
        self.render_adb()
        self.goto(0)
        QTimer.singleShot(200, self.poll)

    # --- các trang của trình hướng dẫn ------------------------------------------------------
    def heading(self, lay, title: str, sub: str | None) -> None:
        t = label(title)
        t.setStyleSheet("font-weight:700;font-size:26px;")
        lay.addWidget(t)
        if sub:
            lay.addSpacing(4)
            lay.addWidget(label(sub, "muted", True))
        lay.addSpacing(16)

    def body_label(self, html: str) -> QLabel:
        b = label(html, "", True)
        b.setTextFormat(Qt.RichText)
        b.setStyleSheet("font-size:15px;")
        return b

    def page_brand(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        self.heading(v, "Điện thoại của bạn là hãng nào?", "Mỗi hãng có cách thao tác hơi khác nhau. Chọn đúng hãng để xem hướng dẫn chính xác.")
        grid = QGridLayout()
        grid.setSpacing(10)
        self.brand_btns = []
        for i, b in enumerate(BRANDS):
            btn = QPushButton(b)
            btn.setObjectName("brand")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _=False, i=i: self.pick_brand(i))
            grid.addWidget(btn, i // 4, i % 4)
            self.brand_btns.append(btn)
        v.addLayout(grid)
        v.addSpacing(10)
        self.brand_note = label("", "caption", True)
        v.addWidget(self.brand_note)
        v.addStretch()
        return w

    def page_text(self, title, sub, attr, html="", alt=None, tip=None) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        self.heading(v, title, sub)
        body = self.body_label(html)
        v.addWidget(body)
        if attr:
            setattr(self, attr, body)
        if alt:
            v.addSpacing(14)
            f = QFrame()
            f.setObjectName("altcard")
            fl = QVBoxLayout(f)
            fl.setContentsMargins(16, 14, 16, 14)
            t = label("Không được? Thử cách này")
            t.setStyleSheet("font-weight:600;")
            fl.addWidget(t)
            a = self.body_label("")
            fl.addWidget(a)
            setattr(self, alt, a)
            v.addWidget(f)
        if tip:
            v.addSpacing(10)
            f = QFrame()
            f.setObjectName("tipcard")
            fl = QVBoxLayout(f)
            fl.setContentsMargins(16, 12, 16, 12)
            fl.addWidget(label(tip, "", True))
            v.addWidget(f)
        v.addStretch()
        return w

    def page_connect(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        self.heading(v, "Kết nối với máy tính", None)
        v.addWidget(self.body_label(CONNECT_HTML))
        v.addSpacing(16)
        self.glyph = PhoneGlyph(110)
        v.addWidget(self.glyph, 0, Qt.AlignHCenter)
        row = QHBoxLayout()
        row.setSpacing(9)
        row.addStretch()
        self.dot = Dot(DOT["idle"], 10)
        self.st_title = label("", "h2")
        row.addWidget(self.dot)
        row.addWidget(self.st_title)
        row.addStretch()
        v.addLayout(row)
        v.addSpacing(4)
        self.st_sub = label("", "subtitle", True)
        self.st_sub.setAlignment(Qt.AlignCenter)
        v.addWidget(self.st_sub)
        v.addSpacing(12)
        self.b_main = button("Kiểm tra lại", "primary")
        self.b_main.setMinimumWidth(160)
        self.b_main.clicked.connect(self.retry)
        v.addWidget(self.b_main, 0, Qt.AlignHCenter)
        v.addSpacing(18)

        adb_card = QFrame()
        adb_card.setObjectName("altcard")
        al = QHBoxLayout(adb_card)
        al.setContentsMargins(18, 12, 18, 12)
        al.setSpacing(12)
        c2 = QVBoxLayout()
        c2.setSpacing(2)
        self.adb_title = label("")
        self.adb_title.setStyleSheet("font-weight:600;")
        self.adb_sub = label("", "caption", True)
        c2.addWidget(self.adb_title)
        c2.addWidget(self.adb_sub)
        al.addLayout(c2, 1)
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setFixedWidth(120)
        self.bar.hide()
        self.b_pick = button("Chọn đường dẫn…", "plain")
        self.b_pick.clicked.connect(self.pick_adb)
        self.b_dl = button("Tải ADB tự động", "secondary")
        self.b_dl.clicked.connect(self.download)
        al.addWidget(self.bar)
        al.addWidget(self.b_pick)
        al.addWidget(self.b_dl)
        v.addWidget(adb_card)
        v.addSpacing(12)
        f = QFrame()
        f.setObjectName("tipcard")
        fl = QVBoxLayout(f)
        fl.setContentsMargins(16, 12, 16, 12)
        fl.addWidget(label(AFTER_NOTE, "", True))
        v.addWidget(f)
        v.addStretch()
        return w

    # --- điều hướng ---------------------------------------------------------------------------
    def pick_brand(self, i: int) -> None:
        self.brand_index = i
        for j, b in enumerate(self.brand_btns):
            b.setChecked(i == j)
        name = BRANDS[i]
        self.brand_note.setText(BRAND_NOTE[name])
        self.g_safe.setText(safe_mode_html(name, alt=False))
        self.g_alt.setText(safe_mode_html(name, alt=True))
        self.g_dev.setText(dev_html(name))
        self.sync_nav()
        QTimer.singleShot(250, lambda: self.goto(1) if self.step == 0 and self.brand_index == i else None)

    def goto(self, i: int) -> None:
        if i < 0 or i > LAST or (i > 0 and self.brand_index < 0):
            return
        self.step = i
        self.max_step = max(self.max_step, i)
        self.stack.setCurrentIndex(i)
        self.sync_nav()

    def sync_nav(self) -> None:
        for i, b in enumerate(self.dots):
            state = "current" if i == self.step else ("done" if i < self.step else "todo")
            b.setText(("✓  " if state == "done" else f"{i + 1}.  ") + STEP_NAMES[i])
            b.setProperty("state", state)
            b.setEnabled(i == 0 or self.brand_index >= 0)
            b.style().unpolish(b)
            b.style().polish(b)
        self.b_back.setVisible(self.step > 0)
        self.b_next.setVisible(self.step < LAST)
        self.b_next.setEnabled(self.step > 0 or self.brand_index >= 0)

    def status(self, kind: str, title: str, sub: str) -> None:
        self.glyph.set_kind(kind)
        self.dot.color = QColor(DOT[kind])
        self.dot.update()
        self.st_title.setText(title)
        self.st_sub.setText(sub)

    def on_state(self) -> None:
        s = self.state
        self.b_main.setText("Kết nối lại" if s.paused else "Kiểm tra lại")
        if not s.connected and s.paused:
            self.status("idle", "Đã ngắt kết nối", "Chọn “Kết nối lại” khi bạn muốn tiếp tục.")

    def retry(self) -> None:
        self.state.paused = False
        self.b_main.setText("Kiểm tra lại")
        self.status("idle", "Đang tìm thiết bị…", "Hãy kết nối điện thoại bằng cáp USB.")
        self.poll()

    # --- ADB ------------------------------------------------------------------------------
    def adb_path(self) -> str | None:
        return find_adb(self.state.config.adb_path)

    def render_adb(self) -> None:
        path = self.adb_path()
        if path:
            self.adb_title.setText("ADB đã sẵn sàng")
            self.adb_sub.setText(path)
        else:
            self.adb_title.setText("Chưa tìm thấy ADB")
            self.adb_sub.setText("ADB là công cụ chính thức của Google dùng để giao tiếp với thiết bị Android (khoảng 7 MB).")
            self.status("warn", "Cần cài đặt ADB", "Chọn “Tải ADB tự động” ở khung bên dưới để tiếp tục.")
        self.b_dl.setVisible(not path)
        self.b_dl.setProperty("role", "primary" if not path else "secondary")
        self.b_dl.style().unpolish(self.b_dl)
        self.b_dl.style().polish(self.b_dl)

    def pick_adb(self) -> None:
        f, _ = QFileDialog.getOpenFileName(self, "Chọn tệp adb")
        if f:
            self.state.config.adb_path = f
            self.state.config.save()
            self.render_adb()
            self.retry()

    def poll(self) -> None:
        s = self.state
        if self.busy or s.simulated or s.paused:
            return
        path = self.adb_path()
        if not path:
            self.render_adb()
            return
        self.busy = True
        cur = getattr(s.adb, "serial", None)

        def work(_w):
            adb = Adb(path)
            adb.start_server()
            devs = adb.devices()
            ready = [d for d in devs if d.ready]
            info = None
            if ready:
                adb.serial = ready[0].serial
                if adb.serial != cur:
                    info = device_info(adb)
            return adb, devs, ready, info

        run_async(work, self.on_polled, self.on_poll_fail)

    def on_polled(self, r) -> None:
        self.busy = False
        s = self.state
        if s.paused or s.simulated:
            return
        adb, devs, ready, info = r
        if ready:
            if info is not None:
                s.set_device(adb, info)
            return
        if s.connected:
            s.disconnect_device()
            self.toast("Thiết bị đã ngắt kết nối.", False)
        if not devs:
            self.status("idle", "Chưa phát hiện thiết bị", "Hãy kết nối cáp USB và bật Gỡ lỗi USB (xem lại các bước trước).")
        elif devs[0].state == "unauthorized":
            self.status("warn", "Đang chờ cấp quyền", "Hãy xem màn hình điện thoại và chọn “Cho phép” trong hộp thoại Gỡ lỗi USB.")
        else:
            self.status("warn", f"Thiết bị ở trạng thái “{devs[0].state}”", "Hãy rút cáp và cắm lại.")

    def on_poll_fail(self, msg: str) -> None:
        self.busy = False
        if self.state.connected and not self.state.simulated:
            self.state.disconnect_device()
            self.toast("Thiết bị đã ngắt kết nối.", False)
        self.status("warn", "Không thể đọc thông tin thiết bị", msg)

    def download(self) -> None:
        self.b_dl.setEnabled(False)
        self.bar.show()
        run_async(lambda w: download_platform_tools(lambda f: w.progress.emit(f, "")),
                  self.on_downloaded, self.on_dl_fail, lambda f, _m: self.bar.setValue(int(f * 100)))

    def on_downloaded(self, path: str) -> None:
        self.bar.hide()
        self.b_dl.setEnabled(True)
        self.toast("Đã tải ADB thành công.", True)
        self.render_adb()
        self.retry()

    def on_dl_fail(self, msg: str) -> None:
        self.bar.hide()
        self.b_dl.setEnabled(True)
        self.toast(msg, False)
