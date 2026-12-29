"""Reusable native widgets and dialogs for the Persian Windows application."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPixmap,
    QPolygonF,
    QPainterPath,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QSizePolicy,
)
from openpyxl.utils import get_column_letter

from .core import CHOICES, OUT, PENDING
from .geo import boundaries, cities, provinces
from .graphics import gradient, glow, tint
from .i18n import is_english, tr
from .lighting import INSET, Panel
from .maps import ALIGN, font, label, pen
from .source import fa, FIELDS, Mapping, sheet_header, key, text

CSS = """
QMainWindow {background:qlineargradient(x1:.2,y1:0,x2:.62,y2:1,stop:0 #0b1225,stop:.4 #050a19,stop:.72 #040717,stop:1 #060917);}
QDialog,QMessageBox {background:qlineargradient(x1:.1,y1:0,x2:.72,y2:1,stop:0 #172443,stop:.46 #10192e,stop:1 #0d1125);}
QWidget { color:#eff3ff; font-size:14px; }
QLabel { background:transparent; }
QLabel#muted {color:#a9b6d1; font-size:13px;}
QLabel#title {font-weight:bold;font-size:22px;}
QLabel#big {font-weight:bold;font-size:27px;color:#f5fbff;}
QLabel#subtitle {font-weight:bold; font-size:17px;}
QLabel#notice {color:#ffce8c; background:#382b32; border-radius:8px; padding:6px 12px;}
QLabel#status {color:#73deff;background:#112f4c;border:1px solid #23517a;border-radius:8px;padding:5px 10px;}
QPushButton {background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #1d2a49,stop:1 #151f3b); color:#e0e7f9; border:1px solid #303e60; border-radius:9px; font-weight:bold; padding:6px 12px; min-height:22px;}
QPushButton:hover {background:#233d65;border-color:#4b8fd1;}
QPushButton:pressed {background:#102751;}
QPushButton#primary {background:qlineargradient(x1:1,y1:0,x2:0,y2:1,stop:0 #138ad4,stop:.42 #0b5cb1,stop:1 #2345a7);color:white;border:1px solid #346fc2;}
QPushButton#primary:hover {background:#137de4;border-color:#70deff;}
QPushButton#violet {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #362f78,stop:.46 #292854,stop:1 #242657);color:#ecebff;border-color:#4c458b;}
QPushButton#violet:hover {background:#4f3e93;}
QPushButton#nav,QPushButton#rail {border:1px solid transparent;font-weight:normal;background:transparent;color:#c4cde3;text-align:left;padding:7px 10px;}
QPushButton#nav[compact="true"] {padding:4px 10px;}
QPushButton#rail {padding:7px 0px; text-align:center;}
QPushButton#nav:hover,QPushButton#rail:hover {background:#192c4b;color:white;}
QPushButton#nav:checked,QPushButton#rail:checked {background:qlineargradient(x1:1,y1:0,x2:0,y2:0,stop:0 #1199e4,stop:.21 #0b70c3,stop:.62 #0a519e,stop:1 #0c3670);color:white;border:1px solid #1961ab;font-weight:bold;}
QPushButton#link {background:transparent;color:#64d5ff;border:0;padding:4px;}
QPushButton#link:hover {background:#133350;}
QPushButton#small {font-size:13px;min-height:20px;padding:3px 8px;}
QPushButton#tool {padding:3px;min-height:22px;min-width:22px;border-color:#2a3958;border-radius:9px;background:#121d36;}
QPushButton#tool:hover {background:#1d3358;border-color:#4c7cb8;}
QPushButton#tool:checked {background:#162f55;border-color:#2f63a3;}
QPushButton:disabled,QComboBox:disabled,QPushButton#primary:disabled,QPushButton#nav:disabled,QPushButton#rail:disabled {background:#121e35;color:#7586a5;border-color:#233453;}
QLineEdit,QComboBox,QSpinBox,QPlainTextEdit {background:#0e172e; border:1px solid #2a3857;border-radius:10px;padding:5px 9px;min-height:23px;selection-background-color:#195797;selection-color:white;}
QComboBox::drop-down {border:none;width:25px;}
QLineEdit:focus,QComboBox:focus,QSpinBox:focus,QPlainTextEdit:focus,QPushButton:focus {border:1px solid #419feb;}
QComboBox QAbstractItemView,QMenu {background:#142442;color:#f2f7ff;selection-background-color:#185193;selection-color:white;outline:none;border:1px solid #375787;}
QTableWidget {background:#0d152a;alternate-background-color:#111c34; gridline-color:#222e4b; border:1px solid #243152;border-radius:11px; outline:none;selection-background-color:#263d65;selection-color:white;}
QHeaderView {background:#141f3a;border:0;}
QHeaderView::section {background:#15213c;color:#b8c6df;border:0;padding:5px 3px; font-size:13px; font-weight:bold;}
QTableWidget::item {padding:3px;border-bottom:1px solid #1a2540;}
QTableWidget#routes,QTableWidget#routes QHeaderView,QTableWidget#routes QHeaderView::section {background:transparent;alternate-background-color:transparent;border:0;}
QTableWidget::item:hover {background:#1b2b4a;}
QTableWidget::item:selected {background:#263d65;color:#ffffff;}
QCheckBox { spacing:7px; }
QCheckBox::indicator:unchecked {background:#0b182e; border:1px solid #597299; border-radius:4px;width:14px;height:14px;}
QCheckBox::indicator:unchecked:hover {border-color:#5ccfff;}
QScrollBar:vertical {background:#0e172f;width:9px;border:0;}
QScrollBar::handle:vertical {background:#344975;border:2px solid #0e172f;border-radius:3px;min-height:25px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0;}
QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical {background:transparent;}
QToolTip {background:#172444;color:#edf6ff;padding:6px;border:1px solid #456293;}
QSplitter::handle {background:transparent;}
QSplitter::handle:hover {background:#233859;}
QProgressBar {border:0;background:#213356;border-radius:3px;}
QProgressBar::chunk {background:#34d8ff;border-radius:3px;}
"""


def stack(widget=None, margin=0, spacing=10):
    box = QVBoxLayout(widget)
    box.setContentsMargins(margin, margin, margin, margin)
    box.setSpacing(spacing)
    return box


def bar(*items, gap=8):
    b = QHBoxLayout()
    b.setSpacing(gap)
    b.setContentsMargins(0, 0, 0, 0)
    for item in items:
        if isinstance(item, int):
            b.addStretch(item)
        elif isinstance(item, QWidget):
            b.addWidget(item)
        else:
            b.addLayout(item)
    return b


def title(s, kind="", wrap=False):
    lbl = QLabel(tr(s))
    lbl.setTextFormat(Qt.TextFormat.PlainText)
    lbl.setObjectName(kind)
    lbl.setWordWrap(wrap)
    return lbl


def button(name, fn=None, kind=""):
    w = QPushButton(tr(name))
    w.setObjectName(kind)
    w.setCursor(Qt.CursorShape.PointingHandCursor)
    w.setAutoDefault(False)
    if fn:
        w.clicked.connect(fn)
    return w


def panel(kind, phase, margin=12, gap=8):
    frame = Panel(kind, phase)
    return frame, stack(frame, margin + INSET, gap)


class DropDown(QComboBox):
    """Translate option labels without changing the values used for saved decisions."""

    def addItem(self, text, userData=None):
        super().addItem(tr(text), text if userData is None else userData)

    def addItems(self, texts):
        for option in texts:
            self.addItem(option)

    def setItemText(self, index, text):
        self.setItemData(index, text)
        super().setItemText(index, tr(text))

    def setCurrentText(self, text):
        index = self.findData(text)
        if index >= 0:
            self.setCurrentIndex(index)
        else:
            super().setCurrentText(tr(text))

    def currentValue(self):
        return self.currentData() if self.currentIndex() >= 0 else ""

    def paintEvent(self, event):
        super().paintEvent(event)
        q = QPainter(self)
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        q.setPen(pen("#95bce9", 1.7))
        m = self.height() / 2
        x = self.width() - 14 if is_english() else 14
        q.drawPolyline(
            QPolygonF([QPointF(x - 4, m - 2), QPointF(x, m + 2), QPointF(x + 4, m - 2)])
        )
        q.end()


def combo(options=()):
    w = DropDown()
    w.addItems(options)
    w.setSizeAdjustPolicy(
        QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
    )
    w.setMinimumContentsLength(7)
    w.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    return w


def table(headers, widths):
    w = QTableWidget(0, len(headers))
    w.setHorizontalHeaderLabels([tr(s) for s in headers])
    w.setAlternatingRowColors(True)
    w.setShowGrid(False)
    w.verticalHeader().setVisible(False)
    w.verticalHeader().setDefaultSectionSize(40)
    w.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    w.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    w.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
    w.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    for i, width in enumerate(widths):
        if width:
            w.setColumnWidth(i, width)
        else:
            w.horizontalHeader().setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch)
    return w


def cell(tbl, i, j, s, fg=None, bg=None):
    item = QTableWidgetItem(str(s))
    item.setToolTip(str(s))
    item.setTextAlignment(
        ALIGN
        if len(str(s)) < 23
        else Qt.AlignmentFlag.AlignAbsolute
        | (Qt.AlignmentFlag.AlignLeft if is_english() else Qt.AlignmentFlag.AlignRight)
        | Qt.AlignmentFlag.AlignVCenter
    )
    if fg:
        item.setForeground(QColor(fg))
    if bg:
        item.setBackground(QColor(bg))
    tbl.setItem(i, j, item)
    return item


def logo(size):
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    q = QPainter(pm)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    q.scale(size / 64, size / 64)
    q.setPen(Qt.PenStyle.NoPen)
    q.setBrush(gradient(QRectF(0, 0, 64, 64), "#21c9fb", "#4047e2"))
    q.drawRoundedRect(QRectF(1, 1, 62, 62), 17, 17)
    q.setPen(pen("white", 5))
    q.drawPolyline(
        QPolygonF([QPointF(15, 45), QPointF(26, 28), QPointF(38, 37), QPointF(49, 17)])
    )
    q.setPen(pen("white", 2))
    for x, y in [(15, 45), (49, 17)]:
        q.setBrush(QColor("#51f0ff"))
        q.drawEllipse(QPointF(x, y), 5.5, 5.5)
    q.end()
    return pm


class Country(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(300, 220)
        self.polygons = [(n, p) for k, n, p in boundaries() if k == "p"]
        self.places = [(c.lon, c.lat) for group in cities().values() for c in group]
        self.province_names = sorted({name for name, _ in self.polygons})
        self.province_labels = {}
        self.province_points = {}
        self.map_cache = None
        self.map_cache_key = None
        self.setToolTip(
            tr(
                "نقشهٔ محلی هر ۳۱ استان ایران را در بر می‌گیرد؛ کیفیت داده‌ها در هر محل متفاوت است."
            )
        )

    @staticmethod
    def inside_point(shape):
        bounds = shape.boundingRect()
        center = bounds.center()
        if shape.containsPoint(center, Qt.FillRule.OddEvenFill):
            return center
        candidates = [
            QPointF(
                bounds.left() + bounds.width() * x / 8,
                bounds.top() + bounds.height() * y / 8,
            )
            for x in range(1, 8)
            for y in range(1, 8)
        ]
        inside = [
            p for p in candidates if shape.containsPoint(p, Qt.FillRule.OddEvenFill)
        ]
        return (
            min(inside, key=lambda p: (p - center).manhattanLength())
            if inside
            else shape[0]
        )

    @staticmethod
    def label_box(q, point, name, width, height, occupied):
        size = 12 if width > 650 else 10
        q.setFont(font(size, True))
        text_width = q.fontMetrics().horizontalAdvance(name) + 12
        text_height = size + 14
        candidates = []
        for radius in (18, 32, 48, 66):
            for dx, dy in (
                (0, -1),
                (0, 1),
                (-1, 0),
                (1, 0),
                (-1, -1),
                (1, 1),
                (-1, 1),
                (1, -1),
            ):
                x = min(
                    width - text_width - 3,
                    max(3, point.x() + dx * radius - text_width / 2),
                )
                y = min(
                    height - text_height - 28,
                    max(3, point.y() + dy * radius - text_height / 2),
                )
                box = QRectF(x, y, text_width, text_height)
                overlap = sum(
                    box.intersected(other).width() * box.intersected(other).height()
                    for other in occupied
                    if box.intersects(other)
                )
                candidates.append((overlap * 100 + radius, box))
        return min(candidates, key=lambda item: item[0])[1], size

    def mark_provinces(self, q, shapes, palette, width, height):
        largest = {}
        for name, shape in shapes:
            points = list(shape)
            area = abs(
                sum(
                    a.x() * b.y() - b.x() * a.y()
                    for a, b in zip(points, points[1:] + points[:1])
                )
            )
            if name not in largest or area > largest[name][0]:
                largest[name] = area, shape
        centers = {
            name: self.inside_point(shape) for name, (_, shape) in largest.items()
        }
        self.province_points = centers
        self.province_labels.clear()
        occupied = [QRectF(p.x() - 5, p.y() - 5, 10, 10) for p in centers.values()]
        for name in self.province_names:
            point, c = centers[name], palette[name]
            glow(q, point, 13 if width > 500 else 9, c, 150)
            q.setPen(pen("#cef5ff", 1.2))
            q.setBrush(QColor(c))
            q.drawEllipse(point, 3.2, 3.2)
            if width < 460 or height < 370:
                continue
            box, size = self.label_box(q, point, name, width, height, occupied)
            if (box.center() - point).manhattanLength() > 26:
                q.setPen(pen(tint(c, 100), 0.8))
                q.drawLine(point, box.center())
            placed = label(
                q, box.center(), name, "#e50b1934", "#d8edff", size, margin=6
            )
            occupied.append(placed.adjusted(-2, -1, 2, 1))
            self.province_labels[name] = placed

    def paintEvent(self, event):
        key = self.width(), self.height(), self.devicePixelRatioF()
        if key != self.map_cache_key:
            self.map_cache = self.render_map()
            self.map_cache_key = key
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.map_cache)
        painter.end()

    def render_map(self):
        w, h = self.width(), self.height()
        scale = min((w - 28) / 17.8, (h - 54) / 16)

        def project(x, y):
            return QPointF(
                w / 2 + (x - 53.5) * scale * 0.86, h / 2 + (32.5 - y) * scale
            )

        ratio = self.devicePixelRatioF()
        image = QPixmap(round(w * ratio), round(h * ratio))
        image.setDevicePixelRatio(ratio)
        image.fill(Qt.GlobalColor.transparent)
        q = QPainter(image)
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect())
        mask = QPainterPath()
        mask.addRoundedRect(rect, 13, 13)
        q.setClipPath(mask)
        g = QRadialGradient(rect.center(), w * 0.69)
        g.setColorAt(0, QColor("#193967"))
        g.setColorAt(1, QColor("#071125"))
        q.fillRect(rect, g)
        q.setPen(pen("#254560", 1))
        for x in range(14, w, 24):
            for y in range(14, h, 24):
                q.drawPoint(x, y)
        glow(q, QPointF(w * 0.19, h * 0.25), w * 0.46, "#1778ff", 60)
        glow(q, QPointF(w * 0.83, h * 0.71), w * 0.5, "#7537ff", 49)
        colors = ("#4fbfff", "#6b9dff", "#8f82f5", "#55cfe3", "#788bef", "#55a9ee")
        palette = {
            name: colors[i % len(colors)] for i, name in enumerate(self.province_names)
        }
        shapes = [
            (n, QPolygonF([project(x, y) for x, y in points]))
            for n, points in self.polygons
        ]
        q.save()
        q.translate(0, 6)
        q.setPen(pen("#235995", 1.5))
        q.setBrush(QColor("#152655"))
        for n, shape in shapes:
            q.drawPolygon(shape)
        q.restore()
        for n, shape in shapes:
            c = palette[n]
            q.setPen(pen(tint(c, 205), 1.1))
            q.setBrush(gradient(shape.boundingRect(), QColor(c).darker(195), "#102045"))
            q.drawPolygon(shape)
        q.setPen(pen("#7099d9ff", 1.8))
        q.drawPoints(QPolygonF([project(x, y) for x, y in self.places]))
        self.mark_provinces(q, shapes, palette, w, h)
        q.setFont(font(11))
        q.setPen(QColor("#a3bedc"))
        q.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        q.drawText(
            QRectF(8, h - 23, w - 16, 22),
            Qt.AlignmentFlag.AlignLeft,
            "© OpenStreetMap contributors",
        )
        q.end()
        return image


class ImportDialog(QDialog):
    def __init__(self, parent, path, sheets):
        super().__init__(parent)
        self.path, self.sheets = path, sheets
        self.setWindowTitle(tr("تنظیم ورودی اکسل"))
        self.setMinimumWidth(625)
        b = stack(self, 22, 14)
        b.addWidget(title("بررسی ستون‌های فایل", "title"))
        b.addWidget(title(Path(path).name, "muted", True))
        self.tabs = combo(
            [s.mapping.sheet + (tr("   • گزارش") if s.report else "") for s in sheets]
        )
        self.header = QSpinBox()
        self.header.setRange(1, 1048576)
        self.header.setMaximumWidth(95)
        b.addLayout(bar(title("شیت ورودی"), self.tabs, title("سطر عنوان"), self.header))
        self.hint = title("", "status", True)
        b.addWidget(self.hint)
        self.controls = {}
        grid = QGridLayout()
        grid.setSpacing(12)
        for i, (f, n) in enumerate(
            zip(FIELDS, ("آدرس *", "شهر", "استان", "نام فروشگاه", "موبایل", "تلفن"))
        ):
            w = combo()
            w.setMinimumWidth(165)
            grid.addWidget(title(n), i // 2, 2 * (i % 2))
            grid.addWidget(w, i // 2, 2 * (i % 2) + 1)
            self.controls[f] = w
        b.addLayout(grid)
        self.fixed = QLineEdit()
        self.fixed.setPlaceholderText(tr("مثال: اراک"))
        self.province = combo(["از روی فایل"] + sorted(provinces().values()))
        b.addWidget(
            title(
                "برای فایل تک‌شهری می‌توانید شهر یا استان ثابت وارد کنید. این مقادیر برای همهٔ ردیف‌ها به کار می‌روند.",
                "muted",
                True,
            )
        )
        b.addLayout(
            bar(title("شهر ثابت"), self.fixed, title("استان ثابت"), self.province)
        )
        self.use_saved = QCheckBox(
            tr("استفاده از مسیرها و تصمیم‌های ذخیره‌شده برای این شهرها")
        )
        self.use_saved.setChecked(True)
        b.addWidget(self.use_saved)
        b.addLayout(
            bar(
                button("تحلیل و پیشنهاد مناطق", self.check, "primary"),
                button("انصراف", self.reject),
                1,
            )
        )
        self.tabs.currentIndexChanged.connect(self.load_tab)
        self.header.editingFinished.connect(self.load_row)
        self.load_tab(0)

    def load_tab(self, index):
        info = self.sheets[index]
        self.header.setValue(info.mapping.header)
        self.populate(info)

    def load_row(self):
        if self.info.mapping.header == self.header.value():
            return True
        try:
            self.populate(
                sheet_header(self.path, self.info.mapping.sheet, self.header.value())
            )
            return True
        except Exception as exc:
            self.header.setValue(self.info.mapping.header)
            QMessageBox.warning(self, tr("ردیف عنوان"), str(exc))
            return False

    def populate(self, info):
        self.info = info
        self.hint.setText(
            tr("فقط شیت انتخابی خوانده می‌شود. تعداد تقریبی ردیف‌ها: ")
            + fa(f"{info.estimate:,}")
        )
        for field, w in self.controls.items():
            w.clear()
            w.addItem("انتخاب نشده")
            w.addItems(
                [
                    get_column_letter(i + 1) + "  •  " + s
                    for i, s in enumerate(info.headers)
                ]
            )
            idx = getattr(info.mapping, field)
            w.setCurrentIndex(0 if idx is None else idx + 1)

    def check(self):
        if not self.load_row():
            return
        fields = {
            f: (w.currentIndex() - 1 if w.currentIndex() > 0 else None)
            for f, w in self.controls.items()
        }
        if fields["address"] is None:
            QMessageBox.warning(self, tr("ستون آدرس"), tr("ستون آدرس را انتخاب کنید."))
            return
        self.mapping = Mapping(
            self.info.mapping.sheet,
            self.header.value(),
            **fields,
            fixed_city=text(self.fixed.text()),
            fixed_province=self.province.currentValue()
            if self.province.currentIndex()
            else "",
        )
        self.accept()


class RoutesDialog(QDialog):
    def __init__(self, parent, plan, saved):
        super().__init__(parent)
        self.setWindowTitle(tr("تنظیم مسیرهای فروش"))
        self.setMinimumWidth(480)
        b = stack(self, 22, 12)
        b.addWidget(title(tr("منطقه‌بندی ") + plan.name, "title"))
        self.mode = combo(
            [
                "تشخیص خودکار",
                "تعیین تعداد مناطق",
                "نام‌گذاری و ویرایش مسیرها",
                "استفاده از تنظیمات ذخیره‌شده",
            ]
        )
        self.mode.model().item(3).setEnabled(bool(saved))
        self.count = QSpinBox()
        self.count.setRange(1, 24)
        self.count.setValue(len(plan.axes))
        self.names = QPlainTextEdit("\n".join(plan.names))
        self.names.setStyleSheet("QPlainTextEdit { padding:10px; }")
        option = self.names.document().defaultTextOption()
        option.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute
        )
        self.names.document().setDefaultTextOption(option)
        self.names.setMinimumHeight(170)
        b.addWidget(self.mode)
        b.addWidget(self.count)
        b.addWidget(self.names)
        b.addWidget(
            title(
                "هر مسیر را در یک سطر بنویسید. برای افزودن یا ادغام، فهرست را ویرایش کنید. انتهای مسیرهای تقریبی را روی نقشه تنظیم کنید.",
                "muted",
                True,
            )
        )
        b.addWidget(
            title(
                "اگر مسیری حذف شود، انتخاب دستیِ مربوط به آن دوباره بررسی می‌شود.",
                "notice",
                True,
            )
        )
        self.mode.currentIndexChanged.connect(self.change)
        self.mode.setCurrentIndex(2)
        b.addLayout(
            bar(
                button("اعمال مسیرها", self.accept, "primary"),
                button("انصراف", self.reject),
                1,
            )
        )

    def change(self, i):
        self.names.setVisible(i == 2)
        self.count.setVisible(i == 1)


class OutsideDialog(QDialog):
    def __init__(self, parent, plans):
        super().__init__(parent)
        self.setWindowTitle(tr("تعیین تکلیف مشتریان خارج از شهر"))
        self.resize(1040 if is_english() else 890, 580)
        b = stack(self, 18, 12)
        b.addWidget(title("شهرها و روستاهای اطراف", "title"))
        b.addWidget(
            title(
                "مقصد پیشنهادی را بررسی کنید. «گزارش مقصد» ردیف را به گزارش همان محل منتقل می‌کند. موارد بدون تصمیم در «خارج از شهر» و بازبینی باقی می‌مانند.",
                "muted",
                True,
            )
        )
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("جست‌وجوی شهر یا روستا…"))
        b.addLayout(bar(self.search, button("باقی‌مانده‌ها در خارج از شهر", self.keep)))
        self.grid = table(
            ["مبدا", "محل پیشنهادی", "تعداد", "مسیر دسترسی", "تصمیم"],
            [130, 0, 70, 170, 228],
        )
        self.grid.verticalHeader().setDefaultSectionSize(44)
        b.addWidget(self.grid, 1)
        self.choices = []
        for p in plans:
            grouped = defaultdict(list)
            for r in p.rows:
                if r.outside:
                    grouped[r.place].append(r)
            for place, rows in sorted(grouped.items(), key=lambda g: -len(g[1])):
                i = self.grid.rowCount()
                self.grid.insertRow(i)
                cell(self.grid, i, 0, p.name)
                cell(self.grid, i, 1, place).setToolTip(
                    "\n".join(r.address for r in rows[:3])
                )
                cell(self.grid, i, 2, fa(len(rows)))
                cell(
                    self.grid,
                    i,
                    3,
                    "، ".join(sorted({r.suggested for r in rows if r.suggested}))
                    or "—",
                )
                w = combo([*CHOICES, *p.names])
                choices = {r.choice for r in rows}
                if len(choices) > 1:
                    w.addItem("حفظ انتخاب‌های قبلی")
                    w.setCurrentIndex(w.count() - 1)
                else:
                    w.setCurrentText(rows[0].choice)
                self.grid.setCellWidget(i, 4, w)
                self.choices.append((p, rows, w))
        self.search.textChanged.connect(self.filter)
        self.remember = QCheckBox(
            tr("ذخیرهٔ تصمیم‌های گروهی و مسیرهای همین شهرها برای دفعات بعد")
        )
        b.addWidget(self.remember)
        b.addLayout(
            bar(
                button("تأیید تصمیم‌ها", self.apply, "primary"),
                button("انصراف", self.reject),
                1,
                title(fa(len(self.choices)) + tr(" گروه"), "muted"),
            )
        )

    def filter(self, s):
        for i, (p, rows, w) in enumerate(self.choices):
            self.grid.setRowHidden(i, key(s) not in key(p.name + rows[0].place))

    def keep(self):
        for i, (_, rows, w) in enumerate(self.choices):
            if not self.grid.isRowHidden(i) and w.currentValue() == PENDING:
                w.setCurrentText(OUT)

    def apply(self):
        for p, rows, w in self.choices:
            if w.currentIndex() < len(CHOICES) + len(p.names) and (
                self.remember.isChecked()
                or any(r.choice != w.currentValue() for r in rows)
            ):
                p.decide(rows, w.currentValue(), self.remember.isChecked())
        self.accept()
