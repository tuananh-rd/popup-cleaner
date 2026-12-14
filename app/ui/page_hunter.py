from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QHBoxLayout, QScrollArea, QVBoxLayout, QWidget

from .theme import GREEN, RED
from .widgets import Dot, Pill, Tile, button, card, label, run_async, separator


class HunterPage(QWidget):
    inspect_requested = None  # gán bởi cửa sổ chính: hàm(pkg)

    def __init__(self, state, toast) -> None:
        super().__init__()
        self.setObjectName("page")
        self.state, self.toast = state, toast
        self.watching = False
        self.busy = False
        outer = QVBoxLayout(self)
        outer.setContentsMargins(36, 30, 36, 24)
        outer.setSpacing(14)
        outer.addWidget(label("Giám sát trực tiếp", "title"))
        outer.addWidget(label("Phương pháp xác định ứng dụng gây quảng cáo chính xác nhất: giám sát thiết bị ngay tại thời điểm quảng cáo xuất hiện.", "subtitle", True))

        c, lay = card(QVBoxLayout, (22, 20, 22, 20), 12)
        steps = label("1.  Chọn “Bắt đầu giám sát”.\n2.  Sử dụng điện thoại như bình thường. Khi quảng cáo xuất hiện, chọn “Ghi nhận quảng cáo vừa xuất hiện”.\n"
                      "3.  Phần mềm sẽ xác định ứng dụng vừa hiển thị cửa sổ chồng lên màn hình hoặc tự mở lên lớp trên cùng.", "", True)
        steps.setStyleSheet("line-height:150%;")
        lay.addWidget(steps)
        row = QHBoxLayout()
        row.setSpacing(12)
        self.dot = Dot("#AEAEB2", 10)
        self.status = label("Chưa giám sát", "muted", True)
        row.addWidget(self.dot)
        row.addWidget(self.status, 1)
        self.b_watch = button("Bắt đầu giám sát", "secondary")
        self.b_watch.clicked.connect(self.toggle)
        row.addWidget(self.b_watch)
        lay.addLayout(row)
        self.b_catch = button("Ghi nhận quảng cáo vừa xuất hiện", "primary")
        self.b_catch.setMinimumHeight(46)
        self.b_catch.setStyleSheet("font-size:15px;")
        self.b_catch.setEnabled(False)
        self.b_catch.clicked.connect(self.catch)
        lay.addWidget(self.b_catch)
        outer.addWidget(c)

        outer.addWidget(label("KẾT QUẢ", "section"))
        self.res_card, self.res_lay = card(QVBoxLayout, (8, 8, 8, 8), 0)
        self.res_empty = label("Chưa có kết quả. Hãy bắt đầu giám sát.", "muted", True)
        self.res_empty.setAlignment(Qt.AlignCenter)
        self.res_empty.setContentsMargins(12, 26, 12, 26)
        self.res_lay.addWidget(self.res_empty)
        self.res_rows: list[QWidget] = []
        outer.addWidget(self.res_card)
        self.note = label("Lưu ý: cửa sổ chồng lên màn hình là bằng chứng mạnh nhất. Ứng dụng chỉ “tự xuất hiện” ở lớp trên cùng là bằng chứng yếu hơn, "
                          "vì có thể do chính người dùng vừa mở.", "muted", True)
        outer.addWidget(self.note)
        outer.addStretch()

        self.timer = QTimer(self, interval=1500)
        self.timer.timeout.connect(self.tick)
        state.device_changed.connect(self.on_device)
        self.on_device()

    def on_device(self) -> None:
        if not self.state.connected:
            self.stop()
            self.b_watch.setEnabled(False)
            self.status.setText("Chưa kết nối thiết bị.")
        else:
            self.b_watch.setEnabled(True)
            if not self.watching:
                self.status.setText("Chưa giám sát")

    def toggle(self) -> None:
        self.stop() if self.watching else self.start()

    def start(self) -> None:
        self.watching = True
        self.b_watch.setText("Dừng giám sát")
        self.b_watch.setProperty("role", "gray")
        self.b_watch.style().unpolish(self.b_watch)
        self.b_watch.style().polish(self.b_watch)
        self.b_catch.setEnabled(True)
        self.dot.color = self.dot.color.fromRgb(0x34, 0xC7, 0x59)
        self.dot.update()
        self.status.setText("Đang giám sát…")
        self.timer.start()
        self.tick()

    def stop(self) -> None:
        self.watching = False
        self.timer.stop()
        self.b_watch.setText("Bắt đầu giám sát")
        self.b_watch.setProperty("role", "secondary")
        self.b_watch.style().unpolish(self.b_watch)
        self.b_watch.style().polish(self.b_watch)
        self.b_catch.setEnabled(False)
        self.dot.color = self.dot.color.fromRgb(0xAE, 0xAE, 0xB2)
        self.dot.update()

    def tick(self) -> None:
        h = self.state.hunter
        if self.busy or not h or not self.watching:
            return
        self.busy = True
        run_async(lambda w: h.sample(), self.on_sample, self.on_fail)

    def on_sample(self, r) -> None:
        self.busy = False
        if not self.watching:
            return
        focus, overlays = r
        txt = f"Đang giám sát · ứng dụng đang mở: {focus or 'màn hình khoá hoặc hệ thống'}"
        if overlays:
            txt += f" · cửa sổ chồng lên màn hình: {', '.join(sorted(overlays))}"
        self.status.setText(txt)

    def on_fail(self, msg: str) -> None:
        self.busy = False
        self.status.setText(f"Lỗi khi giám sát: {msg}")

    def catch(self) -> None:
        h = self.state.hunter
        if not h:
            return
        rep = h.report(window=25)
        for w in self.res_rows:
            w.deleteLater()
        self.res_rows.clear()
        self.res_empty.setVisible(not rep)
        if not rep:
            self.res_empty.setText("Chưa phát hiện ứng dụng lạ nào trong 25 giây gần nhất. Hãy thử lại ngay khi quảng cáo đang hiển thị hoặc giám sát lâu hơn. "
                                   "Quảng cáo đến từ thông báo của trình duyệt sẽ không được ghi nhận tại đây.")
            return
        for s in rep:
            row = QWidget()
            rl = QHBoxLayout(row)
            rl.setContentsMargins(12, 10, 12, 10)
            rl.setSpacing(12)
            rl.addWidget(Tile(s.package, 38))
            col = QVBoxLayout()
            col.setSpacing(0)
            n = label(s.package)
            n.setStyleSheet("font-weight:600;")
            col.addWidget(n)
            if s.overlay:
                d = label(f"Hiển thị cửa sổ chồng lên màn hình ({s.overlay} lần) — bằng chứng mạnh", "")
                d.setStyleSheet(f"color:{RED};font-weight:500;")
            else:
                d = label(f"Tự xuất hiện ở lớp trên cùng ({s.focus} lần)", "muted")
            col.addWidget(d)
            rl.addLayout(col, 1)
            b = button("Xem trong kết quả quét", "secondary")
            b.clicked.connect(lambda _=False, p=s.package: self.inspect_requested and self.inspect_requested(p))
            rl.addWidget(b)
            self.res_lay.addWidget(row)
            self.res_rows.append(row)
        if any(s.overlay for s in rep):
            self.toast("Đã ghi nhận ứng dụng hiển thị cửa sổ chồng lên màn hình.", True)
