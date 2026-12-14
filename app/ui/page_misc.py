from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QFileDialog, QHBoxLayout, QHeaderView, QLineEdit, QScrollArea,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from .widgets import Pill, button, card, label, run_async, separator

ACTION_NAMES = {"revoke_overlay": "Thu hồi quyền hiển thị", "allow_overlay": "Cấp lại quyền hiển thị",
                "stop_accessibility": "Tắt Hỗ trợ tiếp cận", "disable": "Vô hiệu hoá", "enable": "Kích hoạt lại",
                "uninstall": "Gỡ cài đặt", "restore": "Khôi phục"}
UNDO = {"revoke_overlay": ("Cấp lại quyền", "allow_overlay"), "disable": ("Kích hoạt lại", "enable"),
        "uninstall": ("Khôi phục", "restore")}


class LogPage(QWidget):
    def __init__(self, state, toast) -> None:
        super().__init__()
        self.setObjectName("page")
        self.state, self.toast = state, toast
        root = QVBoxLayout(self)
        root.setContentsMargins(40, 34, 40, 28)
        root.setSpacing(14)
        root.addWidget(label("Nhật ký thao tác", "title"))
        root.addWidget(label("Lịch sử các thao tác đã thực hiện trên thiết bị. Có thể hoàn tác khi cần thiết.", "subtitle"))
        c, lay = card(QVBoxLayout, (10, 10, 10, 10), 0)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["THỜI GIAN", "THAO TÁC", "ỨNG DỤNG", "KẾT QUẢ", ""])
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.NoSelection)
        self.table.setShowGrid(False)
        h = self.table.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(2, QHeaderView.Stretch)
        h.setSectionResizeMode(3, QHeaderView.Fixed)
        h.setSectionResizeMode(4, QHeaderView.Fixed)
        self.table.setColumnWidth(3, 130)
        self.table.setColumnWidth(4, 140)
        h.setStretchLastSection(False)
        h.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.empty = label("Chưa có thao tác nào được ghi nhận.", "muted")
        self.empty.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.table)
        lay.addWidget(self.empty)
        root.addWidget(c, 1)
        state.log_changed.connect(self.refresh)
        self.refresh()

    def refresh(self) -> None:
        items = list(reversed(self.state.log.entries()))[:200]
        self.table.setRowCount(len(items))
        self.empty.setVisible(not items)
        self.table.setVisible(bool(items))
        for r, e in enumerate(items):
            self.table.setRowHeight(r, 48)
            self.table.setItem(r, 0, QTableWidgetItem(e["ts"]))
            self.table.setItem(r, 1, QTableWidgetItem(ACTION_NAMES.get(e["action"], e["action"])))
            self.table.setItem(r, 2, QTableWidgetItem(e["package"]))
            w = QWidget()
            wl = QHBoxLayout(w)
            wl.setContentsMargins(4, 0, 4, 0)
            pill = Pill("Thành công" if e["ok"] else "Thất bại", "low" if e["ok"] else "high")
            pill.setMinimumWidth(92)
            wl.addWidget(pill, 0, Qt.AlignLeft)
            self.table.setCellWidget(r, 3, w)
            if e["ok"] and e["action"] in UNDO:
                text, act = UNDO[e["action"]]
                b = button(text, "plain")
                b.clicked.connect(lambda _=False, p=e["package"], a=act: self.undo(p, a))
                self.table.setCellWidget(r, 4, b)
            else:
                self.table.setCellWidget(r, 4, QWidget())

    def undo(self, pkg: str, act: str) -> None:
        if not self.state.actions:
            self.toast("Vui lòng kết nối thiết bị trước.", False)
            return
        actions = self.state.actions
        run_async(lambda w: getattr(actions, act)(pkg),
                  lambda res: (self.toast(res.message, res.ok), self.state.log_changed.emit(),
                               setattr(self.state, "scanned", self.state.scanned) or None),
                  lambda m: self.toast(m, False))


