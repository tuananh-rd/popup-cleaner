"""Phong cách Apple: nền xám nhạt, thẻ trắng bo góc, màu hệ thống, chữ SF/Inter."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap

BG, CARD, TEXT, SUB, LINE = "#F5F5F7", "#FFFFFF", "#1D1D1F", "#6E6E73", "#E5E5EA"
BLUE, RED, ORANGE, GREEN = "#0071E3", "#FF3B30", "#FF9500", "#34C759"
LEVEL_COLOR = {"high": RED, "medium": ORANGE, "low": GREEN}
TILE_COLORS = ["#FF9F0A", "#FF453A", "#30B0C7", "#5E5CE6", "#32ADE6", "#34C759", "#AF52DE", "#FF375F"]

FONT_STACK = '"SF Pro Text", "SF Pro Display", "Helvetica Neue", "Segoe UI Variable", "Segoe UI", "Inter", "Noto Sans", "Roboto", sans-serif'

QSS = f"""
* {{ font-family: {FONT_STACK}; font-size: 14px; color: {TEXT}; outline: none; }}
QMainWindow, QWidget#page, QWidget#root {{ background: {BG}; }}
QScrollArea {{ border: none; background: transparent; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QLabel {{ background: transparent; }}

/* Thanh bên */
QWidget#sidebar {{ background: #ECECF0; border-right: 1px solid #DCDCE1; }}
QLabel#appname {{ font-size: 15px; font-weight: 700; }}
QLabel#appsub {{ color: {SUB}; font-size: 11px; }}
QPushButton#nav {{ text-align: left; padding: 11px 14px; border: none; border-radius: 10px;
    background: transparent; font-size: 14px; font-weight: 500; }}
QPushButton#nav:hover {{ background: rgba(0,0,0,0.05); }}
QPushButton#nav:checked {{ background: rgba(0,113,227,0.14); color: {BLUE}; font-weight: 600; }}

/* Chữ */
QLabel#title {{ font-size: 30px; font-weight: 700; }}
QLabel#hero {{ font-size: 32px; font-weight: 700; }}
QLabel#caption {{ color: {SUB}; font-size: 12px; }}
QLabel#subtitle {{ color: {SUB}; font-size: 15px; }}
QLabel#section {{ color: {SUB}; font-size: 12px; font-weight: 600; letter-spacing: 0.7px; }}
QLabel#h2 {{ font-size: 19px; font-weight: 600; }}
QLabel#muted {{ color: {SUB}; }}
QLabel#mono {{ color: {SUB}; font-size: 12px; }}

/* Thẻ */
QFrame#card {{ background: {CARD}; border-radius: 16px; border: 1px solid #E8E8ED; }}
QFrame#stepcard {{ background: {CARD}; border-radius: 16px; border: 1px solid #E8E8ED; }}
QFrame#actile {{ background: #F5F5F7; border-radius: 12px; }}
QFrame#devicecard {{ background: rgba(255,255,255,0.75); border-radius: 12px; border: 1px solid #DEDEE3; }}
QFrame#stat {{ background: {CARD}; border-radius: 14px; border: 1px solid #E8E8ED; }}
QFrame#vsep {{ background: {LINE}; border: none; }}
QFrame#sep {{ background: {LINE}; max-height: 1px; min-height: 1px; border: none; }}
QFrame#note {{ background: #F5F5F7; border-radius: 10px; }}
QFrame#aibox {{ background: #F0F6FF; border-radius: 10px; border: 1px solid #D6E6FB; }}

