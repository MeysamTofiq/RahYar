"""Shared drawing primitives for the desktop map and dashboard."""

from functools import lru_cache

from PySide6.QtCore import QPointF, Qt, QSize
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainterPath, QPen, QPixmap, QRadialGradient


# Counterparts of the print palette on dark surfaces.
LIGHTS = (
    "#21ddff",
    "#b284ff",
    "#528bff",
    "#ffaf5c",
    "#ff67bb",
    "#45efc2",
    "#c4e76a",
    "#e68bff",
    "#81b7ff",
    "#ff806b",
    "#8ce7d8",
    "#e4ab91",
    "#69dc94",
    "#9fa1ff",
    "#ffd075",
    "#ff8f9d",
    "#70d6ff",
    "#d9a7f6",
    "#78c892",
    "#ef90a7",
    "#8dc4ed",
    "#ebbd80",
    "#a0baff",
    "#6ee1e7",
)


def light(i):
    return LIGHTS[i % len(LIGHTS)]


def tint(rgb, alpha):
    c = QColor(rgb)
    c.setAlpha(alpha)
    return c


def gradient(rect, first, last):
    g = QLinearGradient(rect.topLeft(), rect.bottomRight())
    g.setColorAt(0, QColor(first))
    g.setColorAt(1, QColor(last))
    return g


def glow(q, at, radius, rgb, strength=90):
    g = QRadialGradient(at, radius)
    g.setColorAt(0, tint(rgb, strength))
    g.setColorAt(0.45, tint(rgb, strength // 3))
    g.setColorAt(1, tint(rgb, 0))
    q.setPen(Qt.PenStyle.NoPen)
    q.setBrush(g)
    q.drawEllipse(at, radius, radius)


def pin(q, at, rgb, scale=1.0):
    """The tip is the geographic position, including during a drag."""
    q.save()
    q.translate(at)
    q.scale(scale, scale)
    p = QPainterPath(QPointF(0, 0))
    p.cubicTo(-3, -7, -13, -15, -13, -23)
    p.cubicTo(-13, -40, 13, -40, 13, -23)
    p.cubicTo(13, -15, 3, -7, 0, 0)
    glow(q, QPointF(0, -20), 34, rgb, 118)
    q.setBrush(tint(rgb, 65))
    q.setPen(QPen(tint(rgb, 145), 1))
    q.drawEllipse(QPointF(), 8.0, 3.0)
    q.setBrush(QColor("#efffff"))
    q.drawEllipse(QPointF(), 2.2, 1.8)
    c = QColor(rgb)
    g = QLinearGradient(-10, -37, 8, -2)
    g.setColorAt(0, c.lighter(155))
    g.setColorAt(0.38, c)
    g.setColorAt(1, c.darker(235))
    q.setBrush(g)
    q.setPen(QPen(c.lighter(135), 1))
    q.drawPath(p)
    q.setPen(Qt.PenStyle.NoPen)
    q.setBrush(QColor("#f8fcff"))
    q.drawEllipse(QPointF(0, -23), 5.5, 5.5)
    q.restore()


# Single-stroke, 24-unit paths; rasterised by Qt's packaged SVG image plugin.
ICONS = {
    "map": "M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2z M9 3v16 M15 5v16",
    "grid": "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
    "users": "M3 20v-1a5 5 0 0 1 5-5h3a5 5 0 0 1 5 5v1 M13 7.5a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0 M16 4a3.5 3.5 0 0 1 0 7 M18 14a5 5 0 0 1 3 5v1",
    "routes": "M7 6a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0 M7 6h10a3 3 0 0 1 0 6H7a3 3 0 0 0 0 6h10 M22 18a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0",
    "pin": "M20 10q0 5-8 12Q4 15 4 10a8 8 0 1 1 16 0 M15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
    "adjust": "M3 7h8m5 0h5 M16 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0 M3 17h4m5 0h9 M12 17a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0",
    "review": "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M12 7v6m0 3v.3",
    "save": "M4 3h13l4 4v14H3V3z M7 3v6h9V3 M7 21v-8h10v8",
    "help": "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M9 9a3 3 0 1 1 5 2q-2 1-2 3m0 3v.2",
    "file": "M4 3h10l5 5v13H4z M14 3v5h5 M8 12h7m-7 4h7",
    "folder": "M3 18V5h7l2 3h8v3 M2 20l3-9h17l-3 9z",
    "export": "M12 3v12m-5-5 5 5 5-5 M4 15v5h16v-5",
    "search": "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0 M15 15l6 6",
    "target": "M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0 M12 1v5m0 12v5 M1 12h5m12 0h5 M14 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
    "layers": "M2 7l10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5",
    "expand": "M3 9V3h6 M15 3h6v6 M21 15v6h-6 M9 21H3v-6",
    "shrink": "M9 3v6H3 M21 9h-6V3 M15 21v-6h6 M3 15h6v6",
    "edit": "M15 5l4 4M3 21l1-5L17 3q1-1 2 0l2 2q1 1 0 2L8 20z M13 21h8",
    "plus": "M4 12h16M12 4v16",
    "minus": "M4 12h16",
    "shield": "M12 2l8 3v6q0 7-8 11Q4 18 4 11V5z M8 12l3 3 5-6",
    "play": "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M10 8v8l6-4z",
    "pause": "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M10 9v6 M14 9v6",
}


@lru_cache(maxsize=100)
def icon(name, rgb="#bed4ff"):
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="72" height="72" viewBox="0 0 24 24">'
        f'<path stroke="{rgb}" stroke-width="1.8" fill="none" stroke-linejoin="round" '
        f'stroke-linecap="round" d="{ICONS[name]}"/></svg>'
    )
    pm = QPixmap()
    if not pm.loadFromData(svg.encode(), "SVG"):
        raise RuntimeError("فایل‌های نمایش آیکون همراه برنامه پیدا نشد.")
    return QIcon(pm)


def with_icon(btn, name, size=18, rgb="#bed4ff"):
    btn.setIcon(icon(name, rgb))
    btn.setIconSize(QSize(size, size))
    return btn
