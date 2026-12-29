"""Glass surfaces, perimeter highlights and proximity motion for the Qt desktop."""

from __future__ import annotations

from math import exp, hypot
import sys

from PySide6.QtCore import QObject, QElapsedTimer, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QBrush,
    QColor,
    QCursor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
    QRegion,
)
from PySide6.QtWidgets import QApplication, QWidget

from .graphics import tint, glow


INSET = 8
# Upper reflection, centre, lower reflection, edge colour, corner radius.
FINISH = {
    "blue": ("#112644", "#101b32", "#0c2042", "#249dff", 17),
    "violet": ("#20204d", "#141935", "#1b1740", "#894dff", 17),
    "nav": ("#122441", "#0b1326", "#101730", "#249fff", 21),
    "review": ("#21396e", "#18264b", "#161940", "#397aff", 22),
    "routes": ("#222a50", "#131b35", "#171934", "#915afa", 21),
    "map": ("#142747", "#0c172d", "#0a1228", "#2889ff", 26),
    "list": ("#172843", "#0b1327", "#101837", "#456aff", 26),
}


def system_motion():
    if sys.platform == "win32":
        import ctypes

        enabled = ctypes.c_int()
        # SPI_GETCLIENTAREAANIMATION honours Windows accessibility preferences.
        if ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(enabled), 0):
            return bool(enabled.value)
    return QApplication.isEffectEnabled(Qt.UIEffect.UI_General)


def outline(rect, kind):
    p = QPainterPath()
    r = FINISH[kind][-1]
    if kind != "list":
        p.addRoundedRect(rect, r, r)
    else:
        # A continuous, raised section in the table frame, like the reference's lower panel.
        x, y, w, h = rect.getRect()
        left, right = x + 0.19 * w, x + 0.79 * w
        p.moveTo(x, y + r + 10)
        p.quadTo(x, y + 10, x + r, y + 10)
        p.lineTo(left - 24, y + 10)
        p.cubicTo(left, y + 10, left - 2, y, left + 22, y)
        p.lineTo(right - 22, y)
        p.cubicTo(right + 2, y, right, y + 10, right + 24, y + 10)
        p.lineTo(x + w - r, y + 10)
        p.quadTo(x + w, y + 10, x + w, y + r + 10)
        p.lineTo(x + w, y + h - r)
        p.quadTo(x + w, y + h, x + w - r, y + h)
        p.lineTo(x + r, y + h)
        p.quadTo(x, y + h, x, y + h - r)
        p.closeSubpath()
    p.setCachingEnabled(True)
    return p


def stroke(q, path, paint, width):
    q.strokePath(
        path,
        QPen(QBrush(paint), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin),
    )


def glass(q, path, kind):
    top, middle, bottom, accent, _ = FINISH[kind]
    box = path.boundingRect()
    # Dark centre and a narrow specular reflection inside the rim.
    for width, alpha in ((14, 4), (9, 6), (5, 11)):
        stroke(q, path, tint(accent, alpha), width)
    fill = QLinearGradient(box.topLeft(), box.bottomRight())
    for t, c in [
        (0, top),
        (0.31, middle),
        (0.66, "#0c1428" if kind in ("map", "list", "nav") else middle),
        (1, bottom),
    ]:
        fill.setColorAt(t, QColor(c))
    q.fillPath(path, fill)
    q.save()
    q.setClipPath(path)
    radius = min(box.width() * 0.72, box.height() * 1.9)
    glow(q, box.topLeft(), radius, "#7780ff" if kind in ("routes", "violet") else "#5c9fff", 23)
    glow(q, box.bottomRight(), radius * 0.76, accent, 29)
    line = QLinearGradient(0, box.top(), 0, box.top() + min(85.0, box.height() * 0.6))
    line.setColorAt(0, tint("#adceff", 17))
    line.setColorAt(0.25, tint("#719cff", 6))
    line.setColorAt(1, tint("#719cff", 0))
    q.fillPath(path, line)
    stroke(q, path, tint(accent, 18), 6)
    q.restore()
    rim = QLinearGradient(box.topLeft(), box.bottomRight())
    for t, c, a in [
        (0, "#ccdfff", 184),
        (0.19, "#8ebeff", 107),
        (0.4, accent, 58),
        (0.66, "#6988c7", 64),
        (0.87, accent, 119),
        (1, "#c0bfff", 140),
    ]:
        rim.setColorAt(t, tint(c, a))
    stroke(q, path, rim, 1.1)
    reflection = QLinearGradient(box.topLeft(), box.bottomLeft())
    reflection.setColorAt(0, tint("#dceaff", 61))
    reflection.setColorAt(0.16, tint("#96a6ff", 0))
    reflection.setColorAt(1, tint(accent, 35))
    stroke(q, path, reflection, 1.0)
    # Wider reflected light only at selected corners; most of the border stays dark.
    if kind in ("map", "list", "review", "routes"):
        corner = box.bottomRight() if kind != "routes" else box.bottomLeft()
        for point, rgb, opacity in [(corner, "#6740ff", 0.94), (box.topLeft(), "#1688ff", 0.58)]:
            q.save()
            q.setOpacity(opacity)
            for weight, intensity in ((16, 20), (9, 33), (4, 46), (1.35, 172)):
                fade = QRadialGradient(point, min(182, box.width() * 0.51))
                fade.setColorAt(0, tint(rgb, intensity))
                fade.setColorAt(1, tint(rgb, 0))
                stroke(q, path, fade, weight)
            q.restore()


