"""Data displays for the sales dashboard. The same filters drive the map and the table."""

from PySide6.QtCore import Qt, QPointF, QRectF, QSize
from PySide6.QtGui import QBrush, QColor, QPainter, QPainterPath, QPen, QLinearGradient
from PySide6.QtWidgets import (
    QWidget,
    QAbstractButton,
    QSizePolicy,
    QStyledItemDelegate,
    QStyle,
)

from .core import PENDING
from .graphics import tint, gradient, glow, icon
from .i18n import is_english, tr
from .lighting import Edge, INSET
from .maps import font, pen, ALIGN
from .source import fa


RIGHT = (
    Qt.AlignmentFlag.AlignRight
    | Qt.AlignmentFlag.AlignAbsolute
    | Qt.AlignmentFlag.AlignVCenter
)
LEFT = (
    Qt.AlignmentFlag.AlignLeft
    | Qt.AlignmentFlag.AlignAbsolute
    | Qt.AlignmentFlag.AlignVCenter
)


def metric_values(plan):
    return (
        len(plan.rows),
        len(plan.axes),
        sum(r.outside for r in plan.rows),
        sum(r.review for r in plan.rows),
    )


class Metric(QAbstractButton):
    """The miniature chart shows one value per city in file order, highlighting the current city."""

    def __init__(self, caption, symbol, order):
        super().__init__()
        self.caption, self.symbol = tr(caption), symbol
        self.edge = Edge(
            self,
            "blue" if order % 2 == 0 else "violet",
            (0.52, 0.89, 0.42, 0.69)[order],
            card=True,
        )
        self.rgb = "#1fafff" if order % 2 == 0 else "#9a5bff"
        self.series, self.index = [], 0
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(100)

    def set_series(self, series, index, city_names, detail):
        self.series, self.index = series, index
        self.detail = detail
        self.setAccessibleName(
            f"{self.caption}، {city_names[index]}: {fa(series[index])}"
        )
        summary = "   •   ".join(
            f"{s}: {fa(n)}" for s, n in zip(city_names[:6], series[:6])
        )
        self.setToolTip(
            tr("نمودار به ترتیب فهرست شهرها از راست به چپ\n")
            + summary
            + (" …" if len(series) > 6 else "")
            if len(series) > 1
            else self.accessibleName()
        )
        self.update()

    def sizeHint(self):
        return QSize(192, self.height())

    def paintEvent(self, event):
        if not self.series:
            return
        q = QPainter(self)
        self.edge.paint(q)
        q.translate(INSET, INSET)
        width, height = self.width() - INSET * 2, self.height() - INSET * 2
        r = QRectF(0, 0, width, height).adjusted(1, 1, -1, -1)
        rgb = self.rgb
        if self.hasFocus():
            q.setPen(pen("#acdeff", 1.4))
            q.setBrush(Qt.BrushStyle.NoBrush)
            q.drawRoundedRect(r, 16, 16)
        mask = QPainterPath()
        mask.addRoundedRect(r, 16, 16)
        q.setClipPath(mask)
        compact = height < 90
        pad = 14 if height < 105 else 19
        align = LEFT if is_english() else RIGHT
        icon(
            self.symbol,
            QColor(rgb).lighter(145).name() if self.edge.lift > 0.12 else "#8297bd",
        ).paint(q, int(width - pad - 18) if is_english() else pad, pad - 1, 18, 18)
        q.setPen(QColor("#dce7fb"))
        q.setFont(font(14))
        q.drawText(
            QRectF(pad if is_english() else 32, pad - 5, width - 32 - pad, 25),
            align,
            self.caption,
        )
        number = fa(f"{self.series[self.index]:,}")
        q.setFont(
            font(
                min(
                    38 if height > 106 else 29, int((width - 35) / (0.8 * len(number)))
                ),
                True,
            )
        )
        q.setPen(QColor("#f7fbff"))
        q.drawText(
            QRectF(
                pad if is_english() else 4,
                29 if compact else 31,
                width - 4 - pad,
                height - 32 if compact else height - 56,
            ),
            align,
            number,
        )
        right = min(
            width * 0.41, width - q.fontMetrics().horizontalAdvance(number) - 34
        )
        if not compact:
            q.setFont(font(12))
            q.setPen(QColor("#8edadc" if self.edge.kind == "blue" else "#bfabf8"))
            detail_width = q.fontMetrics().horizontalAdvance(self.detail)
            q.drawText(
                QRectF(pad if is_english() else 5, height - 32, width - 5 - pad, 23),
                align,
                self.detail,
            )
            right = min(right, width - detail_width - 29)
        if len(self.series) > 1 and right > 46:
            self.draw_chart(
                q,
                QRectF(
                    width - right if is_english() else pad,
                    height * 0.52,
                    right - pad,
                    height * 0.3,
                ),
            )
        q.end()

    def draw_chart(self, q, rect):
        maximum = max(self.series) or 1
        dx = rect.width() / (len(self.series) - 1)
        pts = [
            QPointF(
                rect.left() + i * dx if is_english() else rect.right() - i * dx,
                rect.bottom() - rect.height() * v / maximum,
            )
            for i, v in enumerate(self.series)
        ]
        line = QPainterPath(pts[0])
        for a, b in zip(pts, pts[1:]):
            step = dx * (-1 if is_english() else 1)
            line.cubicTo(a - QPointF(step * 0.4, 0), b + QPointF(step * 0.4, 0), b)
        fill = QPainterPath(line)
        fill.lineTo(
            rect.right() if is_english() else rect.left(), self.height() - INSET * 2
        )
        fill.lineTo(
            rect.left() if is_english() else rect.right(), self.height() - INSET * 2
        )
        g = QLinearGradient(0, rect.top(), 0, self.height() - INSET * 2)
        g.setColorAt(0, tint(self.rgb, 72))
        g.setColorAt(1, tint(self.rgb, 0))
        q.fillPath(fill, g)
        q.setBrush(Qt.BrushStyle.NoBrush)
        for w, alpha in [(7, 11), (4, 24), (1.55, 207)]:
            q.setPen(pen(tint(self.rgb, alpha), w))
            q.drawPath(line)
        pt = pts[self.index]
        glow(q, pt, 8, self.rgb, 98)
        q.setBrush(QColor("white"))
        q.setPen(pen(self.rgb, 1.5))
        q.drawEllipse(pt, 2.15, 2.15)


