"""Logo ứng dụng: khiên bảo vệ trắng, dấu kiểm xanh, trên nền xanh dương bo tròn."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QIcon, QLinearGradient, QPainter, QPainterPath,
                           QPen, QPixmap, QRadialGradient)


def draw_logo(p: QPainter, s: float) -> None:
    p.setRenderHint(QPainter.Antialiasing)
    m = s * 0.04
    r = QRectF(m, m, s - 2 * m, s - 2 * m)
    # nền
    g = QLinearGradient(r.topLeft(), r.bottomRight())
    g.setColorAt(0, QColor("#4DA3FF")); g.setColorAt(1, QColor("#0A4FD6"))
    p.setPen(Qt.NoPen); p.setBrush(QBrush(g))
    p.drawRoundedRect(r, s * 0.23, s * 0.23)
    # ánh sáng nhẹ phía trên
    glow = QRadialGradient(QPointF(s * 0.3, s * 0.12), s * 0.8)
    glow.setColorAt(0, QColor(255, 255, 255, 90)); glow.setColorAt(1, QColor(255, 255, 255, 0))
    p.setBrush(QBrush(glow)); p.drawRoundedRect(r, s * 0.23, s * 0.23)

    # khiên
    cx, top, bot = s / 2, s * 0.19, s * 0.82
    w = s * 0.28
    sh = QPainterPath()
    sh.moveTo(cx, top)
    sh.cubicTo(cx + w * 0.35, top + s * 0.07, cx + w * 0.7, top + s * 0.08, cx + w, top + s * 0.08)
    sh.lineTo(cx + w, top + s * 0.34)
    sh.cubicTo(cx + w, top + s * 0.50, cx + w * 0.5, bot - s * 0.08, cx, bot)
    sh.cubicTo(cx - w * 0.5, bot - s * 0.08, cx - w, top + s * 0.50, cx - w, top + s * 0.34)
    sh.lineTo(cx - w, top + s * 0.08)
    sh.cubicTo(cx - w * 0.7, top + s * 0.08, cx - w * 0.35, top + s * 0.07, cx, top)
    sh.closeSubpath()
    p.setBrush(QColor(0, 20, 80, 70)); p.translate(0, s * 0.015); p.drawPath(sh); p.translate(0, -s * 0.015)
    sg = QLinearGradient(0, top, 0, bot)
    sg.setColorAt(0, QColor("#FFFFFF")); sg.setColorAt(1, QColor("#DCE9FF"))
    p.setBrush(QBrush(sg)); p.drawPath(sh)

    # dấu kiểm
    pen = QPen(QColor("#0A5BE0"), s * 0.075, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen); p.setBrush(Qt.NoBrush)
    c = QPainterPath()
    c.moveTo(cx - s * 0.115, s * 0.49); c.lineTo(cx - s * 0.025, s * 0.585); c.lineTo(cx + s * 0.125, s * 0.40)
    p.drawPath(c)


def logo_pixmap(size: int = 256) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    draw_logo(p, size)
    p.end()
    return pm


def logo_icon() -> QIcon:
    ic = QIcon()
    for n in (16, 24, 32, 48, 64, 128, 256):
        ic.addPixmap(logo_pixmap(n))
    return ic
