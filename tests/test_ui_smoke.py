"""Chạy thử giao diện không đầu (offscreen) với điện thoại mẫu."""
import os, sys, tempfile, time
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["POPUP_CLEANER_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import pytest
pytest.importorskip("PySide6.QtWidgets")
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from app.ui.main_window import MainWindow
from app.ui.theme import QSS


def wait(cond, t=30):
    end = time.time() + t
    while time.time() < end:
        QTest.qWait(30)
        if cond():
            return
    raise AssertionError("hết giờ chờ")


def test_scan_and_disable_flow(monkeypatch):
    errors = []
    monkeypatch.setattr(sys, "excepthook", lambda t, v, tb: errors.append(repr(v)))
    app = QApplication.instance() or QApplication([])
    app.setStyleSheet(QSS)
    w = MainWindow(); w.show()
    w.p_connect.use_demo()
    w.go(1)
    w.p_scan.start_scan()
    wait(lambda: w.state.scanned)
    sc = w.p_scan
    assert sc.listw.count() == 4 and sc.stat_lbl["high"].text() == "3"
    sc.seg.select(2)                       # tab Tất cả: mở chi tiết từng ứng dụng để bắt lỗi hiển thị
    for i in range(sc.listw.count()):
        sc.listw.setCurrentRow(i)
        QTest.qWait(10)
    assert sc.listw.count() == 11
    sc.seg.select(0)
    sc.listw.setCurrentRow(0)
    assert sc.current.package == "com.fastcharge.battery.saver.pro"
    before = len(w.state.log.entries())
    sc.b_overlay.click()
    wait(lambda: not sc.current.has_overlay)
    entries = w.state.log.entries()
    assert len(entries) == before + 1 and entries[-1]["action"] == "revoke_overlay" and entries[-1]["ok"]
    assert not errors, errors              # không có ngoại lệ nào trong các slot giao diện
