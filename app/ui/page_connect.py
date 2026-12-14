from __future__ import annotations

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QHBoxLayout, QProgressBar, QScrollArea, QVBoxLayout, QWidget

from ..adb import Adb, AdbError, download_platform_tools, find_adb
from ..device import device_info
from ..mock import MockAdb
from .widgets import Tile, button, card, label, run_async, separator


class ConnectPage(QWidget):
    def __init__(self, state, toast) -> None:
        super().__init__()
        self.setObjectName("page")
        self.state, self.toast = state, toast
        self.busy = False
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        outer.addWidget(sa)
        body = QWidget()
        body.setObjectName("page")
        sa.setWidget(body)
        root = QVBoxLayout(body)
        root.setContentsMargins(36, 30, 36, 30)
        root.setSpacing(16)

        root.addWidget(label("Kết nối thiết bị", "title"))
        root.addWidget(label("Kết nối điện thoại Android bằng cáp USB để bắt đầu. Phần mềm chỉ phát hiện và đề xuất; mọi thao tác xử lý đều do người dùng xác nhận.", "subtitle", True))

        # Thẻ trạng thái
        c, lay = card(QHBoxLayout, (22, 20, 22, 20), 18)
        self.tile = Tile("idle", 60, "☎")
        lay.addWidget(self.tile)
        col = QVBoxLayout()
        col.setSpacing(3)
        self.st_title = label("Chưa kết nối", "h2")
        self.st_sub = label("", "muted", True)
        col.addStretch()
        col.addWidget(self.st_title)
        col.addWidget(self.st_sub)
        col.addStretch()
        lay.addLayout(col, 1)
        self.b_refresh = button("Làm mới", "secondary")
        self.b_refresh.clicked.connect(self.poll)
        self.b_demo = button("Chế độ dùng thử", "plain")
        self.b_demo.clicked.connect(self.use_demo)
        self.b_scan = button("Quét ứng dụng", "primary")
        self.b_scan.clicked.connect(lambda: state.goto.emit(1))
        lay.addWidget(self.b_demo)
        lay.addWidget(self.b_refresh)
        lay.addWidget(self.b_scan)
        root.addWidget(c)

        # Hướng dẫn
        root.addWidget(label("CHUẨN BỊ THIẾT BỊ", "section"))
        c2, l2 = card(QVBoxLayout, (22, 6, 22, 6), 0)
        steps = [("Bật Tuỳ chọn nhà phát triển",
                  "Vào Cài đặt → Giới thiệu điện thoại → nhấn 7 lần vào “Số hiệu bản dựng” (Build number)."),
                 ("Bật Gỡ lỗi USB",
                  "Vào Cài đặt → Tuỳ chọn nhà phát triển → bật “Gỡ lỗi USB” (USB debugging)."),
                 ("Kết nối cáp và cấp quyền",
                  "Trên điện thoại sẽ xuất hiện hộp thoại “Cho phép gỡ lỗi USB?”. Chọn “Luôn cho phép từ máy tính này” rồi nhấn Cho phép.")]
        for i, (t, d) in enumerate(steps, 1):
            row = QHBoxLayout()
            row.setContentsMargins(0, 14, 0, 14)
            row.setSpacing(14)
            n = Tile("n" + str(i), 30, str(i))
            n.color = QColor("#0071E3")
            row.addWidget(n, 0, Qt.AlignTop)
            col = QVBoxLayout()
            col.setSpacing(2)
            col.addWidget(label(t, ""))
            col.itemAt(0).widget().setStyleSheet("font-weight:600;")
            col.addWidget(label(d, "muted", True))
            row.addLayout(col, 1)
            l2.addLayout(row)
            if i < len(steps):
                l2.addWidget(separator())
        root.addWidget(c2)
        root.addWidget(label("Lưu ý: nếu quảng cáo che kín màn hình, hãy khởi động thiết bị ở Chế độ an toàn (nhấn giữ nút nguồn, sau đó nhấn giữ “Tắt nguồn”) để truy cập Cài đặt.", "muted", True))

        # ADB
        root.addWidget(label("CÔNG CỤ ADB", "section"))
        c3, l3 = card(QHBoxLayout, (22, 16, 22, 16), 14)
        col = QVBoxLayout()
        col.setSpacing(2)
        self.adb_title = label("", "")
        self.adb_title.setStyleSheet("font-weight:600;")
        self.adb_sub = label("", "mono", True)
        col.addWidget(self.adb_title)
        col.addWidget(self.adb_sub)
        l3.addLayout(col, 1)
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setFixedWidth(140)
        self.bar.hide()
        self.b_dl = button("Tải ADB tự động", "secondary")
        self.b_dl.clicked.connect(self.download)
        l3.addWidget(self.bar)
        l3.addWidget(self.b_dl)
        root.addWidget(c3)
        root.addStretch()

        state.device_changed.connect(self.render)
        self.timer = QTimer(self, interval=3000)
        self.timer.timeout.connect(self.poll)
        self.timer.start()
        self.render()
        QTimer.singleShot(200, self.poll)

    # --- ADB ----------------------------------------------------------------------
    def adb_path(self) -> str | None:
        return find_adb(self.state.config.adb_path)

    def render(self) -> None:
        s = self.state
        path = self.adb_path()
        if s.demo:
            self.adb_title.setText("Chế độ dùng thử")
            self.adb_sub.setText("Đang sử dụng thiết bị mô phỏng. Không có dữ liệu nào trên thiết bị thật bị thay đổi.")
            self.b_dl.hide()
        else:
            self.adb_title.setText("ADB đã sẵn sàng" if path else "Chưa có ADB")
            self.adb_sub.setText(path or "ADB là công cụ chính thức của Google dùng để giao tiếp với thiết bị Android. Chọn “Tải ADB tự động” (khoảng 7 MB).")
            self.b_dl.setVisible(not path)
        self.b_scan.setVisible(s.connected)
        self.b_demo.setVisible(not s.connected)
        if s.connected:
            i = s.info
            model = i.get("model", "")
            brand = i.get("brand", "")
            name = model if model.lower().startswith(brand.lower()) else f"{brand} {model}"
            self.status("ok", name.strip() or "Điện thoại",
                        f"Android {i.get('android', '?')} · đã kết nối" + (" (mô phỏng)" if s.demo else ""))
        elif not path:
            self.status("idle", "Chưa kết nối", "Cần cài đặt ADB trước. Xem mục “Công cụ ADB” bên dưới.")

    def status(self, kind: str, title: str, sub: str) -> None:
        col = {"ok": "#34C759", "warn": "#FF9500", "idle": "#AEAEB2"}[kind]
        self.tile.color = QColor(col)
        self.tile.text = {"ok": "✓", "warn": "!", "idle": "☎"}[kind]
        self.tile.update()
        self.st_title.setText(title)
        self.st_sub.setText(sub)

    def poll(self) -> None:
        if self.busy or self.state.demo:
            return
        path = self.adb_path()
        if not path:
            self.render()
            return
        self.busy = True
        cur = getattr(self.state.adb, "serial", None)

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
        adb, devs, ready, info = r
        if ready:
            if info is not None:
                self.state.set_device(adb, info)
            elif not self.state.connected:
                self.state.set_device(adb, self.state.info or {})
            return
        if self.state.connected:
            self.state.disconnect_device()
        if not devs:
            self.status("idle", "Chưa phát hiện thiết bị", "Hãy kết nối cáp USB và bật Gỡ lỗi USB (xem hướng dẫn bên dưới).")
        elif devs[0].state == "unauthorized":
            self.status("warn", "Đang chờ cấp quyền", "Hãy xem màn hình điện thoại và chọn “Cho phép” trong hộp thoại Gỡ lỗi USB.")
        else:
            self.status("warn", f"Thiết bị ở trạng thái “{devs[0].state}”", "Hãy rút cáp và cắm lại.")

    def on_poll_fail(self, msg: str) -> None:
        self.busy = False
        self.status("warn", "Không thể đọc thông tin thiết bị", msg)

    def use_demo(self) -> None:
        m = MockAdb()
        self.state.set_device(m, device_info(m), demo=True)
        self.toast("Đang dùng thiết bị mô phỏng, có sẵn một số ứng dụng quảng cáo giả lập để thử nghiệm.", True)

    def download(self) -> None:
        self.b_dl.setEnabled(False)
        self.bar.show()
        run_async(lambda w: download_platform_tools(lambda f: w.progress.emit(f, "")),
                  self.on_downloaded, self.on_dl_fail, lambda f, _m: self.bar.setValue(int(f * 100)))

    def on_downloaded(self, path: str) -> None:
        self.bar.hide()
        self.b_dl.setEnabled(True)
        self.toast("Đã tải ADB thành công.", True)
        self.render()
        self.poll()

    def on_dl_fail(self, msg: str) -> None:
        self.bar.hide()
        self.b_dl.setEnabled(True)
        self.toast(msg, False)