class SettingsPage(QWidget):
    def __init__(self, state, toast) -> None:
        super().__init__()
        self.setObjectName("page")
        self.state, self.toast = state, toast
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        outer.addWidget(sa)
        body = QWidget()
        body.setObjectName("page")
        sa.setWidget(body)
        root = QVBoxLayout(body)
        root.setContentsMargins(40, 34, 40, 34)
        root.setSpacing(14)
        root.addWidget(label("Cài đặt", "title"))
        cfg = state.config

        root.addWidget(label("CHUNG", "section"))
        c, l = card(QVBoxLayout, (22, 16, 22, 16), 12)
        self.backup = QCheckBox("Sao lưu tệp APK trước khi gỡ cài đặt")
        self.backup.setChecked(cfg.backup_apk)
        self.backup.toggled.connect(self.save)
        l.addWidget(self.backup)
        l.addWidget(separator())
        l.addWidget(label("Đường dẫn ADB (để trống để tự động tìm)", "muted"))
        r = QHBoxLayout()
        self.adb = QLineEdit(cfg.adb_path)
        self.adb.setPlaceholderText("Ví dụ: C:\\platform-tools\\adb.exe")
        self.adb.editingFinished.connect(self.save)
        bb = button("Chọn…", "gray")
        bb.clicked.connect(self.browse)
        r.addWidget(self.adb, 1)
        r.addWidget(bb)
        l.addLayout(r)
        root.addWidget(c)

        root.addWidget(label("AI (TUỲ CHỌN)", "section"))
        c2, l2 = card(QVBoxLayout, (22, 16, 22, 16), 10)
        l2.addWidget(label("Sử dụng AI để đánh giá mức độ rủi ro của một ứng dụng. Kết quả chỉ mang tính tham khảo và có thể chưa chính xác. "
                           "Phần mềm vẫn hoạt động đầy đủ khi không dùng AI.", "muted", True))
        l2.addWidget(label("Khoá API (Anthropic)"))
        self.key = QLineEdit(cfg.ai_key)
        self.key.setEchoMode(QLineEdit.Password)
        self.key.setPlaceholderText("sk-ant-…")
        self.key.editingFinished.connect(self.save)
        l2.addWidget(self.key)
        l2.addWidget(label("Mô hình"))
        self.model = QLineEdit(cfg.ai_model)
        self.model.editingFinished.connect(self.save)
        l2.addWidget(self.model)
        l2.addWidget(label("Khoá API được lưu dưới dạng văn bản thường trong thư mục dữ liệu của phần mềm trên máy tính. "
                           "Chỉ gửi tên gói, quyền và dấu hiệu kỹ thuật; không gửi dữ liệu cá nhân.", "mono", True))
        root.addWidget(c2)

        root.addWidget(label("ỨNG DỤNG TIN CẬY", "section"))
        self.wl_card, self.wl_lay = card(QVBoxLayout, (22, 14, 22, 14), 6)
        root.addWidget(self.wl_card)
        root.addStretch()
        state.apps_changed.connect(self.render_wl)
        self.render_wl()

    def render_wl(self) -> None:
        while self.wl_lay.count():
            w = self.wl_lay.takeAt(0).widget()
            if w:
                w.deleteLater()
        wl = self.state.config.whitelist
        if not wl:
            self.wl_lay.addWidget(label("Chưa có ứng dụng nào. Chọn “Đánh dấu tin cậy” tại màn hình Quét ứng dụng để thêm.", "muted"))
        for p in wl:
            row = QWidget()
            rl = QHBoxLayout(row)
            rl.setContentsMargins(0, 2, 0, 2)
            rl.addWidget(label(p), 1)
            b = button("Bỏ", "plain")
            b.clicked.connect(lambda _=False, p=p: self.remove(p))
            rl.addWidget(b)
            self.wl_lay.addWidget(row)

    def remove(self, pkg: str) -> None:
        self.state.config.whitelist.remove(pkg)
        self.state.config.save()
        self.state.reassess()

    def browse(self) -> None:
        f, _ = QFileDialog.getOpenFileName(self, "Chọn adb")
        if f:
            self.adb.setText(f)
            self.save()

    def save(self) -> None:
        c = self.state.config
        c.backup_apk = self.backup.isChecked()
        c.adb_path = self.adb.text().strip()
        c.ai_key = self.key.text().strip()
        c.ai_model = self.model.text().strip() or "claude-sonnet-5-5"
        c.save()
        self.state.device_changed.emit() if not self.state.connected else None
