from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                               QProgressBar, QScrollArea, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget)

from .. import ai
from ..scanner import AppInfo, rescan_one, scan
from ..scoring import LEVELS, LEVELS_SHORT
from .guide import SAFE_BANNER
from .theme import GREEN, LEVEL_COLOR, ORANGE, RED, SUB, TEXT
from .widgets import (Dialog, Dot, Pill, Segmented, Tile, button, card, label, run_async, separator)

KIND_COLOR = {"evidence": RED, "warn": ORANGE, "info": "#AEAEB2"}


class RatioBar(QWidget):
    """Thanh tỉ lệ mức rủi ro (cao / trung bình / thấp)."""
    def __init__(self) -> None:
        super().__init__()
        self.setFixedHeight(8)
        self.counts: dict[str, int] | None = None

    def set_counts(self, counts) -> None:
        self.counts = counts
        self.update()

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        clip = QPainterPath()
        clip.addRoundedRect(r, 4, 4)
        p.setClipPath(clip)
        p.fillRect(r, QColor("#E3E3E8"))
        total = sum(self.counts.values()) if self.counts else 0
        if not total:
            return
        x = 0.0
        for key, color in (("high", RED), ("medium", ORANGE), ("low", GREEN)):
            w = r.width() * self.counts.get(key, 0) / total
            if w:
                p.fillRect(QRectF(x, 0, w, r.height()), QColor(color))
            x += w


class SummaryCard(QFrame):
    """Một thẻ duy nhất tổng hợp kết quả phân tích."""
    ITEMS = (("high", "Rủi ro cao", RED), ("medium", "Rủi ro trung bình", ORANGE), ("low", "Rủi ro thấp", GREEN))

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("card")
        v = QVBoxLayout(self)
        v.setContentsMargins(22, 16, 22, 18)
        v.setSpacing(12)
        top = QHBoxLayout()
        top.addWidget(label("KẾT QUẢ PHÂN TÍCH", "section"))
        top.addStretch()
        self.total = label("", "muted")
        top.addWidget(self.total)
        v.addLayout(top)
        row = QHBoxLayout()
        row.setSpacing(0)
        self.num: dict[str, QLabel] = {}
        for i, (key, text, color) in enumerate(self.ITEMS):
            if i:
                sep = QFrame()
                sep.setObjectName("vsep")
                sep.setFixedSize(1, 40)
                row.addSpacing(22)
                row.addWidget(sep)
                row.addSpacing(22)
            col = QVBoxLayout()
            col.setSpacing(0)
            n = label("–")
            n.setStyleSheet(f"font-size:28px;font-weight:700;color:{color};")
            col.addWidget(n)
            col.addWidget(label(text, "muted"))
            row.addLayout(col, 1)
            self.num[key] = n
        v.addLayout(row)
        self.bar = RatioBar()
        v.addWidget(self.bar)

    def set_counts(self, counts: dict[str, int] | None) -> None:
        for key, lbl in self.num.items():
            lbl.setText(str(counts[key]) if counts else "–")
        self.total.setText(f"Tổng cộng {sum(counts.values())} ứng dụng" if counts else "Chưa có dữ liệu")
        self.bar.set_counts(counts)



class AppRow(QWidget):
    def __init__(self, app: AppInfo) -> None:
        super().__init__()
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 8, 12, 8)
        lay.setSpacing(12)
        lay.addWidget(Tile(app.package, 38, app.name[:1]))
        col = QVBoxLayout()
        col.setSpacing(0)
        extra = []
        if app.days_since_install is not None:
            extra.append(app.install_ago)
        if app.disabled:
            extra.append("đã vô hiệu hoá")
        n = label(f"<b>{app.name}</b>" + (f"<span style='color:{SUB};font-size:11px;'>&nbsp;·&nbsp;{' · '.join(extra)}</span>" if extra else ""))
        n.setTextFormat(Qt.RichText)
        n.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        col.addWidget(n)
        pk = label(app.package, "mono")
        pk.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        col.addWidget(pk)
        lay.addLayout(col, 1)
        pill = Pill(LEVELS_SHORT[app.level], app.level)
        pill.setMinimumWidth(88)
        lay.addWidget(pill)


