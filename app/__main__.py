"""Chạy: python -m app   (thêm --demo để mở ở chế độ dùng thử với thiết bị mô phỏng)"""
import sys

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from .ui.main_window import MainWindow
from .ui.theme import QSS, FONT_STACK


def main(argv=None) -> int:
    argv = sys.argv if argv is None else argv
    app = QApplication(argv)
    app.setStyle("Fusion")
    f = QFont()
    f.setFamilies([x.strip().strip('"') for x in FONT_STACK.split(",") if "sans-serif" not in x])
    f.setPixelSize(13)
    app.setFont(f)
    app.setStyleSheet(QSS)
    w = MainWindow()
    if "--demo" in argv:
        w.p_connect.use_demo()
    w.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
