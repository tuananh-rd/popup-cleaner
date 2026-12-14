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
from app.mock import MockAdb
from app.device import device_info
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
    assert w.root.currentIndex() == 0          # mở app: màn hình kết nối
    c = w.p_connect                           # trình hướng dẫn: phải chọn hãng mới đi tiếp được
    c.goto(1); assert c.step == 0 and not c.b_next.isEnabled()
    c.brand_btns[0].click(); assert c.b_next.isEnabled()
    wait(lambda: c.step == 1, 3)               # chọn hãng xong tự sang bước kế tiếp
    c.goto(0); c.goto(1)
    c.goto(0)
    for k in range(1, 5):
        c.b_next.click(); assert c.step == k
    c.b_back.click(); assert c.step == 3
    m = MockAdb(); m.safe_mode = True
    w.state.set_device(m, device_info(m), simulated=True)
    assert w.root.currentIndex() == 1          # đã kết nối: vào các tính năng
    w.go(0)
    assert w.p_scan.safe_banner.isVisibleTo(w.p_scan)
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
    w.state.disconnect_device(manual=True)
    assert w.root.currentIndex() == 0 and w.state.paused
    w.close()                              # chờ luồng nền kết thúc để thoát sạch
    assert not errors, errors              # không có ngoại lệ nào trong các slot giao diện