/* Nút */
QPushButton {{ border-radius: 10px; padding: 9px 18px; font-weight: 500; border: none; }}
QPushButton[role="primary"] {{ background: {BLUE}; color: white; font-weight: 600; }}
QPushButton[role="primary"]:hover {{ background: #0A84FF; }}
QPushButton[role="primary"]:pressed {{ background: #0062C4; }}
QPushButton[role="secondary"] {{ background: rgba(0,113,227,0.10); color: {BLUE}; }}
QPushButton[role="secondary"]:hover {{ background: rgba(0,113,227,0.18); }}
QPushButton[role="plain"] {{ background: transparent; color: {BLUE}; }}
QPushButton[role="plain"]:hover {{ background: rgba(0,113,227,0.08); }}
QPushButton[role="danger"] {{ background: rgba(255,59,48,0.10); color: {RED}; font-weight: 600; }}
QPushButton[role="danger"]:hover {{ background: rgba(255,59,48,0.18); }}
QPushButton[role="dangerfill"] {{ background: {RED}; color: white; font-weight: 600; }}
QPushButton[role="dangerfill"]:hover {{ background: #FF5247; }}
QPushButton[role="gray"] {{ background: #E8E8ED; color: {TEXT}; }}
QPushButton[role="gray"]:hover {{ background: #DEDEE4; }}
QPushButton:disabled {{ background: #EDEDF0; color: #AEAEB2; }}

/* Phân đoạn */
QFrame#segmented {{ background: #E3E3E8; border-radius: 9px; }}
QPushButton#seg {{ background: transparent; border-radius: 8px; padding: 6px 18px; font-weight: 500; }}
QPushButton#seg:checked {{ background: white; font-weight: 600; }}
QPushButton#brand {{ background: {CARD}; border: 1px solid #E0E0E5; border-radius: 14px; padding: 18px 10px; font-size: 15px; font-weight: 600; }}
QPushButton#brand:hover {{ border-color: {BLUE}; }}
QPushButton#brand:checked {{ background: rgba(0,113,227,0.10); border: 2px solid {BLUE}; color: {BLUE}; }}
QPushButton#stepdot {{ background: transparent; border: none; padding: 6px 4px; color: #8E8E93; font-weight: 500; }}
QPushButton#stepdot[state="current"] {{ color: {BLUE}; font-weight: 700; }}
QPushButton#stepdot[state="done"] {{ color: {GREEN}; }}
QFrame#tipcard {{ background: #FFF6E5; border-radius: 12px; border: none; }}
QFrame#altcard {{ background: #F0F0F5; border-radius: 12px; border: none; }}

/* Pill */
QLabel#pill {{ border-radius: 10px; padding: 3px 11px; font-size: 12px; font-weight: 600; }}
QLabel#pill[level="high"] {{ background: rgba(255,59,48,0.12); color: #D70015; }}
QLabel#pill[level="medium"] {{ background: rgba(255,149,0,0.15); color: #B25000; }}
QLabel#pill[level="low"] {{ background: rgba(52,199,89,0.15); color: #248A3D; }}
QLabel#pill[level="gray"] {{ background: #E8E8ED; color: {SUB}; }}

/* Ô nhập */
QLineEdit {{ background: white; border: 1px solid #D2D2D7; border-radius: 9px; padding: 8px 12px;
    selection-background-color: {BLUE}; selection-color: white; }}
QLineEdit:focus {{ border: 2px solid {BLUE}; padding: 7px 11px; }}
QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator {{ width: 18px; height: 18px; border-radius: 5px; border: 1px solid #C7C7CC; background: white; }}
QCheckBox::indicator:checked {{ background: {BLUE}; border: 1px solid {BLUE}; }}

/* Danh sách */
QListWidget {{ background: transparent; border: none; }}
QListWidget::item {{ border-radius: 10px; margin: 1px 4px; }}
QListWidget::item:hover {{ background: rgba(0,0,0,0.035); }}
QListWidget::item:selected {{ background: rgba(0,113,227,0.12); }}

/* Tiến trình */
QProgressBar {{ background: #E3E3E8; border: none; border-radius: 3px; max-height: 6px; min-height: 6px; }}
QProgressBar::chunk {{ background: {BLUE}; border-radius: 3px; }}

/* Thanh cuộn */
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: rgba(0,0,0,0.22); border-radius: 3px; min-height: 30px; margin: 0 2px; }}
QScrollBar::handle:vertical:hover {{ background: rgba(0,0,0,0.35); }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QTableWidget {{ background: transparent; border: none; gridline-color: transparent; }}
QTableWidget::item {{ padding: 6px; border-bottom: 1px solid {LINE}; }}
QHeaderView {{ background: transparent; }}
QTableCornerButton::section {{ background: transparent; border: none; }}
QHeaderView::section {{ background: transparent; border: none; border-bottom: 1px solid {LINE};
    color: {SUB}; font-size: 11px; font-weight: 600; padding: 6px; text-align: left; }}
QToolTip {{ background: #2C2C2E; color: white; border: none; padding: 6px 8px; border-radius: 6px; }}
"""


def make_icon(name: str, color: str = SUB, size: int = 20) -> QIcon:
    pm = QPixmap(size * 2, size * 2)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(2, 2)
    p.setPen(QPen(QColor(color), 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    s = size
    if name == "phone":
        p.drawRoundedRect(QRectF(s * .27, s * .08, s * .46, s * .84), 3.2, 3.2)
        p.drawLine(QPointF(s * .42, s * .8), QPointF(s * .58, s * .8))
    elif name == "scan":
        p.drawEllipse(QRectF(s * .14, s * .14, s * .54, s * .54))
        p.drawLine(QPointF(s * .6, s * .6), QPointF(s * .86, s * .86))
    elif name == "eye":
        p.drawEllipse(QRectF(s * .07, s * .27, s * .86, s * .46))
        p.setBrush(QColor(color))
        p.drawEllipse(QRectF(s * .38, s * .38, s * .24, s * .24))
    elif name == "log":
        for i in range(3):
            y = s * (.28 + i * .22)
            p.drawLine(QPointF(s * .2, y), QPointF(s * .8, y))
    elif name == "gear":
        p.drawEllipse(QRectF(s * .32, s * .32, s * .36, s * .36))
        import math
        for k in range(8):
            a = k * math.pi / 4
            p.drawLine(QPointF(s * .5 + math.cos(a) * s * .26, s * .5 + math.sin(a) * s * .26),
                       QPointF(s * .5 + math.cos(a) * s * .39, s * .5 + math.sin(a) * s * .39))
    p.end()
    pm.setDevicePixelRatio(2)
    return QIcon(pm)