class Edge:
    def __init__(self, widget, kind, phase, card=False):
        self.owner = widget
        self.kind = kind
        self.accent = FINISH[kind][3]
        self.phase = phase
        self.card = card
        self.lift = self.lean = 0.0
        self.path = None
        self.cache = None
        self.position = phase
        self.period = 9.0 if card else 14.0 if kind in ("map", "list") else 11.0

    def prepare(self):
        ratio = self.owner.devicePixelRatioF()
        size = self.owner.size()
        if (
            self.cache is not None
            and self.cache.size() == size * ratio
            and self.cache.devicePixelRatio() == ratio
        ):
            return
        rect = QRectF(self.owner.rect()).adjusted(INSET + 0.5, INSET + 0.5, -INSET - 0.5, -INSET - 0.5)
        self.path = outline(rect, self.kind)
        self.length = max(1.0, self.path.length())
        self.tail = min(95 if self.card else 224, self.length * 0.14)
        if not self.card:
            inner = QPainterPath()
            margin = 28 if self.kind == "list" else 18
            inner.addRoundedRect(QRectF(self.owner.rect()).adjusted(18, margin, -18, -18), 19, 19)
            self.interior = QRegion(inner.toFillPolygon().toPolygon())
        self.cache = QPixmap(size * ratio)
        self.cache.setDevicePixelRatio(ratio)
        self.cache.fill(Qt.GlobalColor.transparent)
        q = QPainter(self.cache)
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        glass(q, self.path, self.kind)
        q.end()

    def track(self):
        # Arc length keeps the speed constant around corners, including the wrap at the seam.
        fraction = self.tail / self.length
        return self.path.trimmed(0.0, 1.35 * fraction, (self.position - fraction) % 1)

    def dirty(self):
        box = self.track().boundingRect().adjusted(-9, -9, 9, 9).toAlignedRect()
        # Do not invalidate the map or customer rows as light moves along a corner.
        return QRegion(box).subtracted(self.interior)

    def advance(self, elapsed, dt, cursor):
        if not self.owner.isVisible():
            return
        old = self.dirty() if self.path is not None and not self.card else None
        self.position = (self.phase + elapsed / self.period) % 1
        if self.card:
            target = lean = 0.0
            if cursor is not None:
                at = self.owner.mapFromGlobal(cursor)
                dx = at.x() - self.owner.width() / 2
                dy = at.y() - self.owner.height() / 2
                distance = hypot(
                    max(0.0, abs(dx) - self.owner.width() / 2 + INSET),
                    max(0.0, abs(dy) - self.owner.height() / 2 + INSET),
                )
                proximity = max(0.0, 1.0 - distance / 55.0)
                target = proximity * proximity * (3 - 2 * proximity)
                lean = target * max(-1.0, min(1.0, dx * 2 / self.owner.width()))
            ease = 1 - exp(-dt / 0.075)
            self.lift += (target - self.lift) * ease
            self.lean += (lean - self.lean) * ease
            if abs(self.lean) < 0.001:
                self.lean = 0.0
            if self.lift < 0.001:
                self.lift = 0.0
        if old is not None:
            self.owner.update(old.united(self.dirty()))
        else:
            self.owner.update()

    def paint(self, q):
        self.prepare()
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.card:
            q.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            center = self.path.boundingRect().center()
            q.translate(
                center + QPointF(self.lean * 1.9, -3.25 * self.lift + (1.7 if self.owner.isDown() else 0))
            )
            q.rotate(self.lean * 0.58)
            q.translate(-center)
        q.drawPixmap(0, 0, self.cache)
        if self.lift > 0.005:
            q.save()
            q.setClipPath(self.path)
            center = self.path.boundingRect().center()
            light_at = QPointF(center.x() * (1 + self.lean * 0.85), INSET)
            glow(q, light_at, center.x() * 1.18, self.accent, int(51 * self.lift))
            stroke(q, self.path, tint("#b2e4ff", int(106 * self.lift)), 1.7)
            q.restore()
        self.beam(q)

    def beam(self, q):
        point = self.path.pointAtPercent(self.path.percentAtLength(self.position * self.length))
        core = "#d8c1ff" if self.kind in ("violet", "routes") else "#81dfff"
        strength = 0.5 + 0.40 * self.lift if self.card else 0.78 if self.kind == "nav" else 0.95
        q.save()
        q.setOpacity(strength)
        q.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
        # A short soft leading edge and a longer trailing edge, both following the real frame.
        for fraction, sign in [(1.0, -1), (0.34, 1)]:
            radius = self.tail * fraction
            start = self.position - radius / self.length if sign < 0 else self.position
            section = self.path.trimmed(0.0, radius / self.length, start % 1)
            for width, alpha in [(15, 12), (11, 22), (7, 39), (3.2, 66), (1.35, 175)]:
                beam = QRadialGradient(point, radius)
                beam.setColorAt(0, tint(core if width < 2 else self.accent, alpha))
                beam.setColorAt(0.24, tint(self.accent, int(0.69 * alpha)))
                beam.setColorAt(0.72, tint(self.accent, int(0.08 * alpha)))
                beam.setColorAt(1, tint(self.accent, 0))
                stroke(q, section, beam, width)
        glow(q, point, 8, self.accent, 136)
        q.setBrush(QColor("#d9faff"))
        q.drawEllipse(point, 1.3, 1.3)
        if self.kind in ("map", "list", "review"):
            for lag, alpha in ((16, 168), (39, 104), (80, 74)):
                at = self.path.pointAtPercent(
                    self.path.percentAtLength((self.position * self.length - lag) % self.length)
                )
                glow(q, at, 5, self.accent, alpha // 2)
                q.setBrush(tint(core, alpha))
                q.drawEllipse(at, 1.0, 1.0)
        q.restore()


class Panel(QWidget):
    def __init__(self, kind, phase):
        super().__init__()
        self.edge = Edge(self, kind, phase)

    def paintEvent(self, event):
        q = QPainter(self)
        self.edge.paint(q)
        q.end()


class Motion(QObject):
    """One timebase for all surfaces; the timer is idle during analysis and when minimised."""

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.edges = [w.edge for w in window.pages.findChildren(QWidget) if hasattr(w, "edge")]
        self.clock = QElapsedTimer()
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.setInterval(25)
        self.timer.timeout.connect(self.step)
        self.elapsed = 0.0
        self.enabled = window.settings.value("motion", system_motion(), type=bool)
        window.pages.currentChanged.connect(self.sync)

    def sync(self):
        w = self.window
        if self.enabled and w.isVisible() and not w.isMinimized() and w.pages.currentIndex() != 2:
            self.clock.start()
            self.timer.start()
        else:
            self.timer.stop()

    def set_enabled(self, enabled):
        self.enabled = enabled
        self.window.settings.setValue("motion", enabled)
        if not enabled:
            for edge in self.edges:
                edge.lift = edge.lean = 0.0
                edge.owner.update()
        self.sync()

    def step(self):
        dt = min(0.1, self.clock.restart() / 1000.0)
        if QApplication.activeModalWidget() is not None:
            return
        self.elapsed += dt
        cursor = QCursor.pos() if self.window.isActiveWindow() else None
        for edge in self.edges:
            edge.advance(self.elapsed, dt, cursor)