class ScanPage(QWidget):
    def __init__(self, state, toast) -> None:
        super().__init__()
        self.setObjectName("page")
        self.state, self.toast = state, toast
        self.scanning = False
        self.current: AppInfo | None = None
        self.ai_ok = False
        self.pending_focus: str | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(40, 34, 40, 28)
        root.setSpacing(16)

        head = QHBoxLayout()
        col = QVBoxLayout()
        col.setSpacing(5)
        col.addWidget(label("Quét ứng dụng", "title"))
        col.addWidget(label("Phân tích các ứng dụng đã cài đặt để nhận diện dấu hiệu gây quảng cáo pop-up. Mọi quyết định xử lý do người dùng thực hiện.", "subtitle", True))
        head.addLayout(col, 1)
        self.b_scan = button("Bắt đầu quét", "primary")
        self.b_scan.setMinimumWidth(110)
        self.b_scan.clicked.connect(self.start_scan)
        head.addWidget(self.b_scan, 0, Qt.AlignTop)
        root.addLayout(head)

        self.safe_banner = QFrame()
        self.safe_banner.setObjectName("tipcard")
        bl = QVBoxLayout(self.safe_banner)
        bl.setContentsMargins(16, 12, 16, 12)
        bl.addWidget(label(SAFE_BANNER, "", True))
        self.safe_banner.hide()
        root.addWidget(self.safe_banner)

        self.prog_wrap = QWidget()
        pl = QVBoxLayout(self.prog_wrap)
        pl.setContentsMargins(0, 0, 0, 0)
        pl.setSpacing(4)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.prog_lbl = label("", "muted")
        pl.addWidget(self.bar)
        pl.addWidget(self.prog_lbl)
        self.prog_wrap.hide()
        root.addWidget(self.prog_wrap)

        # tổng hợp kết quả (một thẻ duy nhất)
        self.summary = SummaryCard()
        self.stat_lbl = self.summary.num
        root.addWidget(self.summary)

        # bộ lọc
        fr = QHBoxLayout()
        self.seg = Segmented(["Cần xem xét", "Cài gần đây (14 ngày)", "Tất cả"])
        self.seg.changed.connect(lambda _: self.populate())
        fr.addWidget(self.seg)
        fr.addStretch()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Tìm theo tên hoặc tên gói")
        self.search.setFixedWidth(240)
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(lambda _: self.populate())
        fr.addWidget(self.search)
        root.addLayout(fr)

        # thân: danh sách | chi tiết
        body = QHBoxLayout()
        body.setSpacing(14)
        left, ll = card(QVBoxLayout, (6, 6, 6, 6), 0)
        self.stack_l = QStackedWidget()
        self.listw = QListWidget()
        self.listw.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.listw.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.listw.currentItemChanged.connect(self.on_select)
        self.stack_l.addWidget(self.listw)
        self.empty_l = QWidget()
        el = QVBoxLayout(self.empty_l)
        el.setAlignment(Qt.AlignCenter)
        self.empty_title = label("", "h2")
        self.empty_title.setAlignment(Qt.AlignCenter)
        self.empty_sub = label("", "muted", True)
        self.empty_sub.setAlignment(Qt.AlignCenter)
        self.empty_btn = button("", "primary")
        self._empty_fn = None
        self.empty_btn.clicked.connect(lambda: self._empty_fn and self._empty_fn())
        el.addWidget(self.empty_title)
        el.addWidget(self.empty_sub)
        el.addSpacing(6)
        el.addWidget(self.empty_btn, 0, Qt.AlignHCenter)
        self.stack_l.addWidget(self.empty_l)
        ll.addWidget(self.stack_l)
        body.addWidget(left, 6)

        right, rl = card(QVBoxLayout, (0, 0, 0, 0), 0)
        self.stack_r = QStackedWidget()
        ph = QWidget()
        pl2 = QVBoxLayout(ph)
        pl2.setAlignment(Qt.AlignCenter)
        t = label("Chọn một ứng dụng để xem chi tiết đánh giá", "muted")
        t.setAlignment(Qt.AlignCenter)
        pl2.addWidget(t)
        self.stack_r.addWidget(ph)
        self.stack_r.addWidget(self.build_detail())
        rl.addWidget(self.stack_r)
        body.addWidget(right, 5)
        root.addLayout(body, 1)

        state.apps_changed.connect(self.on_apps_changed)
        state.device_changed.connect(self.on_apps_changed)
        self.on_apps_changed()

    # --- chi tiết -----------------------------------------------------------------
    def build_detail(self) -> QWidget:
        wrap = QWidget()
        wl = QVBoxLayout(wrap)
        wl.setContentsMargins(0, 0, 0, 0)
        wl.setSpacing(0)
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setFrameShape(QFrame.NoFrame)
        wl.addWidget(sa, 1)
        inner = QWidget()
        sa.setWidget(inner)
        v = QVBoxLayout(inner)
        v.setContentsMargins(22, 20, 22, 20)
        v.setSpacing(12)

        h = QHBoxLayout()
        h.setSpacing(14)
        self.d_tile = Tile("x", 54)
        h.addWidget(self.d_tile)
        c = QVBoxLayout()
        c.setSpacing(1)
        self.d_name = label("", "h2")
        self.d_pkg = label("", "mono")
        self.d_pkg.setTextInteractionFlags(Qt.TextSelectableByMouse)
        c.addWidget(self.d_name)
        c.addWidget(self.d_pkg)
        h.addLayout(c, 1)
        r = QVBoxLayout()
        r.setSpacing(2)
        self.d_pill = Pill("", "low")
        self.d_score = label("", "mono")
        self.d_score.setAlignment(Qt.AlignRight)
        r.addWidget(self.d_pill, 0, Qt.AlignRight)
        r.addWidget(self.d_score)
        h.addLayout(r)
        v.addLayout(h)

        self.reasons_open = False
        v.addWidget(label("CĂN CỨ ĐÁNH GIÁ", "section"))
        self.d_reasons = QVBoxLayout()
        self.d_reasons.setSpacing(8)
        v.addLayout(self.d_reasons)
        self.b_more = button("", "plain")
        self.b_more.setStyleSheet("padding:2px 0;text-align:left;")
        self.b_more.clicked.connect(self.toggle_reasons)
        v.addWidget(self.b_more, 0, Qt.AlignLeft)

        v.addSpacing(4)
        v.addWidget(label("THÔNG TIN ỨNG DỤNG", "section"))
        grid = QGridLayout()
        grid.setHorizontalSpacing(24)
        grid.setVerticalSpacing(12)
        self.d_info = {}
        for i, k in enumerate(("Nguồn cài đặt", "Thời gian cài đặt", "Cập nhật gần nhất", "Phiên bản", "Số quyền yêu cầu")):
            cell = QVBoxLayout()
            cell.setSpacing(1)
            cell.addWidget(label(k, "caption"))
            val = label("", "", True)
            val.setStyleSheet("font-weight:500;")
            val.setTextInteractionFlags(Qt.TextSelectableByMouse)
            cell.addWidget(val)
            grid.addLayout(cell, i // 2, i % 2)
            self.d_info[k] = val
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        v.addLayout(grid)

        v.addSpacing(4)
        v.addWidget(label("HOẠT ĐỘNG GẦN ĐÂY", "section"))
        tiles = QHBoxLayout()
        tiles.setSpacing(10)
        self.d_tiles = {}
        for key, cap in (("bg", "Tự mở giao diện"), ("notif", "Thông báo đang hiển thị"),
                         ("alarm", "Đánh thức thiết bị"), ("svc", "Dịch vụ chạy nền")):
            f = QFrame()
            f.setObjectName("actile")
            fl = QVBoxLayout(f)
            fl.setContentsMargins(10, 12, 10, 12)
            fl.setSpacing(2)
            num = label("–")
            num.setAlignment(Qt.AlignCenter)
            c = label(cap, "caption", True)
            c.setAlignment(Qt.AlignCenter)
            fl.addWidget(num)
            fl.addWidget(c)
            tiles.addWidget(f, 1)
            self.d_tiles[key] = (f, num)
        v.addLayout(tiles)
        self.d_act_note = label("Dữ liệu được đọc từ nhật ký hệ thống của thiết bị nên chỉ phản ánh khoảng thời gian gần đây.", "caption", True)
        v.addWidget(self.d_act_note)

        self.ai_box = QFrame()
        self.ai_box.setObjectName("aibox")
        al = QVBoxLayout(self.ai_box)
        al.setContentsMargins(14, 12, 14, 12)
        al.setSpacing(4)
        t = label("PHÂN TÍCH CỦA AI (CHỈ MANG TÍNH THAM KHẢO)", "section")
        self.ai_text = label("", "", True)
        self.ai_text.setTextInteractionFlags(Qt.TextSelectableByMouse)
        al.addWidget(t)
        al.addWidget(self.ai_text)
        self.ai_box.hide()
        v.addWidget(self.ai_box)

        self.d_note = QFrame()
        self.d_note.setObjectName("note")
        nl = QVBoxLayout(self.d_note)
        nl.setContentsMargins(14, 10, 14, 10)
        self.d_note_lbl = label("", "muted", True)
        nl.addWidget(self.d_note_lbl)
        v.addWidget(self.d_note)
        v.addStretch()

        wl.addWidget(separator())
        foot = QWidget()
        v = QVBoxLayout(foot)
        v.setContentsMargins(22, 14, 22, 16)
        v.setSpacing(8)
        wl.addWidget(foot)
        self.b_overlay = button("Thu hồi quyền hiển thị", "secondary")
        self.b_acc = button("Tắt Hỗ trợ tiếp cận", "secondary")
        self.b_disable = button("Vô hiệu hoá", "secondary")
        self.b_remove = button("Gỡ cài đặt…", "danger")
        self.b_ai = button("Phân tích bằng AI", "gray")
        self.b_trust = button("Đánh dấu tin cậy", "gray")
        for b in (self.b_overlay, self.b_acc, self.b_disable):
            b.setToolTip("Thao tác nhẹ, có thể hoàn tác trong Nhật ký thao tác")
        r1 = QHBoxLayout(); r1.setSpacing(8)
        for b in (self.b_overlay, self.b_acc, self.b_disable):
            r1.addWidget(b)
        r1.addStretch()
        r2 = QHBoxLayout(); r2.setSpacing(8)
        for b in (self.b_remove, self.b_ai, self.b_trust):
            r2.addWidget(b)
        r2.addStretch()
        v.addLayout(r1)
        v.addLayout(r2)

        self.b_overlay.setToolTip("Thu hồi quyền hiển thị trên các ứng dụng khác")
        self.b_overlay.clicked.connect(lambda: self.act("Thu hồi quyền hiển thị", lambda a: a.revoke_overlay(self.current.package)))
        self.b_acc.clicked.connect(lambda: self.act("Tắt Hỗ trợ tiếp cận", lambda a: a.stop_accessibility(self.current.package)))
        self.b_disable.clicked.connect(self.on_disable)
        self.b_remove.clicked.connect(self.on_remove)
        self.b_ai.clicked.connect(self.on_ai)
        self.b_trust.clicked.connect(self.on_trust)
        return wrap

    def show_app(self, a: AppInfo | None) -> None:
        self.current = a
        if a is None:
            self.stack_r.setCurrentIndex(0)
            return
        self.stack_r.setCurrentIndex(1)
        self.d_tile.set(a.package, a.name[:1])
        self.d_name.setText(a.name)
        self.d_pkg.setText(a.package)
        self.d_pill.set(LEVELS[a.level], a.level)
        self.d_score.setText(f"Điểm rủi ro {a.score}/100")
        self.reasons_open = False
        self.render_reasons()
        inst = a.installer
        names = {"com.android.vending": "Google Play", "com.google.android.packageinstaller": "Tệp APK (cài đặt thủ công)",
                 "com.android.packageinstaller": "Tệp APK (cài đặt thủ công)", "com.sec.android.app.samsungapps": "Samsung Galaxy Store"}
        self.d_info["Nguồn cài đặt"].setText(names.get(inst, inst or "Không xác định (có thể cài từ tệp hoặc ADB)"))
        self.d_info["Thời gian cài đặt"].setText(a.install_text)
        self.d_info["Cập nhật gần nhất"].setText(a.update_text if a.last_update != a.first_install else "Chưa có bản cập nhật")
        self.d_info["Phiên bản"].setText(a.version or "Không xác định")
        self.show_activity(a)
        self.d_info["Số quyền yêu cầu"].setText(str(len(a.permissions)))
        self.ai_box.hide()
        prot = a.assessment.protected
        note = ""
        if prot:
            note = "Đây là thành phần hệ thống nên các thao tác bị khoá để tránh gây lỗi cho thiết bị."
        elif a.device_admin:
            note = "Ứng dụng này là quản trị viên thiết bị nên khó gỡ cài đặt. Phần mềm sẽ thử thu hồi quyền này; nếu thiết bị từ chối, vui lòng tắt thủ công tại Cài đặt → Bảo mật."
        elif a.level == "low" and not a.signals:
            note = "Không phát hiện dấu hiệu bất thường. Nếu vẫn nghi ngờ, hãy dùng tính năng Giám sát trực tiếp để xác minh."
        else:
            note = "Khuyến nghị: thu hồi quyền hoặc vô hiệu hoá trước. Nếu quảng cáo không còn xuất hiện, có thể gỡ cài đặt hoàn toàn; thao tác này có thể khôi phục trong Nhật ký thao tác."
        self.d_note_lbl.setText(note)
        self.b_overlay.setVisible(a.has_overlay)
        self.b_acc.setVisible(a.accessibility)
        self.b_disable.setText("Kích hoạt lại" if a.disabled else "Vô hiệu hoá")
        trusted = a.package in self.state.config.whitelist
        self.b_trust.setText("Bỏ đánh dấu tin cậy" if trusted else "Đánh dấu tin cậy")
        for b in (self.b_overlay, self.b_acc, self.b_disable, self.b_remove):
            b.setEnabled(not prot)

    REASONS_SHOWN = 4

    def render_reasons(self) -> None:
        a = self.current
        while self.d_reasons.count():
            w = self.d_reasons.takeAt(0).widget()
            if w:
                w.deleteLater()
        sigs = list(a.signals) if a else []
        shown = sigs if (self.reasons_open or len(sigs) <= self.REASONS_SHOWN) else sigs[:self.REASONS_SHOWN]
        for sg in shown:
            row = QWidget()
            rl = QHBoxLayout(row)
            rl.setContentsMargins(0, 0, 0, 0)
            rl.setSpacing(10)
            dot = Dot(KIND_COLOR[sg.kind])
            dot.setContentsMargins(0, 7, 0, 0)
            rl.addWidget(dot, 0, Qt.AlignTop)
            txt = label(sg.text, "", True)
            if sg.kind == "evidence":
                txt.setStyleSheet(f"font-weight:600;color:{RED};")
            rl.addWidget(txt, 1)
            self.d_reasons.addWidget(row)
        if not sigs:
            self.d_reasons.addWidget(label("Không phát hiện dấu hiệu bất thường.", "muted"))
        extra = len(sigs) - self.REASONS_SHOWN
        self.b_more.setVisible(extra > 0)
        self.b_more.setText("Thu gọn" if self.reasons_open else f"Xem thêm {extra} dấu hiệu")

    def toggle_reasons(self) -> None:
        self.reasons_open = not self.reasons_open
        self.render_reasons()

    def show_activity(self, a: AppInfo) -> None:
        def put(key: str, val, bad: bool) -> None:
            frame, num = self.d_tiles[key]
            if val is None:
                num.setText("–")
                num.setStyleSheet(f"font-size:24px;font-weight:700;color:{SUB};")
                frame.setToolTip("Không thể đọc dữ liệu từ thiết bị")
            else:
                num.setText(str(val))
                num.setStyleSheet(f"font-size:24px;font-weight:700;color:{ORANGE if bad else TEXT};")
                frame.setToolTip("")
        put("bg", a.bg_starts, (a.bg_starts or 0) >= 3)
        put("notif", a.notif_count, (a.notif_count or 0) >= 3)
        put("alarm", a.alarm_wakeups, (a.alarm_wakeups or 0) >= 30)
        put("svc", a.services, False)

    # --- danh sách ----------------------------------------------------------------
    def attention(self, a: AppInfo) -> bool:
        return a.level in ("high", "medium")

    def populate(self, keep: str | None = None) -> None:
        keep = keep or (self.current.package if self.current else None)
        s = self.state
        apps = s.apps
        self.summary.set_counts({k: sum(1 for a in apps if a.level == k) for k in ("high", "medium", "low")} if s.scanned else None)
        q = self.search.text().strip().lower()
        def in_tab(a: AppInfo) -> bool:
            if self.seg.index == 0:
                return self.attention(a)
            if self.seg.index == 1:
                return a.days_since_install is not None and a.days_since_install <= 14
            return True
        shown = [a for a in apps if in_tab(a) and (not q or q in a.package.lower() or q in a.name.lower())]
        if self.seg.index == 1:
            shown.sort(key=lambda a: (a.days_since_install, -a.score))
        self.listw.blockSignals(True)
        self.listw.clear()
        sel_row = -1
        for i, a in enumerate(shown):
            it = QListWidgetItem()
            it.setData(Qt.UserRole, a.package)
            it.setToolTip(f"Thời gian cài đặt: {a.install_text}")
            row = AppRow(a)
            it.setSizeHint(row.sizeHint().expandedTo(row.minimumSizeHint()))
            self.listw.addItem(it)
            self.listw.setItemWidget(it, row)
            if a.package == keep:
                sel_row = i
        self.listw.blockSignals(False)
        if not s.connected:
            self.empty("Thiết bị đã ngắt kết nối", "Hãy kết nối lại thiết bị để tiếp tục.", None, None)
        elif not s.scanned and not self.scanning:
            self.empty("Sẵn sàng quét", "Phần mềm sẽ kiểm tra từng ứng dụng đã cài đặt và đánh giá mức độ rủi ro. Quá trình quét không làm thay đổi dữ liệu trên thiết bị.", "Bắt đầu quét", self.start_scan)
        elif not shown and s.scanned:
            if self.seg.index == 1 and not q:
                self.empty("Không có ứng dụng cài đặt gần đây", "Không có ứng dụng nào được cài đặt trong 14 ngày qua.", "Xem tất cả", lambda: self.seg.select(2))
            elif self.seg.index == 0 and not q:
                self.empty("Không phát hiện ứng dụng rủi ro", "Nếu quảng cáo vẫn xuất hiện, hãy dùng Giám sát trực tiếp hoặc xem mục “Tất cả”. Quảng cáo cũng có thể đến từ thông báo của trình duyệt.", "Xem tất cả", lambda: self.seg.select(2))
            else:
                self.empty("Không có kết quả phù hợp", "Hãy thử từ khoá khác.", None, None)
        else:
            self.stack_l.setCurrentIndex(0)
            if sel_row >= 0:
                self.listw.setCurrentRow(sel_row)
            else:
                self.show_app(None)
            return
        self.show_app(None)

    def empty(self, title, sub, btn, fn) -> None:
        self.empty_title.setText(title)
        self.empty_sub.setText(sub)
        self._empty_fn = fn
        self.empty_btn.setVisible(bool(btn))
        if btn:
            self.empty_btn.setText(btn)
        self.stack_l.setCurrentIndex(1)

    def on_select(self, item, _prev=None) -> None:
        if not item:
            return
        pkg = item.data(Qt.UserRole)
        self.show_app(next((a for a in self.state.apps if a.package == pkg), None))

    def on_apps_changed(self) -> None:
        self.b_scan.setEnabled(self.state.connected and not self.scanning)
        self.safe_banner.setVisible(bool(self.state.connected and (self.state.info or {}).get("safe_mode") == "1"))
        self.populate()
        if self.pending_focus:
            self.focus_package(self.pending_focus)

    def focus_package(self, pkg: str) -> None:
        if not self.state.scanned:
            self.pending_focus = pkg
            if self.state.connected and not self.scanning:
                self.start_scan()
            return
        self.pending_focus = None
        self.seg.select(0 if any(a.package == pkg and self.attention(a) for a in self.state.apps) else 2, emit=False)
        self.search.clear()
        self.populate(keep=pkg)
        self.listw.setFocus()

    # --- quét ---------------------------------------------------------------------
    def start_scan(self) -> None:
        s = self.state
        if not s.connected or self.scanning:
            return
        self.scanning = True
        self.b_scan.setEnabled(False)
        self.b_scan.setText("Đang quét…")
        self.prog_wrap.show()
        self.bar.setValue(0)
        hits = s.hunter.hits() if s.hunter else None
        wl = list(s.config.whitelist)
        adb = s.adb
        self.worker = run_async(
            lambda w: scan(adb, wl, hits, lambda f, m: w.progress.emit(f, m), lambda: w.cancelled),
            self.on_scanned, self.on_scan_fail,
            lambda f, m: (self.bar.setValue(int(f * 1000)), self.prog_lbl.setText(m)))
        self.empty("Đang quét…", "Quá trình này có thể mất từ vài chục giây đến vài phút, tuỳ số lượng ứng dụng.", None, None)

    def end_scan(self) -> None:
        self.scanning = False
        self.b_scan.setText("Quét lại")
        self.b_scan.setEnabled(self.state.connected)
        self.prog_wrap.hide()

    def on_scanned(self, apps) -> None:
        self.end_scan()
        self.state.apps, self.state.scanned = apps, True
        n = sum(1 for a in apps if a.level in ("high", "medium"))
        self.toast(f"Đã quét {len(apps)} ứng dụng: {n} ứng dụng cần xem xét." if n else f"Đã quét {len(apps)} ứng dụng, chưa phát hiện dấu hiệu bất thường.", True)
        self.state.apps_changed.emit()

    def on_scan_fail(self, msg: str) -> None:
        self.end_scan()
        self.populate()
        self.toast(f"Quét không thành công: {msg}", False)

    # --- thao tác -----------------------------------------------------------------
    def act(self, name: str, fn) -> None:
        a = self.current
        if not a or not self.state.actions:
            return
        pkg, actions, adb = a.package, self.state.actions, self.state.adb
        wl, hunter = list(self.state.config.whitelist), (self.state.hunter.hits() if self.state.hunter else None)
        for b in (self.b_overlay, self.b_acc, self.b_disable, self.b_remove):
            b.setEnabled(False)

        def work(_w):
            res = fn(actions)
            return res, rescan_one(adb, pkg, wl, hunter)

        run_async(work, lambda r: self.after_action(pkg, *r), lambda m: (self.toast(m, False), self.show_app(self.current)))

    def after_action(self, pkg: str, res, info) -> None:
        self.toast(res.message, res.ok)
        apps = [x for x in self.state.apps if x.package != pkg]
        if info:
            apps.append(info)
        apps.sort(key=lambda x: (-x.score, x.package))
        self.state.apps = apps
        self.state.log_changed.emit()
        self.state.apps_changed.emit()
        if info is None:
            self.show_app(None)

    def on_disable(self) -> None:
        a = self.current
        if not a:
            return
        if a.disabled:
            self.act("Kích hoạt lại", lambda ac: ac.enable(a.package))
        elif Dialog.ask(self, f"Vô hiệu hoá “{a.name}”?",
                        "Ứng dụng sẽ ngừng hoạt động và không thể hiển thị quảng cáo, nhưng vẫn được giữ lại trên thiết bị. Có thể kích hoạt lại bất cứ lúc nào.",
                        "Vô hiệu hoá"):
            self.act("Vô hiệu hoá", lambda ac: ac.disable(a.package))

    def on_remove(self) -> None:
        a = self.current
        if not a:
            return
        extra = " Tệp APK sẽ được sao lưu trước khi gỡ." if self.state.config.backup_apk else ""
        if Dialog.ask(self, f"Gỡ cài đặt “{a.name}”?",
                      f"Tên gói: {a.package}\nỨng dụng sẽ bị gỡ khỏi thiết bị này.{extra} Có thể khôi phục trong Nhật ký thao tác.",
                      "Gỡ cài đặt", "dangerfill", icon_color=RED):
            self.act("Gỡ cài đặt", lambda ac: ac.uninstall(a.package, self.state.config.backup_apk))

    def on_trust(self) -> None:
        a = self.current
        if not a:
            return
        wl = self.state.config.whitelist
        (wl.remove if a.package in wl else wl.append)(a.package)
        self.state.config.save()
        self.state.reassess()
        self.toast("Đã cập nhật danh sách tin cậy.", True)

    def on_ai(self) -> None:
        a = self.current
        cfg = self.state.config
        if not a:
            return
        if not cfg.ai_key:
            self.toast("Chưa cấu hình khoá API. Vui lòng thêm trong Cài đặt (không bắt buộc).", False)
            self.state.goto.emit(3)   # Cài đặt
            return
        if not self.ai_ok:
            if not Dialog.ask(self, "Gửi thông tin tới dịch vụ AI?",
                              "Chỉ gửi: tên gói, danh sách quyền, nguồn cài đặt, thời gian cài đặt và các dấu hiệu kỹ thuật nêu trên.\n"
                              "Không gửi danh bạ, hình ảnh, tin nhắn hay thông tin cá nhân.", "Đồng ý và phân tích"):
                return
            self.ai_ok = True
        self.b_ai.setEnabled(False)
        self.b_ai.setText("Đang phân tích…")
        run_async(lambda w: ai.explain(a, cfg.ai_key, cfg.ai_model), self.on_ai_done, self.on_ai_fail)

    def on_ai_done(self, text: str) -> None:
        self.b_ai.setEnabled(True)
        self.b_ai.setText("Phân tích bằng AI")
        self.ai_text.setText(text)
        self.ai_box.show()

    def on_ai_fail(self, msg: str) -> None:
        self.b_ai.setEnabled(True)
        self.b_ai.setText("Phân tích bằng AI")
        self.toast(msg, False)
