from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QFileDialog, QFrame, QHBoxLayout, QProgressBar, QScrollArea, QVBoxLayout, QWidget)

from ..adb import Adb, download_platform_tools, find_adb
from ..device import device_info
from .guide import AFTER_HTML, BRAND_NOTE, BRANDS, CONNECT_HTML, TIP_AIRPLANE, USB_HTML, dev_html, safe_mode_html
from .widgets import Dot, PhoneGlyph, Segmented, Tile, button, label, run_async

DOT = {"ok": "#34C759", "warn": "#FF9500", "idle": "#AEAEB2"}


class ConnectPage(QWidget):
    """Màn hình đầu tiên: kết nối thiết bị. Hiển thị toàn cửa sổ cho tới khi kết nối thành công."""

    def __init__(self, state, toast) -> None:
        super().__init__()
        self.setObjectName("page")
        self.state, self.toast = state, toast
        self.busy = False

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
        hb.setContentsMargins(40, 40, 40, 36)
        hb.addStretch(1)
        colw = QWidget()
        colw.setObjectName("page")
        colw.setMinimumWidth(600)
        colw.setMaximumWidth(820)
        hb.addWidget(colw, 100)
        hb.addStretch(1)
        col = QVBoxLayout(colw)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)

        # --- phần đầu: hình minh hoạ, tiêu đề, trạng thái ---------------------------------
        self.glyph = PhoneGlyph(132)
        col.addWidget(self.glyph, 0, Qt.AlignHCenter)
        col.addSpacing(10)
        hero = label("Kết nối điện thoại Android", "hero")
        hero.setAlignment(Qt.AlignCenter)
        col.addWidget(hero)
        col.addSpacing(14)

        row = QHBoxLayout()
        row.setSpacing(9)
        row.addStretch()
        self.dot = Dot(DOT["idle"], 10)
        self.st_title = label("", "h2")
        row.addWidget(self.dot)
        row.addWidget(self.st_title)
        row.addStretch()
        col.addLayout(row)
        col.addSpacing(4)
        self.st_sub = label("", "subtitle", True)
        self.st_sub.setAlignment(Qt.AlignCenter)
        col.addWidget(self.st_sub)
        col.addSpacing(18)
        self.b_main = button("Kiểm tra lại", "primary")
        self.b_main.setMinimumWidth(160)
        self.b_main.clicked.connect(self.retry)
        col.addWidget(self.b_main, 0, Qt.AlignHCenter)
        col.addSpacing(34)

        # --- hướng dẫn từng bước ---------------------------------------------------------
        col.addWidget(label("HƯỚNG DẪN TỪNG BƯỚC", "section"))
        col.addSpacing(6)
        intro = label("Làm lần lượt từ bước 1 đến bước 5. Hãy chọn hãng điện thoại của bạn để xem đúng thao tác.", "muted", True)
        col.addWidget(intro)
        col.addSpacing(10)
        self.brand = Segmented(BRANDS)
        self.brand.changed.connect(self.render_guide)
        col.addWidget(self.brand, 0, Qt.AlignLeft)
        col.addSpacing(6)
        self.brand_note = label("", "caption", True)
        col.addWidget(self.brand_note)
        col.addSpacing(12)
        tip = label(TIP_AIRPLANE, "caption", True)
        col.addWidget(tip)
        col.addSpacing(12)
        self.g_safe = self.g_dev = None
        self.stage(col, 1, "Khởi động vào Chế độ an toàn",
                   "Chế độ an toàn tạm thời tắt mọi ứng dụng bạn đã cài, nên quảng cáo pop-up sẽ không còn xuất hiện. "
                   "Dấu hiệu thành công: góc dưới màn hình có chữ “Chế độ an toàn”.", "g_safe")
        self.stage(col, 2, "Bật Tuỳ chọn nhà phát triển", None, "g_dev")
        self.stage(col, 3, "Bật Gỡ lỗi USB", None, None, USB_HTML)
        self.stage(col, 4, "Kết nối cáp USB và cấp quyền", None, None, CONNECT_HTML)
        self.stage(col, 5, "Quét và gỡ ứng dụng rác", None, None, AFTER_HTML)
        self.render_guide()
        col.addSpacing(14)

        # --- công cụ ADB -----------------------------------------------------------------
        col.addWidget(label("CÔNG CỤ ADB", "section"))
        col.addSpacing(10)
        adb_card = QFrame()
        adb_card.setObjectName("card")
        al = QHBoxLayout(adb_card)
        al.setContentsMargins(20, 14, 20, 14)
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
        col.addWidget(adb_card)
        col.addStretch(1)

        state.device_changed.connect(self.on_state)
        self.timer = QTimer(self, interval=3000)
        self.timer.timeout.connect(self.poll)
        self.timer.start()
        self.status("idle", "Đang tìm thiết bị…", "Hãy kết nối điện thoại bằng cáp USB.")
        self.render_adb()
        QTimer.singleShot(200, self.poll)

    # --- hướng dẫn ------------------------------------------------------------------------
    def stage(self, col, n: int, title: str, sub: str | None, attr: str | None, html: str = "") -> None:
        f = QFrame()
        f.setObjectName("stepcard")
        row = QHBoxLayout(f)
        row.setContentsMargins(18, 16, 18, 18)
        row.setSpacing(16)
        num = Tile(f"step{n}", 32, str(n))
        num.color = QColor("#0071E3")
        row.addWidget(num, 0, Qt.AlignTop)
        v = QVBoxLayout()
        v.setSpacing(6)
        t = label(title)
        t.setStyleSheet("font-weight:600;font-size:16px;")
        v.addWidget(t)
        if sub:
            v.addWidget(label(sub, "muted", True))
        body = label(html, "", True)
        body.setTextFormat(Qt.RichText)
        body.setStyleSheet("line-height:150%;")
        v.addWidget(body)
        row.addLayout(v, 1)
        if attr:
            setattr(self, attr, body)
        col.addWidget(f)
        col.addSpacing(10)

    def render_guide(self, _i: int = 0) -> None:
        b = BRANDS[self.brand.index]
        self.brand_note.setText(BRAND_NOTE[b])
        self.g_safe.setText(safe_mode_html(b))
        self.g_dev.setText(dev_html(b))

    # --- trạng thái -----------------------------------------------------------------------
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
            self.status("warn", "Cần cài đặt ADB", "Chọn “Tải ADB tự động” ở phần Công cụ ADB bên dưới để tiếp tục.")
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
            self.status("idle", "Chưa phát hiện thiết bị", "Hãy kết nối cáp USB và bật Gỡ lỗi USB (xem hướng dẫn bên dưới).")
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
