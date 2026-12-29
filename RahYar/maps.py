"""Render the local road map, both for the desktop and for embedded Excel drawings."""

from __future__ import annotations

from collections import Counter
import math
from contextlib import closing
import sqlite3
import struct
import zlib

from PySide6.QtCore import (
    QBuffer,
    QByteArray,
    QIODevice,
    QPointF,
    QRectF,
    Qt,
    QTimer,
    Signal,
    QStandardPaths,
    QUrl,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontDatabase,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtNetwork import (
    QNetworkAccessManager,
    QNetworkDiskCache,
    QNetworkRequest,
    QNetworkReply,
)
from PySide6.QtWidgets import QWidget

from .core import get_map
from .geo import LOCAL, MAJOR, ORIGIN, distance, nearest
from .graphics import glow, gradient, light, LIGHTS, pin, tint
from .i18n import is_english, tr
from .source import fa, ROOT

PALETTE = [
    "#008576",
    "#7451B9",
    "#176BD1",
    "#CE640F",
    "#BF386A",
    "#087DA1",
    "#568526",
    "#A245B2",
    "#2264A2",
    "#BD452C",
    "#47766F",
    "#805438",
    "#278D35",
    "#4C46BB",
    "#B1830C",
    "#E04A6F",
    "#178CB0",
    "#834194",
    "#346B3E",
    "#934C59",
    "#275A7C",
    "#855D22",
    "#5363B7",
    "#277E80",
]
NAVY = "#15364D"
FONT = "Tahoma"
ALIGN = Qt.AlignmentFlag.AlignCenter
ROUND = Qt.PenCapStyle.RoundCap


def use_fonts():
    global FONT
    available = QFontDatabase.families()
    candidates = (
        ["Segoe UI", "Tahoma"]
        if is_english()
        else ["Vazirmatn RD", "Vazir", "IRANSans", "Tahoma"]
    )
    FONT = next((n for n in candidates if n in available), "Tahoma")
    return FONT


def font(px, bold=False):
    result = QFont(FONT)
    result.setPixelSize(px)
    result.setBold(bold)
    return result


def color(index):
    return PALETTE[index % len(PALETTE)]


def path(points, project):
    line = QPainterPath(project(points[0]))
    for pt in points[1:]:
        line.lineTo(project(pt))
    return line


def pen(rgb, size, dash=False):
    p = QPen(QColor(rgb), size)
    p.setCapStyle(ROUND)
    p.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    if dash:
        p.setStyle(Qt.PenStyle.DashLine)
    return p


def label(q, center, name, bg, fg, size=13, bold=True, margin=8):
    q.setFont(font(size, bold))
    w = min(
        q.window().width() - 6, q.fontMetrics().horizontalAdvance(name) + margin * 2
    )
    h = size + 14
    x = max(2, min(q.window().width() - 2 - w, center.x() - w / 2))
    rect = QRectF(
        x, max(2, min(q.window().height() - 26 - h, center.y() - h / 2)), w, h
    )
    q.setPen(Qt.PenStyle.NoPen)
    q.setBrush(QColor(bg))
    q.drawRoundedRect(rect, 7, 7)
    q.setPen(QColor(fg))
    q.drawText(
        rect,
        ALIGN,
        q.fontMetrics().elidedText(name, Qt.TextElideMode.ElideRight, int(w) - 6),
    )
    return rect


class View:
    night = False

    def __init__(self, plan, width, height, zoom=1.0, focus=ORIGIN):
        self.w, self.h, self.focus = width, height, focus
        self.geo = get_map(plan.city)
        self.plan = plan
        dx = max([abs(a.end[0]) for a in plan.axes] + [self.geo.radius * 1.08])
        dy = max([abs(a.end[1]) for a in plan.axes] + [self.geo.radius * 1.08])
        self.scale = max(0.1, min((width - 72) / 2 / dx, (height - 86) / 2 / dy)) * zoom
        self.scale_y = self.scale

    def to_screen(self, pt):
        return QPointF(
            self.w / 2 + (pt[0] - self.focus[0]) * self.scale,
            self.h / 2 - (pt[1] - self.focus[1]) * self.scale_y,
        )

    def to_local(self, pt):
        return self.focus[0] + (pt.x() - self.w / 2) / self.scale, self.focus[1] - (
            pt.y() - self.h / 2
        ) / self.scale_y

    def fill_zones(self, q):
        # Two passes approximate distance to the coloured paths on a coarse raster.
        w = min(self.w, 250)
        h = max(2, int(self.h * w / self.w))
        stride = w + 2
        size = stride * (h + 2)
        dist = [10**8] * size
        tags = bytearray(size)
        for i, axis in enumerate(self.plan.axes):
            pts = [self.to_screen(p) * (w / self.w) for p in axis.line]
            for a, b in zip(pts, pts[1:]):
                steps = max(1, int((b - a).manhattanLength()))
                for j in range(steps + 1):
                    p = a + (b - a) * (j / steps)
                    x, y = round(p.x()), round(p.y())
                    if 0 <= x < w and 0 <= y < h:
                        k = (y + 1) * stride + x + 1
                        dist[k] = 0
                        tags[k] = i + 1
        for step in (1, -1):
            moves = [
                (step, 3),
                (step * stride, 3),
                (step * stride - 1, 4),
                (step * stride + 1, 4),
            ]
            for y in range(1, h + 1) if step == 1 else range(h, 0, -1):
                for x in range(1, w + 1) if step == 1 else range(w, 0, -1):
                    k = y * stride + x
                    for move, cost in moves:
                        if dist[k - move] + cost < dist[k]:
                            dist[k] = dist[k - move] + cost
                            tags[k] = tags[k - move]
        tile = QImage(
            bytes(tags), stride, h + 2, stride, QImage.Format.Format_Indexed8
        ).copy()
        colors = ["#0b182f", *LIGHTS] if self.night else ["#EEF4F6", *PALETTE]
        tile.setColorTable([QColor(s).rgb() for s in colors])
        q.save()
        boundary = QPainterPath()
        if self.geo.outline:
            boundary = path(self.geo.outline, self.to_screen)
            boundary.closeSubpath()
        else:
            d = self.geo.radius * self.scale
            boundary.addEllipse(self.to_screen(ORIGIN), d, d)
        q.setClipPath(boundary)
        q.setOpacity(0.085 if self.night else 0.19)
        q.drawImage(QRectF(0, 0, self.w, self.h), tile, QRectF(1, 1, w, h))
        q.restore()
        q.setBrush(Qt.BrushStyle.NoBrush)
        q.setPen(
            pen(
                "#7e86b4ef" if self.night else "#7795A9",
                1.1 if self.night else 1.25,
                True,
            )
        )
        q.drawPath(boundary)

    def street_lines(self):
        classes = {}
        for kind, pts in self.geo.roads:
            category = kind if kind in MAJOR or kind in ("river", "rail") else "side"
            if category not in classes:
                classes[category] = QPainterPath()
            g = classes[category]
            g.moveTo(self.to_screen(pts[0]))
            for p in pts[1:]:
                g.lineTo(self.to_screen(p))
        return classes

    def base(self, q):
        q.fillRect(0, 0, self.w, self.h, QColor("#EFF4F6"))
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        classes = self.street_lines()
        for k in [
            "side",
            "rail",
            "river",
            "tertiary",
            "secondary",
            "primary",
            "trunk",
            "motorway",
        ]:
            if k in classes:
                if k in MAJOR:
                    q.setPen(pen("#CFDBE1", 1.7 + MAJOR[k] * 0.6))
                    q.drawPath(classes[k])
                q.setPen(
                    pen(
                        {"rail": "#A2ADB2", "river": "#72C7E4"}.get(k, "#FFFFFF"),
                        2.2 if k == "river" else 0.85 + MAJOR.get(k, 0) * 0.6,
                        k == "rail",
                    )
                )
                q.drawPath(classes[k])
        self.fill_zones(q)
        self.local_names(q)

    def local_names(self, q):
        q.setFont(font(11))
        occupied = set()
        reserved = []
        if self.night:
            reserved.append(QRectF(-36, -10, 72, 49).translated(self.to_screen(ORIGIN)))
            for axis in self.plan.axes:
                reserved.append(
                    QRectF(-20, -44, 40, 54).translated(self.to_screen(axis.end))
                )
                for a, b in zip(axis.line, axis.line[1:]):
                    extent = QRectF(self.to_screen(a), self.to_screen(b)).normalized()
                    reserved.append(extent.adjusted(-2, -2, 2, 2))
        for entries in self.geo.features.values():
            for feature in entries:
                if feature.kind not in LOCAL:
                    continue
                p = self.to_screen(feature.xy)
                cell = (int(p.x() / 86), int(p.y() / 32))
                if (
                    cell not in occupied
                    and 35 < p.x() < self.w - 35
                    and 25 < p.y() < self.h - 36
                ):
                    rect = QRectF(p.x() - 45, p.y() - 10, 90, 21)
                    if self.night:
                        width = q.fontMetrics().horizontalAdvance(feature.name[:14]) + 9
                        rect = QRectF(p.x() - width / 2, p.y() - 10, width, 21)
                        if any(rect.intersects(existing) for existing in reserved):
                            continue
                        reserved.insert(0, rect)
                        q.setPen(QColor("#08152b"))
                        q.drawText(rect.translated(0, 1), ALIGN, feature.name[:14])
                    occupied.add(cell)
                    q.setPen(QColor("#9fb7da" if self.night else "#4D697A"))
                    q.drawText(rect, ALIGN, feature.name[:14])

    def overlay(self, q, active=-1, selected=None, show_points=True):
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        q.setBrush(Qt.BrushStyle.NoBrush)
        for i, a in enumerate(self.plan.axes):
            line = path(a.line, self.to_screen)
            q.setPen(pen("#FFFFFF", 7 if active == i else 5.5))
            q.drawPath(line)
            q.setPen(pen(color(i), 4.8 if active == i else 3.25, a.inferred))
            q.drawPath(line)
        groups = Counter(
            (r.point, r.region) for r in self.plan.rows if r.point and not r.outside
        )
        names = self.plan.names
        if show_points:
            q.setPen(pen("white", 1.6))
            for (pt, name), count in sorted(groups.items(), key=lambda it: -it[1]):
                if active >= 0 and name != names[active]:
                    continue
                radius = 3.2 + min(5.0, math.log(count))
                q.setBrush(
                    QColor(color(names.index(name)) if name in names else "#C88124")
                )
                q.drawEllipse(self.to_screen(pt), radius, radius)
        q.setPen(pen("#FFFFFF", 2.5))
        q.setBrush(QColor(NAVY))
        cp = self.to_screen(ORIGIN)
        q.drawEllipse(cp, 6.5, 6.5)
        if 0 <= cp.x() <= self.w and 0 <= cp.y() <= self.h:
            label(q, cp + QPointF(0, 22), self.plan.name, NAVY, "white", 13)
        used = [cp + QPointF(0, 22)]
        for i, a in enumerate(self.plan.axes):
            end = self.to_screen(a.end)
            if (
                not (0 <= end.x() <= self.w and 0 <= end.y() <= self.h)
                or distance(a.end) < 0.01
            ):
                continue
            q.setPen(pen("white", 2))
            q.setBrush(QBrush(QColor(color(i))))
            q.drawEllipse(end, 6.0, 6.0)
            sign = 1 if end.x() >= self.w / 2 else -1
            pos = end + QPointF(0, -22)
            for dx, dy in [
                (0, -22),
                (0, 22),
                (66 * sign, 0),
                (75 * sign, -32),
                (-66 * sign, 0),
                (0, -52),
                (0, 52),
            ]:
                candidate = end + QPointF(dx, dy)
                if not (
                    40 < candidate.x() < self.w - 40
                    and 15 < candidate.y() < self.h - 38
                ):
                    continue
                if not any(
                    abs(candidate.y() - p.y()) < 30 and abs(candidate.x() - p.x()) < 103
                    for p in used
                ):
                    pos = candidate
                    break
            used.append(pos)
            label(q, pos, a.name, color(i), "white", 13)
        if selected and selected.point:
            point = self.to_screen(selected.point)
            q.setBrush(QColor("#FFCB57"))
            q.setPen(pen(NAVY, 3.5))
            q.drawEllipse(point, 8.0, 8.0)
            label(
                q,
                point + QPointF(0, -26),
                selected.place or selected.region,
                NAVY,
                "white",
            )
        label(q, QPointF(self.w - 30, 22), "↑ N", "#EAFFFFFF", NAVY, 12)
        self.attribution(q)

    def attribution(self, q):
        q.setFont(font(11))
        q.fillRect(
            0,
            self.h - 23,
            self.w,
            23,
            QColor("#de08142a" if self.night else "#EFFFFFFF"),
        )
        q.setPen(QColor("#afc9ed" if self.night else "#405D71"))
        q.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        q.drawText(
            QRectF(7, self.h - 23, self.w - 14, 23),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            "© OpenStreetMap contributors  ·  openstreetmap.org/copyright"
            if self.w > 355
            else "© OpenStreetMap contributors",
        )
        if self.w > 515:
            unit = min(
                [
                    v
                    for v in (0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50)
                    if v * self.scale >= 30
                ]
                or [50]
            )
            q.drawText(
                QRectF(self.w - 185, self.h - 23, 88, 23),
                ALIGN,
                fa(unit) + tr(" کیلومتر"),
            )
            q.setPen(pen("#bfddff" if self.night else NAVY, 2.5))
            q.drawLine(
                QPointF(self.w - 14 - unit * self.scale, self.h - 12),
                QPointF(self.w - 14, self.h - 12),
            )


class StreetView(View):
    """Interactive night map. Both local geometry and online tiles use the same projection."""

    night = True

    def __init__(self, plan, width, height, zoom, focus, tilted):
        super().__init__(plan, width, height)
        radius = self.geo.radius * 0.82
        # Fit asymmetric routes as a group. Keep north at the top in both views.
        xs = [a.end[0] for a in plan.axes] + [-radius, radius]
        ys = [a.end[1] for a in plan.axes] + [-radius, radius]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        self.focus = (focus[0] + (x0 + x1) / 2, focus[1] + (y0 + y1) / 2)
        pitch = max(0.48, min(0.75, height / width * 1.19)) if tilted else 1.0
        self.scale = (
            max(0.1, min((width - 110) / (x1 - x0), (height - 100) / (y1 - y0) / pitch))
            * zoom
        )
        self.scale_y = self.scale * pitch
        self.pin_scale = 0.76 if height < 320 or len(plan.axes) > 9 else 1.0
        self.labels = {}
        self.tilted = tilted

    def building_shapes(self, db):
        # Footprints are grouped by the first vertex's 0.01 degree cell, with one cell of padding.
        city = self.plan.city
        lon0, lat0 = city.coords(self.to_local(QPointF(0, self.h)))
        lon1, lat1 = city.coords(self.to_local(QPointF(self.w, 0)))
        y0, y1 = int(lat0 * 100) - 1, int(lat1 * 100) + 1
        roofs = QPainterPath()
        roofs.setFillRule(Qt.FillRule.WindingFill)
        for x in range(int(lon0 * 100) - 1, int(lon1 * 100) + 2):
            for (compressed,) in db.execute(
                "SELECT g FROM blocks WHERE x=? AND y BETWEEN ? AND ?", (x, y0, y1)
            ):
                data = memoryview(zlib.decompress(compressed))
                offset = 0
                while offset < len(data):
                    (count,) = struct.unpack_from("<H", data, offset)
                    offset += 2
                    points = struct.iter_unpack(
                        "<ii", data[offset : offset + count * 8]
                    )
                    offset += count * 8
                    a, b = next(points)
                    start = self.to_screen(city.xy(a / 100000, b / 100000))
                    if not (
                        -50 < start.x() < self.w + 50 and -50 < start.y() < self.h + 50
                    ):
                        continue
                    roofs.moveTo(start)
                    for a, b in points:
                        roofs.lineTo(self.to_screen(city.xy(a / 100000, b / 100000)))
                    roofs.closeSubpath()
        return roofs

    def draw_buildings(self, q):
        layer = ROOT / "buildings.db"
        if not self.buildings_available or self.scale < 68 or not layer.is_file():
            return
        with closing(sqlite3.connect(layer.as_uri() + "?mode=ro", uri=True)) as db:
            shapes = self.building_shapes(db)
        # The short offset is a visual shadow; the source does not provide measured heights.
        q.save()
        if self.tilted:
            q.fillPath(shapes, QColor("#060d21"))
            q.translate(0, -min(4, self.scale * 0.006))
        q.setPen(pen("#567ba7", 0.5))
        q.setBrush(QColor("#284971"))
        q.drawPath(shapes)
        q.restore()

    def base(self, q, tiles=None, buildings=True):
        self.buildings_available = buildings
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(0, 0, self.w, self.h)
        q.fillRect(rect, QColor("#081328"))
        glow(q, QPointF(self.w * 0.32, self.h * 0.42), self.w * 0.57, "#20558f", 78)
        glow(q, QPointF(self.w * 0.76, self.h * 0.88), self.w * 0.47, "#4132ac", 65)
        q.setPen(pen("#1b6487c2", 0.7))
        for x in range(-self.h, self.w + self.h, 58):
            q.drawLine(x, 0, x + self.h, self.h)
            q.drawLine(x, 0, x - self.h, self.h)
        if not tiles:
            try:
                self.draw_buildings(q)
            except (sqlite3.DatabaseError, zlib.error, struct.error, StopIteration):
                self.buildings_available = False
        classes = self.street_lines()
        for kind in (
            "side",
            "rail",
            "river",
            "tertiary",
            "secondary",
            "primary",
            "trunk",
            "motorway",
        ):
            if kind not in classes:
                continue
            level = MAJOR.get(kind, 0)
            width = 0.84 + level * 0.39 if kind != "river" else 2.35
            if level:
                q.setPen(pen("#b0091427", width + 1.7))
                q.drawPath(classes[kind])
            rgb = {"side": "#2c4c77", "rail": "#586787", "river": "#1670a2"}.get(
                kind, "#45648c" if level <= 2 else "#4e78ac"
            )
            q.setPen(pen(rgb, width, kind == "rail"))
            q.drawPath(classes[kind])
        if tiles:
            q.save()
            q.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            q.setOpacity(0.75)
            tiles(q, self)
            q.restore()
        self.fill_zones(q)
        shade = QRadialGradient(rect.center(), self.w * 0.63)
        shade.setColorAt(0, QColor("#00061328"))
        shade.setColorAt(0.45, QColor("#0f061129"))
        shade.setColorAt(1, QColor("#ad060e21"))
        q.fillRect(rect, shade)
        if not tiles:
            self.local_names(q)

    def draw_routes(self, q, active):
        q.setBrush(Qt.BrushStyle.NoBrush)
        for i in sorted(range(len(self.plan.axes)), key=lambda j: j == active):
            a = self.plan.axes[i]
            rgb = light(i)
            line = path(a.line, self.to_screen)
            q.setOpacity(0.33 if active >= 0 and active != i else 1.0)
            for width, alpha in [
                (21, 12),
                (12, 24),
                (7, 49),
                (3.8 if i == active else 2.65, 255),
            ]:
                q.setPen(pen(tint(rgb, alpha), width, a.inferred and alpha == 255))
                q.drawPath(line)
            if not a.inferred:
                q.setPen(pen("#9bf2fbff", 1.15 if i == active else 0.7))
                q.drawPath(line)
        q.setOpacity(1.0)

    def draw_points(self, q, rows):
        names = self.plan.names
        groups = Counter((r.point, r.region) for r in rows if r.point and not r.outside)
        for (xy, name), count in groups.most_common():
            c = light(names.index(name)) if name in names else "#ffc165"
            pt = self.to_screen(xy)
            rad = 3.1 + min(5.0, math.log(count))
            glow(q, pt, rad * 3.3, c, 140)
            q.setPen(pen(c, 1.7))
            q.setBrush(QColor("#ecfaff"))
            q.drawEllipse(pt, rad, rad)

    def route_label(self, q, at, name, rgb, used):
        q.setFont(font(13, True))
        w = min(176, q.fontMetrics().horizontalAdvance(name) + 18)
        dx = w * 0.5 + 18
        dx = dx if at.x() > self.w / 2 else -dx
        for x, y in [
            (dx, -19),
            (-dx, -19),
            (0, 21),
            (0, -55),
            (dx, 19),
            (-dx, 19),
            (dx, -52),
            (-dx, -52),
        ]:
            r = QRectF(at.x() + x - w / 2, at.y() + y - 13, w, 26)
            if (
                r.left() < 4
                or r.right() > self.w - 4
                or r.top() < 3
                or r.bottom() > self.h - 26
            ):
                continue
            if any(r.adjusted(-3, -2, 3, 2).intersects(prev) for prev in used):
                continue
            q.setBrush(QColor("#f00c1a34"))
            q.setPen(pen(tint(rgb, 165), 1))
            q.drawRoundedRect(r, 8, 8)
            q.setPen(QColor(rgb).lighter(115))
            q.drawText(
                r,
                ALIGN,
                q.fontMetrics().elidedText(name, Qt.TextElideMode.ElideRight, w - 10),
            )
            used.append(r)
            return r

    def callout(self, q, point, title, detail, status, rgb):
        width = 182
        x = (
            point.x() + 24
            if point.x() + width + 29 < self.w
            else point.x() - width - 24
        )
        y = min(self.h - 114, max(5, point.y() - 73))
        box = QRectF(max(5, x), y, width, 86)
        q.setPen(Qt.PenStyle.NoPen)
        q.setBrush(QColor("#73060c1a"))
        q.drawRoundedRect(box.translated(0, 4), 13, 13)
        q.setPen(pen(tint(rgb, 156), 1.15))
        q.setBrush(gradient(box, "#172a4c", "#0c162e"))
        q.drawRoundedRect(box, 13, 13)
        align = (
            Qt.AlignmentFlag.AlignAbsolute
            | Qt.AlignmentFlag.AlignRight
            | Qt.AlignmentFlag.AlignVCenter
        )
        for i, (line, clr) in enumerate(
            ((title, "#ffffff"), (detail, "#bdd0eb"), (status, rgb))
        ):
            q.setFont(font(14 if not i else 12, i != 1))
            q.setPen(QColor(clr))
            text = q.fontMetrics().elidedText(
                line, Qt.TextElideMode.ElideRight, width - 24
            )
            q.drawText(
                QRectF(box.left() + 10, y + 7 + i * 24, width - 22, 23), align, text
            )

    def overlay(self, q, active, selected, rows, hover):
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.draw_routes(q, active)
        self.draw_points(q, rows)
        cp = self.to_screen(ORIGIN)
        used = []
        if 0 <= cp.x() <= self.w and 0 <= cp.y() <= self.h - 23:
            glow(q, cp, 21, "#63f8ff", 210)
            q.setPen(pen("#b5f9ff", 2))
            q.setBrush(QColor("#138df9"))
            q.drawEllipse(cp, 5.8, 5.8)
            used.append(
                label(q, cp + QPointF(0, 22), self.plan.name, "#eb0b1832", "white", 13)
            )
        self.labels.clear()
        markers = []
        for i, axis in enumerate(self.plan.axes):
            at = self.to_screen(axis.end)
            if (
                0 <= at.x() <= self.w
                and 0 <= at.y() <= self.h - 23
                and distance(axis.end) > 0.01
            ):
                markers.append((i, at))
                used.append(
                    QRectF(
                        at.x() - 11,
                        at.y() - 35 * self.pin_scale,
                        22,
                        35 * self.pin_scale,
                    )
                )
        for i, at in sorted(markers, key=lambda pair: pair[0] != active):
            q.setOpacity(0.58 if active >= 0 and active != i else 1.0)
            pin(q, at, light(i), self.pin_scale)
            r = self.route_label(q, at, self.plan.axes[i].name, light(i), used)
            if r:
                self.labels[i] = r
        q.setOpacity(1.0)
        if 0 <= hover < len(self.plan.axes):
            axis = self.plan.axes[hover]
            members = [r for r in self.plan.rows if r.region == axis.name]
            self.callout(
                q,
                self.to_screen(axis.end),
                axis.name,
                tr(
                    "{p0} مشتری  •  {p1} بازبینی",
                    p0=fa(len(members)),
                    p1=fa(sum(r.review for r in members)),
                ),
                tr("محور تقریبی" if axis.inferred else "برای فیلتر کلیک کنید"),
                light(hover),
            )
        elif selected and selected.point:
            pt = self.to_screen(selected.point)
            if 0 <= pt.x() <= self.w and 0 <= pt.y() <= self.h - 23:
                glow(q, pt, 21, "#ffcc64", 190)
                q.setBrush(QColor("#ffb137"))
                q.setPen(pen("white", 2))
                q.drawEllipse(pt, 6.5, 6.5)
                name = selected.place or selected.region
                self.callout(
                    q,
                    pt,
                    name,
                    tr("ردیف ") + fa(selected.num) + "  •  " + tr(selected.region),
                    tr(selected.status),
                    "#ffbf76" if selected.review else "#5de4ff",
                )
        label(q, QPointF(self.w - 27, 21), "↑ N", "#d911203d", "#c5e1ff", 12)
        self.attribution(q)

    def hit_route(self, pos):
        for i, r in self.labels.items():
            if r.contains(pos):
                return i
        for i, axis in enumerate(self.plan.axes):
            d = pos - self.to_screen(axis.end)
            if abs(d.x()) <= 14 and -37 * self.pin_scale <= d.y() <= 8:
                return i
        return -1


def report_map(plan):
    view = View(plan, 860, 580)
    img = QImage(860, 580, QImage.Format.Format_RGB32)
    q = QPainter(img)
    try:
        view.base(q)
        view.overlay(q)
    finally:
        q.end()
    result = QByteArray()
    out = QBuffer(result)
    out.open(QIODevice.OpenModeFlag.WriteOnly)
    if not img.save(out, "PNG"):
        raise ValueError(tr("ذخیرهٔ نقشه ناموفق بود."))
    out.close()
    return bytes(result)


def night_tile(image):
    # Recolour the decoded tile locally. Keep the HTTP cache in its original format.
    gray = image.convertToFormat(QImage.Format.Format_Grayscale8)
    indexed = QImage(
        gray.constBits(),
        gray.width(),
        gray.height(),
        gray.bytesPerLine(),
        QImage.Format.Format_Indexed8,
    ).copy()
    palette = []
    for i in range(256):
        # Light roads, dark blocks and high contrast place names.
        level = max(0.0, (224 - i) / 224) * 0.98 + max(0.0, (i - 235) / 20) * 0.59
        palette.append(
            QColor(
                10 + int(level * 163), 24 + int(level * 181), 49 + int(level * 204)
            ).rgb()
        )
    indexed.setColorTable(palette)
    return indexed.convertToFormat(QImage.Format.Format_RGB32)


class MapWidget(QWidget):
    filtered = Signal(int)
    adjusted = Signal(int, tuple)
    marked = Signal(tuple)
    area = Signal(tuple, tuple)
    info = Signal(str)

    def __init__(self):
        super().__init__()
        self.plan = self.view = self.selected = self.layer = None
        self.zoom, self.focus = 1.0, ORIGIN
        self.active = -1
        self.hover = -1
        self.setMouseTracking(True)
        self.tilted = True
        self.visible_rows = []
        self.marking = self.online = False
        self.start = self.corner = None
        self.drag_delta = QPointF()
        self.buildings_available = True
        self.drag = -1
        self.tiles, self.pending, self.failed = {}, set(), set()
        self.network = QNetworkAccessManager(self)
        cache = QNetworkDiskCache(self.network)
        cache.setCacheDirectory(
            QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.CacheLocation
            )
            + "/osm"
        )
        cache.setMaximumCacheSize(100 * 1024 * 1024)
        self.network.setCache(cache)
        self.setMinimumSize(310, 220)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.debounce = QTimer(self)
        self.debounce.setSingleShot(True)
        self.debounce.timeout.connect(self.reload)

    def show_plan(self, plan):
        self.plan, self.selected, self.view = plan, None, None
        self.visible_rows = plan.rows
        self.active, self.marking = -1, False
        self.start = self.corner = None
        self.home()

    def home(self):
        self.zoom, self.focus = 1.0, ORIGIN
        self.reload()

    def reload(self):
        self.layer = None
        self.hover = -1
        self.update()

    def resizeEvent(self, event):
        self.layer = None
        if self.online:
            self.debounce.start(240)

    def paintEvent(self, event):
        q = QPainter(self)
        try:
            if not self.plan or not self.plan.city:
                q.fillRect(self.rect(), QColor("#09152c"))
                q.setPen(QColor("#b7cdec"))
                q.drawText(
                    self.rect(),
                    ALIGN | Qt.TextFlag.TextWordWrap,
                    tr("شهر روی نقشه پیدا نشد. شهر و استان را بررسی کنید."),
                )
                return
            if self.layer is None:
                self.view = StreetView(
                    self.plan,
                    self.width(),
                    self.height(),
                    self.zoom,
                    self.focus,
                    self.tilted,
                )
                self.layer = QImage(self.size(), QImage.Format.Format_RGB32)
                painter = QPainter(self.layer)
                try:
                    self.view.base(
                        painter,
                        self.draw_tiles if self.online else None,
                        self.buildings_available,
                    )
                    if self.buildings_available and not self.view.buildings_available:
                        self.buildings_available = False
                        self.info.emit(
                            tr(
                                "لایهٔ ساختمان‌ها خوانده نشد. فایل buildings.db را بررسی کنید."
                            )
                        )
                finally:
                    painter.end()
            q.setRenderHint(QPainter.RenderHint.Antialiasing)
            clip = QPainterPath()
            clip.addRoundedRect(QRectF(self.rect()), 11, 11)
            q.setClipPath(clip)
            panning = (
                self.start is not None
                and self.corner is None
                and self.drag < 0
                and not self.marking
            )
            if panning:
                q.save()
                q.fillRect(self.rect(), QColor("#081328"))
                q.translate(self.drag_delta)
            q.drawImage(0, 0, self.layer)
            self.view.overlay(
                q, self.active, self.selected, self.visible_rows, self.hover
            )
            if panning:
                q.restore()
            elif (
                self.start is not None
                and self.drag >= 0
                and self.corner is None
                and not self.marking
                and self.drag_delta.manhattanLength() >= 6
            ):
                old = self.view.to_screen(self.plan.axes[self.drag].end)
                q.setPen(pen(light(self.drag), 2, True))
                q.drawLine(old, old + self.drag_delta)
                pin(q, old + self.drag_delta, light(self.drag), self.view.pin_scale)
            if self.start is not None and self.corner is not None:
                q.setPen(pen("#55e6ff", 1.8, True))
                q.setBrush(QColor("#322bbaf9"))
                q.drawRect(QRectF(self.start, self.corner).normalized())
        finally:
            q.end()

    def toggle_online(self, on):
        self.debounce.stop()
        self.online = on
        self.failed.clear()
        self.reload()

    def toggle_tilt(self, on):
        self.tilted = on
        self.reload()

    def draw_tiles(self, q, v):
        lon, lat = v.plan.city.coords(v.focus)
        circumference = 40075 * math.cos(math.radians(lat))
        z = min(17, max(5, round(math.log2(v.scale * circumference / 256))))
        n = 2**z
        px = circumference / n * v.scale
        py = circumference / n * v.scale_y
        x0 = n * (lon + 180) / 360 - v.w / (2 * px)
        y0 = n * (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 - v.h / (
            2 * py
        )
        if len(self.tiles) > 160:
            self.tiles.clear()
        for x in range(int(x0), math.ceil(x0 + v.w / px)):
            for y in range(int(y0), math.ceil(y0 + v.h / py)):
                id_ = f"{z}/{x}/{y}.png"
                if id_ in self.tiles:
                    q.drawImage(
                        QRectF((x - x0) * px, (y - y0) * py, px + 0.5, py + 0.5),
                        self.tiles[id_],
                    )
                elif (
                    id_ not in self.pending | self.failed
                    and not self.debounce.isActive()
                ):
                    self.pending.add(id_)
                    request = QNetworkRequest(
                        QUrl("https://tile.openstreetmap.org/" + id_)
                    )
                    request.setRawHeader(
                        b"User-Agent", b"RahYar-Iran-Sales-Desktop/1.3 (Qt; Windows)"
                    )
                    request.setTransferTimeout(12000)
                    reply = self.network.get(request)
                    reply.finished.connect(lambda t=id_, r=reply: self.received(t, r))

    def received(self, id_, reply):
        self.pending.discard(id_)
        image = (
            QImage.fromData(reply.readAll(), "PNG")
            if reply.error() == QNetworkReply.NetworkError.NoError
            else QImage()
        )
        reply.deleteLater()
        if image.isNull():
            self.failed.add(id_)
            self.info.emit(
                tr("بخشی از نقشهٔ آنلاین بارگذاری نشد. نقشهٔ محلی در دسترس است.")
            )
        else:
            self.tiles[id_] = night_tile(image)
        if self.online and not self.pending:
            self.reload()

    def wheelEvent(self, event):
        self.change_zoom(
            1.3 if event.angleDelta().y() > 0 else 1 / 1.3, event.position()
        )

    def change_zoom(self, factor, anchor=None):
        previous = self.zoom
        self.zoom = max(0.25, min(self.zoom * factor, 16.0))
        if anchor is not None and self.view:
            point = self.view.to_local(anchor)
            self.focus = tuple(
                offset + (coord - center) * (1 - previous / self.zoom)
                for offset, coord, center in zip(self.focus, point, self.view.focus)
            )
        if self.online:
            self.debounce.start(280)
        self.reload()

    def mousePressEvent(self, event):
        if (
            not self.view
            or not self.plan
            or not self.plan.city
            or event.button() != Qt.MouseButton.LeftButton
        ):
            return
        self.start = event.position()
        self.drag_delta = QPointF()
        self.corner = (
            self.start
            if event.modifiers() & Qt.KeyboardModifier.ShiftModifier
            else None
        )
        self.drag = self.view.hit_route(self.start)
        self.hover = -1
        self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def leaveEvent(self, event):
        self.hover = -1
        self.update()
        super().leaveEvent(event)

    def mouseMoveEvent(self, event):
        if self.corner is not None:
            self.corner = event.position()
            self.update()
        elif self.start is not None and not self.marking:
            self.drag_delta = event.position() - self.start
            self.update()
        elif self.view and not self.marking and self.start is None:
            hover = self.view.hit_route(event.position())
            if self.hover != hover:
                self.hover = hover
                self.setCursor(
                    Qt.CursorShape.PointingHandCursor
                    if hover >= 0
                    else Qt.CursorShape.OpenHandCursor
                )
                self.update()

    def mouseReleaseEvent(self, event):
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        if self.start is None:
            return
        pos = event.position()
        point = self.view.to_local(pos)
        delta = pos - self.start
        start = self.view.to_local(self.start)
        self.start = None
        self.update()
        if self.corner is not None:
            self.corner = None
            self.update()
            self.area.emit(start, point)
        elif self.marking:
            self.marking = False
            self.marked.emit(point)
        elif delta.manhattanLength() < 6:
            self.filtered.emit(
                self.drag if self.drag >= 0 else nearest(self.plan.axes, point)
            )
        elif self.drag >= 0:
            end = self.view.to_screen(self.plan.axes[self.drag].end)
            self.adjusted.emit(self.drag, self.view.to_local(end + delta))
        else:
            self.focus = (
                self.focus[0] - delta.x() / self.view.scale,
                self.focus[1] + delta.y() / self.view.scale_y,
            )
            self.reload()
