"""Chạy: python -m app"""
import sys

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from .ui.logo import logo_icon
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
    app.setWindowIcon(logo_icon())
    w = MainWindow()
    w.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
