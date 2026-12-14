"""Tạo assets/icon.png và assets/icon.ico từ app/ui/logo.py (chạy: python tools/make_icon.py)."""
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root)
from PySide6.QtWidgets import QApplication
from app.ui.logo import logo_pixmap
app = QApplication([])
out = os.path.join(root, "assets"); os.makedirs(out, exist_ok=True)
logo_pixmap(1024).save(os.path.join(out, "icon.png"))
try:
    from PIL import Image
    Image.open(os.path.join(out, "icon.png")).save(os.path.join(out, "icon.ico"),
        sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
except ImportError:
    print("Thiếu Pillow: chỉ tạo icon.png")