class ReviewChart(QWidget):
    def __init__(self):
        super().__init__()
        self.parts = (0, 0, 0)
        self.setToolTip(
            tr(
                "سهم ردیف‌هایی که در حال حاضر به بازبینی نیاز ندارند. این درصد معیار دقت نقشه نیست."
            )
        )
        self.setMinimumHeight(182)
        self.setMaximumHeight(340)

    def set_plan(self, plan):
        pending = sum(r.choice == PENDING for r in plan.rows)
        review = sum(r.review for r in plan.rows)
        self.parts = (len(plan.rows) - review, review - pending, pending)
        self.update()

    def paintEvent(self, event):
        q = QPainter(self)
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        total = sum(self.parts) or 1
        pct = 100 * self.parts[0] // total
        center = QPointF(w * 0.5, (h - 108) * 0.5)
        radius = min((h - 120) / 2, w * 0.385)
        circle = QRectF(
            center.x() - radius, center.y() - radius, 2 * radius, 2 * radius
        )
        glow(q, center, radius * 1.7, "#215cfb", 34)
        q.setBrush(Qt.BrushStyle.NoBrush)
        q.setPen(pen("#24345b", 6))
        q.drawEllipse(circle)
        grad = gradient(circle, "#156bff", "#1750b9")
        grad.setColorAt(0.24, QColor("#17ccff"))
        grad.setColorAt(0.76, QColor("#0b5bd5"))
        span = round(-5760 * self.parts[0] / total)
        q.setPen(pen("#27277aff", 13))
        q.drawArc(circle, 1440, span)
        q.setPen(QPen(QBrush(grad), 6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        q.drawArc(circle, 1440, span)
        q.setPen(QColor("white"))
        q.setFont(font(int(min(radius * 0.48, 32)), True))
        q.drawText(
            circle.translated(0, -8), ALIGN, fa(pct) + ("%" if is_english() else "٪")
        )
        q.setFont(font(12))
        q.setPen(QColor("#bbcfed"))
        q.drawText(circle.translated(0, 14), ALIGN, tr("آماده"))
        for i, (label, clr) in enumerate(
            [
                ("بدون نیاز به بازبینی", "#15c9ff"),
                ("نیاز به تأیید", "#a35eff"),
                ("منتظر تصمیم", "#4282ff"),
            ]
        ):
            top = h - 105 + 36 * i
            q.setPen(QColor("#d7e4ff"))
            box = QRectF(2, top, w - 4, 20)
            q.drawText(box, LEFT if is_english() else RIGHT, tr(label))
            q.setPen(QColor("#cddcfa"))
            q.drawText(box, RIGHT if is_english() else LEFT, fa(self.parts[i]))
            q.setPen(Qt.PenStyle.NoPen)
            q.setBrush(QColor("#263759"))
            track = QRectF(2, top + 23, w - 4, 4)
            q.drawRoundedRect(track, 2, 2)
            track.setLeft(track.right() - track.width() * self.parts[i] / total)
            q.setBrush(gradient(track, clr, "#1857e4"))
            q.drawRoundedRect(track, 2, 2)
        q.end()


class RouteRow(QStyledItemDelegate):
    """Route identity and its share of this city's customer list."""

    def paint(self, q, option, index):
        data = index.siblingAtColumn(0).data(Qt.ItemDataRole.UserRole)
        if not data:
            super().paint(q, option, index)
            return
        rgb, share = data
        q.save()
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        cell = QRectF(option.rect)
        q.setClipRect(cell, Qt.ClipOperation.IntersectClip)
        r = QRectF(
            1, cell.top() + 2.5, self.parent().viewport().width() - 2, cell.height() - 5
        )
        selected = option.state & QStyle.StateFlag.State_Selected
        q.setBrush(
            gradient(
                r,
                "#23325b" if selected else "#151e39",
                "#223459" if selected else "#192b4a",
            )
        )
        q.setPen(pen(tint(rgb, 145) if selected else "#2a395a", 1))
        q.drawRoundedRect(r, 10, 10)
        if index.column() == 0:
            q.setPen(pen(rgb, 3))
            q.drawLine(
                QPointF(r.right() - 2, r.top() + 6),
                QPointF(r.right() - 2, r.bottom() - 6),
            )
            q.setPen(QColor("#e4ebff"))
            q.setFont(font(13, True))
            text = q.fontMetrics().elidedText(
                index.data(), Qt.TextElideMode.ElideRight, int(cell.width()) - 22
            )
            q.drawText(cell.adjusted(4, 0, -14, -4), RIGHT, text)
            q.setPen(Qt.PenStyle.NoPen)
            track = QRectF(cell.left() + 8, r.bottom() - 6, cell.width() - 23, 2)
            q.setBrush(QColor("#2c3e61"))
            q.drawRoundedRect(track, 1, 1)
            track.setLeft(track.right() - track.width() * share)
            q.setBrush(QColor(rgb))
            q.drawRoundedRect(track, 1, 1)
        else:
            q.setPen(index.data(Qt.ItemDataRole.ForegroundRole).color())
            q.drawText(cell, ALIGN, index.data())
        q.restore()
