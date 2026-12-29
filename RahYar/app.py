"""راه‌یار: desktop workflow."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PySide6.QtCore import (
    QEvent,
    QLibraryInfo,
    QLocale,
    QThread,
    QTimer,
    QSettings,
    QTranslator,
    Qt,
    QUrl,
    Signal,
    Slot,
)
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QFont, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QFileDialog,
    QInputDialog,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QWidget,
)

from .core import CHOICES, OUT, PENDING, REVIEW, analyze, get_map
from .dashboard import Metric, ReviewChart, RouteRow, metric_values
from .geo import find_city
from .graphics import icon, light, with_icon
from .i18n import configure as configure_language, is_english, tr
from .lighting import Motion
from .maps import MapWidget, use_fonts
from .reports import export
from .source import ROOT, inspect, fa, key, value
from .ui import (
    CSS,
    Country,
    ImportDialog,
    OutsideDialog,
    RoutesDialog,
    bar,
    button,
    cell,
    combo,
    logo,
    panel,
    stack,
    table,
    title,
)


class Work(QThread):
    update = Signal(str)

    def __init__(self, parent, operation):
        super().__init__(parent)
        self.operation = operation
        self.error = ""

    def run(self):
        try:
            self.result = self.operation(self.update.emit)
        except PermissionError as exc:
            self.error = tr(
                "دسترسی به فایل ممکن نشد. بسته بودن فایل و مجوز پوشه را بررسی کنید.\n"
            ) + str(exc)
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(tr("راه‌یار   |   منطقه‌بندی مشتریان فروش"))
        self.setWindowIcon(QIcon(logo(128)))
        self.setAcceptDrops(True)
        area = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1480, area.width() - 24), min(940, area.height() - 40))
        self.job = self.analysis = self.plan = None
        self.settings = QSettings("RahYar", "SalesRoutes")
        self.motion_buttons = []
        self.pages = QStackedWidget()
        self.setCentralWidget(self.pages)
        self.pages.addWidget(self.home_page())
        self.pages.addWidget(self.dashboard())
        self.pages.addWidget(self.busy_page())
        self.pages.setCurrentIndex(0)
        self.motion = Motion(self)
        self.show_motion_state()

    def motion_button(self):
        btn = button("", self.toggle_motion, "tool")
        btn.setFixedSize(34, 34)
        self.motion_buttons.append(btn)
        return btn

    def toggle_motion(self):
        self.motion.set_enabled(not self.motion.enabled)
        self.show_motion_state()

    def show_motion_state(self):
        label = tr(
            "توقف حرکت نور و کارت‌ها"
            if self.motion.enabled
            else "فعال کردن حرکت نور و کارت‌ها"
        )
        for btn in self.motion_buttons:
            with_icon(btn, "pause" if self.motion.enabled else "play", 18)
            btn.setAccessibleName(label)
            btn.setToolTip(label)

    def event(self, event):
        result = super().event(event)
        if event.type() in (
            QEvent.Type.Show,
            QEvent.Type.Hide,
            QEvent.Type.WindowStateChange,
        ) and hasattr(self, "motion"):
            self.motion.sync()
        return result

    def brand(self):
        badge = title("")
        badge.setPixmap(logo(38))
        return bar(badge, title("راه‌یار", "big"), gap=10)

    def home_page(self):
        page = QWidget()
        body = stack(page, 15, 6)
        body.addLayout(
            bar(
                self.brand(),
                title("منطقه‌بندی مشتریان فروش", "muted"),
                1,
                self.motion_button(),
                with_icon(button("راهنما", self.help), "help"),
                gap=16,
            )
        )
        card, right = panel("routes", 0.415, 26, 12)
        right.addStretch(1)
        right.addWidget(title("منطقه‌بندی مشتریان", "big"))
        right.addWidget(
            title(
                "با انتخاب فهرست مشتریان، مسیرهای فروش هر شهر را روی نقشه ببینید.",
                "muted",
                True,
            )
        )
        drop = QWidget()
        drop.setObjectName("drop")
        drop.setStyleSheet(
            "QWidget#drop { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #192849,stop:1 #0e1b35); border:1px dashed #4c6799; border-radius:16px; }"
        )
        pick = stack(drop, 19, 10)
        sheet = title("")
        sheet.setPixmap(icon("file", "#58dcff").pixmap(38, 38))
        pick.addWidget(sheet, 0, Qt.AlignmentFlag.AlignHCenter)
        pick.addWidget(
            title("فایل اکسل را اینجا رها کنید", "muted"),
            0,
            Qt.AlignmentFlag.AlignHCenter,
        )
        choose = with_icon(
            button("انتخاب فایل اکسل", self.choose_file, "primary"),
            "folder",
            19,
            "#ffffff",
        )
        choose.setMinimumSize(205, 44)
        pick.addWidget(choose, 0, Qt.AlignmentFlag.AlignCenter)
        right.addWidget(drop)
        demo = ROOT / "docs/examples/four-cities.xlsx"
        if demo.is_file():
            right.addWidget(
                with_icon(
                    button("مشاهدهٔ نمونهٔ چهار شهر", self.preview_sample, "violet"),
                    "play",
                )
            )
        right.addSpacing(4)
        for step, name in enumerate(
            [
                "تأیید شیت و ستون‌های ورودی",
                "بازبینی مسیرها و مشتریان خارج از شهر",
                "دریافت اکسل جامع یا فایل جداگانهٔ هر شهر",
            ],
            1,
        ):
            n = title(fa(step))
            n.setStyleSheet(
                "background:#1d385e; color:#70dcff; border-radius:13px;font-weight:bold;"
            )
            n.setFixedSize(26, 26)
            n.setAlignment(Qt.AlignmentFlag.AlignCenter)
            right.addLayout(bar(n, title(name), 1, gap=12))
        right.addStretch(1)
        shield = title("")
        shield.setPixmap(icon("shield", "#5de5bf").pixmap(22, 22))
        shield.setFixedWidth(24)
        right.addLayout(
            bar(
                shield,
                title(
                    "اطلاعات روی دستگاه شما پردازش می‌شود و فایل اصلی دست‌نخورده می‌ماند.",
                    "muted",
                    True,
                ),
            )
        )
        card.setMinimumWidth(390)
        map_card, left = panel("map", 0.948, 18, 12)
        left.addLayout(
            bar(title("پوشش نقشهٔ ایران", "title"), 1, title("۳۱ استان", "status"))
        )
        left.addWidget(Country(), 1)
        left.addWidget(
            title(
                "پوشش سراسری هر ۳۱ استان ایران؛ هر استان با نقطهٔ نورانی مشخص شده است. برای تحلیل آفلاین به کلید API نیاز ندارید.",
                "muted",
                True,
            )
        )
        main = bar(card, map_card, gap=1)
        main.setStretch(0, 4)
        main.setStretch(1, 6)
        body.addLayout(main, 1)
        foot = bar(
            title("نسخهٔ ۱٫۳   •   ویندوز", "muted"),
            1,
            button("منبع و مجوز نقشه", self.copyright, "link"),
        )
        body.addLayout(foot)
        return page

    def busy_page(self):
        page = QWidget()
        b = stack(page, 50, 14)
        b.addStretch(1)
        self.message = title("", "title", True)
        b.addWidget(self.message, 0, Qt.AlignmentFlag.AlignCenter)
        p = QProgressBar()
        p.setFixedSize(360, 7)
        p.setTextVisible(False)
        p.setRange(0, 0)
        b.addWidget(p, 0, Qt.AlignmentFlag.AlignCenter)
        b.addWidget(
            title("لطفاً تا پایان پردازش برنامه را باز نگه دارید.", "muted"),
            0,
            Qt.AlignmentFlag.AlignCenter,
        )
        b.addStretch(1)
        return page

    def sidebar(self):
        self.side = QWidget()
        shell = stack(self.side, 0, 0)
        self.nav_frame, side = panel("nav", 0.025, 10, 4)
        shell.addWidget(self.nav_frame)
        self.branding = self.brand()
        self.branding.setContentsMargins(4, 6, 2, 12)
        side.addLayout(self.branding)
        self.nav = []

        def item(name, glyph, fn):
            btn = with_icon(button(name, fn, "nav"), glyph, 19)
            btn.setToolTip(tr(name))
            btn.setAccessibleName(tr(name))
            side.addWidget(btn)
            self.nav.append((name, btn))
            return btn

        self.overview_btn = item("داشبورد", "grid", lambda: self.display("overview"))
        self.map_btn = item("نقشهٔ فروش", "map", lambda: self.display("map"))
        self.customers_btn = item("مشتریان", "users", lambda: self.display("list"))
        for btn in (self.overview_btn, self.map_btn, self.customers_btn):
            btn.setCheckable(True)
        self.outside_button = item("خارج از شهر", "pin", self.outside)
        item("تنظیم مناطق", "adjust", self.configure)
        item("ذخیرهٔ تنظیمات شهر", "save", self.save_plan)
        item("فایل دیگر", "folder", self.choose_file)
        item("راهنما", "help", self.help)
        side.addStretch(1)
        self.review_frame, review = panel("review", 0.432, 12, 6)
        shell.addWidget(self.review_frame, 1)
        self.readiness = title("وضعیت بازبینی", "subtitle")
        review.addWidget(self.readiness)
        self.chart = ReviewChart()
        review.addWidget(self.chart, 4)
        self.check_btn = button("بازبینی مشتریان", lambda: self.set_filter(1), "violet")
        review.addWidget(self.check_btn)
        return self.side

    def dashboard(self):
        page = QWidget()
        main = stack(None, 0, 0)
        root = bar(self.sidebar(), main, gap=0)
        root.setContentsMargins(7, 6, 7, 7)
        root.setStretch(1, 1)
        page.setLayout(root)
        self.file_caption = title("", "muted")
        self.file_caption.setMaximumWidth(174)
        self.file_caption.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.heading = title("داشبورد فروش", "title")
        self.heading.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.city = combo()
        self.city.setMinimumWidth(160)
        self.city.setMaximumWidth(245)
        self.city.setAccessibleName(tr("انتخاب شهر"))
        self.city.currentIndexChanged.connect(self.change_city)
        self.export_button = with_icon(
            button("دریافت گزارش اکسل", self.request_export, "primary"),
            "export",
            18,
            "#ffffff",
        )
        self.total = title("", "muted")
        self.search = QLineEdit()
        self.search.addAction(
            icon("search", "#829abd"), QLineEdit.ActionPosition.LeadingPosition
        )
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumWidth(200)
        self.search.setPlaceholderText(tr("جست‌وجوی نشانی، نام یا تلفن…"))
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.refresh_list)
        self.search.textChanged.connect(lambda: self.timer.start(230))
        self.search.returnPressed.connect(self.view_search)
        file_info = stack(None, 0, 0)
        file_info.addWidget(self.heading)
        file_info.addWidget(self.total)
        heading = bar(
            file_info,
            self.city,
            self.search,
            self.file_caption,
            self.motion_button(),
            self.export_button,
            gap=12,
        )
        heading.setContentsMargins(9, 6, 9, 4)
        heading.setStretch(0, 2)
        heading.setStretch(1, 3)
        heading.setStretch(2, 5)
        heading.setStretch(3, 2)
        main.addLayout(heading)
        self.metrics = []
        for name, glyph, action in [
            ("مشتریان شهر", "users", self.show_all),
            ("مسیرهای فروش", "routes", self.configure),
            ("خارج از شهر", "pin", lambda: self.set_filter(2)),
            ("نیازمند بازبینی", "review", lambda: self.set_filter(1)),
        ]:
            card = Metric(name, glyph, len(self.metrics))
            card.clicked.connect(action)
            self.metrics.append(card)
        cards = bar(*self.metrics, gap=0)
        for i in range(4):
            cards.setStretch(i, 1)
        main.addLayout(cards)
        self.split = QSplitter(Qt.Orientation.Vertical)
        self.split.setChildrenCollapsible(False)
        self.split.setHandleWidth(4)
        self.top = QWidget()
        self.overview, routes = panel("routes", 0.723, 12, 7)
        routes.addLayout(
            bar(
                title("مسیرهای فروش", "subtitle"),
                1,
                button(
                    "تنظیم" if is_english() else "تنظیم مناطق", self.configure, "small"
                ),
            )
        )
        self.territories = table(["منطقه", "تعداد", "بازبینی"], [0, 43, 55])
        self.territories.setObjectName("routes")
        self.territories.setAlternatingRowColors(False)
        self.territories.setSelectionMode(
            self.territories.SelectionMode.SingleSelection
        )
        self.territories.setItemDelegate(RouteRow(self.territories))
        self.territories.setCursor(Qt.CursorShape.PointingHandCursor)
        self.territories.verticalHeader().setDefaultSectionSize(42)
        self.territories.setMinimumHeight(88)
        self.territories.cellClicked.connect(self.route_clicked)
        routes.addWidget(self.territories, 1)
        routes.addWidget(button("همهٔ مشتریان", self.show_all, "violet"))
        map_card, left = panel("map", 0.966, 10, 5)
        self.map = MapWidget()
        self.map.filtered.connect(self.select_route)
        self.map.adjusted.connect(self.adjust_route)
        self.map.marked.connect(self.marked)
        self.map.area.connect(self.select_area)
        self.map.setAccessibleDescription(
            tr(
                "برای انتخاب گروهی مشتریان، کلید Shift را نگه دارید و روی نقشه کادر بکشید."
            )
        )
        self.map.info.connect(self.feedback)
        self.online = QCheckBox(tr("لایهٔ آنلاین"))
        self.online.setToolTip(
            tr("فقط کاشی‌های قابل مشاهده از OpenStreetMap دریافت می‌شوند.")
        )
        self.online.toggled.connect(self.map.toggle_online)
        self.map_caption = title("", "subtitle")
        self.map_caption.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        self.map_caption.setMinimumWidth(96)

        def tool(name, hint, fn):
            btn = with_icon(button("", fn, "tool"), name, 17)
            btn.setFixedSize(32, 30)
            btn.setAccessibleName(tr(hint))
            btn.setToolTip(tr(hint))
            return btn

        self.tilt = tool("layers", "تغییر نمای مایل و تخت", self.map.toggle_tilt)
        self.tilt.setCheckable(True)
        self.tilt.setChecked(self.map.tilted)
        self.enlarge = tool(
            "expand",
            "بزرگ‌نمایی نقشه / بازگشت به داشبورد",
            lambda: self.display("overview" if self.mode == "map" else "map"),
        )
        left.addLayout(
            bar(
                self.map_caption,
                self.online,
                self.tilt,
                tool("plus", "بزرگ‌نمایی", lambda: self.map.change_zoom(1.4)),
                tool("minus", "کوچک‌نمایی", lambda: self.map.change_zoom(1 / 1.4)),
                tool("target", "نمای شهر", self.map.home),
                self.enlarge,
            )
        )
        left.addWidget(self.map, 1)
        self.tip = title(
            "برای فیلتر روی مسیر بزنید. برای تغییر مسیر، نقطهٔ انتهایی را بکشید.",
            "muted",
        )
        self.tip.setSizePolicy(
            self.tip.sizePolicy().horizontalPolicy().Ignored,
            self.tip.sizePolicy().verticalPolicy(),
        )
        left.addWidget(self.tip)
        row = bar(map_card, self.overview, gap=0)
        row.setStretch(0, 1)
        self.top.setLayout(row)
        self.split.addWidget(self.top)
        self.bottom, bot = panel("list", 0.815, 13, 7)
        bot.setContentsMargins(22, 28, 22, 20)
        self.filter = combo()
        self.filter.setMinimumWidth(176)
        self.filter.setMaximumWidth(294)
        self.filter.setAccessibleName(tr("فیلتر مشتریان"))
        self.filter.currentIndexChanged.connect(self.refresh_list)
        self.counter = title("", "muted")
        self.edit = with_icon(button("اصلاح انتخاب‌ها", self.edit_rows), "edit")
        self.marker = with_icon(button("تعیین نقطه", self.start_marking), "pin")
        self.expand_table = tool(
            "expand",
            "نمای فهرست / بازگشت به داشبورد",
            lambda: self.display("overview" if self.mode == "list" else "list"),
        )
        bot.addLayout(
            bar(
                title("مشتریان", "subtitle"),
                self.filter,
                self.counter,
                1,
                self.marker,
                self.edit,
                self.expand_table,
                gap=12,
            )
        )
        self.customers = table(
            ["ردیف", "نام مشتری", "آدرس", "محل پیشنهادی", "منطقهٔ فروش", "وضعیت"],
            [57, 162, 0, 140, 146, 142],
        )
        self.customers.setMinimumHeight(76)
        self.customers.verticalHeader().setDefaultSectionSize(36)
        self.customers.itemSelectionChanged.connect(self.selection)
        self.customers.cellDoubleClicked.connect(lambda *_: self.edit_rows())
        bot.addWidget(self.customers, 1)
        self.split.addWidget(self.bottom)
        self.split.setSizes([475, 270])
        main.addWidget(self.split, 1)
        self.display("overview")
        self.fit_dashboard()
        return page

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "split"):
            self.fit_dashboard()

    def fit_dashboard(self):
        narrow = self.width() < 1180 or self.height() < 693
        compact = self.height() < 782
        self.side.setFixedWidth(
            78 if narrow else min(241, max(207, round(self.width() * 0.16)))
        )
        self.overview.setFixedWidth(min(325, max(266, round(self.width() * 0.199))))
        self.branding.itemAt(1).widget().setVisible(not narrow)
        self.branding.setContentsMargins(1 if narrow else 6, 4, 1, 8)
        for name, btn in self.nav:
            role = "rail" if narrow else "nav"
            if btn.objectName() != role or btn.property("compact") != compact:
                btn.setText("" if narrow else tr(name))
                btn.setObjectName(role)
                btn.setProperty("compact", compact)
                btn.style().unpolish(btn)
                btn.style().polish(btn)
        self.readiness.setVisible(not narrow and not compact)
        self.review_frame.setVisible(not narrow)
        for metric in self.metrics:
            metric.setFixedHeight(min(146, max(89, round(self.height() * 0.143))))
        self.territories.verticalHeader().setDefaultSectionSize(
            min(49, max(33, (self.height() - 224) // 17))
        )
        self.heading.setVisible(self.width() >= 1050)
        self.file_caption.setVisible(self.width() >= 1100)

    def display(self, mode):
        self.mode = mode
        self.top.setVisible(mode != "list")
        self.bottom.setVisible(mode != "map")
        self.overview_btn.setChecked(mode == "overview")
        self.map_btn.setChecked(mode == "map")
        self.customers_btn.setChecked(mode == "list")
        self.enlarge.setIcon(icon("shrink" if mode == "map" else "expand"))
        self.expand_table.setIcon(icon("shrink" if mode == "list" else "expand"))
        self.heading.setText(
            tr(
                {"map": "نقشهٔ فروش", "list": "مشتریان", "overview": "داشبورد فروش"}[
                    mode
                ]
            )
        )

    def set_filter(self, index):
        if self.mode == "map":
            self.display("overview")
        self.search.clear()
        self.filter.setCurrentIndex(index)

    def view_search(self):
        if self.mode == "map":
            self.display("overview")
        self.refresh_list()

    def feedback(self, message):
        self.tip.setText(tr(message))
        self.tip.setToolTip(tr(message))

    def run(self, message, fn, success):
        if self.job:
            return
        self.back = self.pages.currentIndex()
        self.pages.setCurrentIndex(2)
        self.message.setText(tr(message))
        self.after = success
        self.job = Work(self, fn)
        self.job.update.connect(self.message.setText)
        self.job.finished.connect(self.completed)
        self.job.start()

    @Slot()
    def completed(self):
        job, self.job = self.job, None
        self.pages.setCurrentIndex(self.back)
        job.deleteLater()
        if job.error:
            QMessageBox.warning(self, tr("پردازش کامل نشد"), job.error)
        else:
            self.after(job.result)

    def dragEnterEvent(self, event):
        urls = event.mimeData().urls()
        if (
            not self.job
            and len(urls) == 1
            and urls[0].toLocalFile().lower().endswith((".xlsx", ".xlsm"))
        ):
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.load_file(Path(event.mimeData().urls()[0].toLocalFile()))

    def choose_file(self):
        location = str(
            self.analysis.path.parent
            if self.analysis and self.analysis.path.parent != ROOT / "docs/examples"
            else ROOT.parent
        )
        path, _ = QFileDialog.getOpenFileName(
            self, tr("فایل مشتریان"), location, "Excel (*.xlsx *.xlsm)"
        )
        if path:
            self.load_file(Path(path))

    def preview_sample(self):
        path = ROOT / "docs/examples/four-cities.xlsx"
        self.run(
            "آماده‌سازی نمونهٔ چهار شهر",
            lambda progress: analyze(path, inspect(path)[0].mapping, report=progress),
            self.show_analysis,
        )

    def load_file(self, path):
        if (
            self.analysis
            and QMessageBox.question(
                self,
                tr("تغییر فایل"),
                tr("تغییرات ذخیره‌نشدهٔ این تحلیل کنار گذاشته شود؟"),
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        self.run(
            "بررسی شیت‌ها و ستون‌های اکسل",
            lambda _: inspect(path),
            lambda data: self.columns(path, data),
        )

    def profiles(self):
        return json.loads(self.settings.value("plans", "{}"))

    def columns(self, path, sheets):
        dialog = ImportDialog(self, path, sheets)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            saved = self.profiles() if dialog.use_saved.isChecked() else {}
            selected = dialog.mapping
            self.run(
                "خواندن نشانی‌ها…",
                lambda show: analyze(path, selected, saved, show),
                self.show_analysis,
            )
        dialog.deleteLater()

    def show_analysis(self, analysis):
        self.analysis = analysis
        self.display("overview")
        self.file_caption.setText(
            self.file_caption.fontMetrics().elidedText(
                analysis.path.name, Qt.TextElideMode.ElideMiddle, 154
            )
        )
        self.file_caption.setToolTip(str(analysis.path) + "\n" + analysis.mapping.sheet)
        self.total.setText(
            tr(
                "{p0:s} ردیف  •  {p1} شهر",
                p0=fa(analysis.total),
                p1=fa(len(analysis.plans)),
            )
        )
        self.stats = [metric_values(p) for p in analysis.plans]
        self.city.blockSignals(True)
        self.city.clear()
        for p in analysis.plans:
            self.city.addItem(
                p.name
                + ("، " + p.province if p.province else "")
                + "  •  "
                + fa(len(p.rows))
            )
        self.city.blockSignals(False)
        self.change_city(0)
        self.pages.setCurrentIndex(1)

    def change_city(self, index):
        if index < 0 or not self.analysis:
            return
        self.plan = self.analysis.plans[index]
        self.search.clear()
        self.refresh(True)

    def refresh(self, reset=False):
        p = self.plan
        if reset:
            self.map.show_plan(p)
        self.update_caption()
        current = self.city.currentIndex()
        self.stats[current] = metric_values(p)
        names = [plan.name for plan in self.analysis.plans]
        total, _, outside, review = self.stats[current]
        used = {r.region for r in p.rows}
        pending = sum(r.choice == PENDING for r in p.rows)
        details = [
            tr(
                "{p0}٪ از کل فایل",
                p0=fa(round(100 * total / max(1, self.analysis.total))),
            ),
            tr("{p0} مسیر دارای مشتری", p0=fa(len(used.intersection(p.names)))),
            tr("{p0} منتظر تصمیم", p0=fa(pending)),
            tr("{p0}٪ از مشتریان شهر", p0=fa(round(100 * review / max(1, total)))),
        ]
        for i, card in enumerate(self.metrics):
            card.set_series([s[i] for s in self.stats], current, names, details[i])
        self.chart.set_plan(p)
        self.outside_button.setEnabled(bool(outside))
        self.outside_button.setToolTip(
            tr("تعیین تکلیف مشتریان خارج از شهر • ") + fa(self.stats[current][2])
        )
        self.routes = list(p.names)
        for n in (OUT, REVIEW):
            if any(r.region == n for r in p.rows):
                self.routes.append(n)
        for r in p.rows:
            if r.region not in self.routes:
                self.routes.append(r.region)
        grid = self.territories
        grid.setUpdatesEnabled(False)
        grid.setRowCount(len(self.routes))
        for i, n in enumerate(self.routes):
            items = [r for r in p.rows if r.region == n]
            fg = (
                light(i) if i < len(p.axes) else "#ffbc71" if n == REVIEW else "#99b4db"
            )
            fmt = (
                tr("تقریبی • ") if i < len(p.axes) and p.axes[i].inferred else ""
            ) + tr(n)
            cell(grid, i, 0, fmt).setData(
                Qt.ItemDataRole.UserRole, (fg, len(items) / max(1, len(p.rows)))
            )
            cell(grid, i, 1, fa(len(items)), fg)
            count = sum(r.review for r in items)
            cell(grid, i, 2, fa(count), "#ffbf76" if count else "#829abc")
        grid.setUpdatesEnabled(True)
        old = self.filter.currentIndex() if not reset else 0
        self.filter.blockSignals(True)
        self.filter.clear()
        self.filter.addItems(
            [
                "تمام ردیف‌ها",
                "نیازمند بازبینی",
                "حومه و شهرهای دیگر",
                "شماره‌های تکراری",
                "بدون مسیر",
                "تصمیم‌های من",
            ]
            + self.routes
            + [tr("بازبینی • ") + tr(n) for n in self.routes]
        )
        self.filter.setCurrentIndex(old if 0 <= old < self.filter.count() else 0)
        self.filter.blockSignals(False)
        self.dups = {
            i for numbers in self.analysis.duplicates.values() for i in numbers
        }
        self.refresh_list()
        if not p.city:
            self.feedback(
                "شهر یا استان مبهم است. از «تنظیم مناطق» مکان صحیح را انتخاب کنید."
            )
        elif not get_map(p.city).outline:
            self.feedback(
                "مرز شهر در نقشه موجود نیست. دایرهٔ نمایش‌داده‌شده تقریبی است. نقاط، محل تقریبی نشانی‌اند."
            )
        else:
            self.feedback(
                "نقاط تقریبی‌اند. برای فیلتر روی مسیر بزنید؛ برای تغییر مسیر، نقطهٔ انتهایی را بکشید."
            )

    def route_clicked(self, i, j):
        self.filter.setCurrentIndex(i + 6 + (len(self.routes) if j == 2 else 0))

    def select_route(self, i):
        self.filter.setCurrentIndex(i + 6 if self.filter.currentIndex() != i + 6 else 0)

    def show_all(self):
        self.set_filter(0)

    def update_caption(self):
        text = (
            tr("نقشهٔ ")
            + self.plan.name
            + (tr("  • ذخیره‌شده") if self.plan.saved else "")
        )
        self.map_caption.setText(text)
        self.map_caption.setToolTip(text)

    def refresh_list(self):
        if not self.plan:
            return
        i = self.filter.currentIndex()
        term = key(self.search.text())
        route_index = (i - 6) % len(self.routes) if i >= 6 else -1
        self.map.active = route_index if route_index < len(self.plan.axes) else -1
        if route_index >= 0:
            self.territories.selectRow(route_index)
        else:
            self.territories.clearSelection()

        def visible(r):
            if (
                i == 1
                and not r.review
                or i == 2
                and not r.outside
                or i == 3
                and r.num not in self.dups
            ):
                return False
            if i == 4 and r.region != REVIEW or i == 5 and r.choice in ("", PENDING):
                return False
            if i >= 6 and (
                self.routes[route_index] != r.region
                or i >= 6 + len(self.routes)
                and not r.review
            ):
                return False
            return not term or term in key(
                " ".join(str(v or "") for v in r.values)
                + r.place
                + r.region
                + str(r.num)
            )

        self.filtered = [r for r in self.plan.rows if visible(r)]
        self.map.visible_rows = self.filtered
        self.map.hover = -1
        self.counter.setText(fa(len(self.filtered)) + tr(" ردیف"))
        t = self.customers
        t.setUpdatesEnabled(False)
        t.blockSignals(True)
        t.clearSelection()
        t.clearContents()
        t.setRowCount(len(self.filtered))
        for i, r in enumerate(self.filtered):
            cell(
                t,
                i,
                0,
                fa(r.num),
                fg="#d4b2ff" if r.num in self.dups else "#9fb7da",
                bg="#32294d" if r.num in self.dups else None,
            )
            cell(t, i, 1, value(r.values, self.analysis.mapping.name) or "—")
            cell(t, i, 2, r.address or tr("نشانی خالی"))
            cell(t, i, 3, r.place or "—")
            cell(
                t,
                i,
                4,
                tr(r.region),
                light(self.plan.names.index(r.region))
                if r.region in self.plan.names
                else "#b9cbe6",
            )
            cell(
                t,
                i,
                5,
                tr(r.status),
                "#debdff" if r.review else "#82d9fa",
                "#231d40" if r.review else "#12243f",
            ).setToolTip(r.reason + "\n" + r.caution)
        t.blockSignals(False)
        t.setUpdatesEnabled(True)
        self.selection()

    def selected(self):
        return [
            self.filtered[idx.row()]
            for idx in self.customers.selectionModel().selectedRows()
        ]

    def selection(self):
        chosen = self.selected()
        self.edit.setEnabled(bool(chosen))
        self.marker.setEnabled(len(chosen) == 1 and self.plan.city is not None)
        self.map.selected = chosen[0] if len(chosen) == 1 else None
        self.map.marking = False
        self.map.setCursor(Qt.CursorShape.OpenHandCursor)
        self.map.update()
        if len(chosen) == 1:
            r = chosen[0]
            self.feedback(
                "   •   ".join(
                    v
                    for v in [
                        r.reason,
                        r.caution,
                        tr("مسیر دسترسی: ") + r.suggested
                        if r.outside and r.suggested
                        else "",
                    ]
                    if v
                )
            )

    def choose_for(self, items):
        d = QDialog(self)
        d.setWindowTitle(tr("تعیین منطقهٔ فروش"))
        d.setMinimumWidth(470)
        b = stack(d, 22, 12)
        b.addWidget(
            title(
                tr("اصلاح {p0} ردیف از {p1}", p0=fa(len(items)), p1=self.plan.name),
                "title",
            )
        )
        if len(items) == 1:
            r = items[0]
            b.addWidget(title(r.address or "نشانی خالی است.", "", True))
            b.addWidget(
                title(
                    " • ".join(
                        s for s in [r.place, r.suggested, r.reason, r.caution] if s
                    ),
                    "muted",
                    True,
                )
            )
        choice = combo(["بازگشت به پیشنهاد اولیه"] + self.plan.names + [OUT])
        if all(r.outside for r in items):
            choice.addItems(CHOICES[2:])
        if items[0].region in self.plan.names:
            choice.setCurrentText(items[0].region)
        b.addWidget(choice)
        remember = QCheckBox(
            tr("همین تصمیم را برای این محل در فایل‌های بعدی هم به کار ببر")
        )
        remember.setVisible(len(items) == 1 and bool(items[0].place))
        b.addWidget(remember)
        b.addLayout(
            bar(button("تأیید", d.accept, "primary"), button("انصراف", d.reject), 1)
        )
        if d.exec():
            answer = choice.currentValue() if choice.currentIndex() else ""
            self.plan.decide(items, answer, remember.isChecked())
            self.refresh()
            if remember.isChecked():
                self.save_plan()
        d.deleteLater()

    def edit_rows(self):
        if chosen := self.selected():
            self.choose_for(chosen)

    def start_marking(self):
        if self.mode == "list":
            self.display("overview")
        self.map.marking = True
        self.map.setCursor(Qt.CursorShape.CrossCursor)
        self.feedback(
            "روی محل مشتری کلیک کنید تا به نزدیک‌ترین مسیر منتقل شود. برای لغو، ردیف دیگری انتخاب کنید."
        )

    def select_area(self, start, end):
        rows = [
            r
            for r in self.filtered
            if r.point
            and not r.outside
            and all(min(a, b) <= c <= max(a, b) for a, b, c in zip(start, end, r.point))
        ]
        if rows:
            self.choose_for(rows)
        else:
            self.feedback("در این کادر مشتری دارای موقعیت در فهرست فعلی پیدا نشد.")

    def marked(self, point):
        from .geo import nearest

        if self.selected():
            r = self.selected()[0]
            name = self.plan.names[nearest(self.plan.axes, point)]
            self.plan.decide([r], name)
            r.point = point
            r.manual_point = point
            r.reason = tr("موقعیت تعیین‌شده توسط کاربر روی نقشه")
            self.refresh()

    def adjust_route(self, index, point):
        p = self.plan
        name = p.names[index]
        p.axes[index] = get_map(p.city).route(name, point)
        p.recalculate()
        p.saved = False
        self.map.reload()
        self.refresh()
        self.feedback(
            tr("انتهای «")
            + name
            + tr("» تنظیم شد. برای دفعات بعد، تنظیمات شهر را ذخیره کنید.")
        )

    def configure(self):
        p = self.plan
        if not p.city:
            name, ok = QInputDialog.getText(
                self,
                tr("تعیین شهر"),
                tr("شهر، استان (مثلاً رودبار، گیلان)"),
                text=p.name + "، " + p.province,
            )
            if ok:
                pair = name.replace(",", "،").split("،")
                target = find_city(pair[0], pair[1] if len(pair) > 1 else "")
                if not target or any(
                    other.city == target and other != p for other in self.analysis.plans
                ):
                    QMessageBox.warning(
                        self,
                        tr("تعیین شهر"),
                        tr(
                            "شهر پیدا نشد یا گروه آن از قبل در فایل وجود دارد. نام و استان را بررسی کنید."
                        ),
                    )
                else:
                    p.city, p.name, p.province = target, target.name, target.province
                    p.setup()
                    self.city.setItemText(
                        self.city.currentIndex(), p.name + "، " + p.province
                    )
                    self.refresh(True)
                    return
        saved = self.profiles().get(p.tag)
        dialog = RoutesDialog(self, p, saved)
        if dialog.exec():
            i = dialog.mode.currentIndex()
            try:
                p.setup(
                    ("auto", "count", "manual", "auto")[i],
                    dialog.names.toPlainText().splitlines()
                    if i == 2
                    else dialog.count.value(),
                    saved if i == 3 else None,
                )
                self.refresh(True)
            except ValueError as exc:
                QMessageBox.warning(self, tr("تنظیم مناطق"), str(exc))
        dialog.deleteLater()

    def save_plans(self, plans):
        profiles = self.profiles()
        for p in plans:
            if p.city:
                profiles[p.tag] = p.settings()
                p.saved = True
        self.settings.setValue(
            "plans", json.dumps(profiles, ensure_ascii=False, separators=(",", ":"))
        )
        self.settings.sync()
        if self.settings.status() != QSettings.Status.NoError:
            QMessageBox.warning(
                self, tr("تنظیمات"), tr("ذخیرهٔ تنظیمات در ویندوز ناموفق بود.")
            )
            return
        self.update_caption()
        self.feedback("مسیرها و قواعد انتخاب‌شده در حساب ویندوز شما ذخیره شد.")

    def save_plan(self):
        if not self.plan.city:
            QMessageBox.warning(
                self, tr("تنظیمات"), tr("برای ذخیره، ابتدا شهر را مشخص کنید.")
            )
            return
        self.save_plans([self.plan])

    def review_outside(self, plans):
        d = OutsideDialog(self, plans)
        ok = d.exec()
        if ok:
            self.stats = [metric_values(p) for p in self.analysis.plans]
            self.refresh()
            if d.remember.isChecked():
                self.save_plans(plans)
        d.deleteLater()
        return bool(ok)

    def outside(self):
        self.review_outside([self.plan])

    def request_export(self):
        d = QDialog(self)
        d.setWindowTitle(tr("خروجی اکسل"))
        d.setMinimumWidth(485)
        b = stack(d, 20, 14)
        b.addWidget(title("تهیهٔ گزارش اکسل", "title"))
        scope = combo(["همهٔ شهرها", tr("فقط ") + self.plan.name])
        mode = combo(
            [
                "یک فایل جامع با نقشهٔ شهرها",
                "فایل جداگانه برای هر شهر",
                "گزارش جامع و فایل‌های جداگانه",
            ]
        )
        b.addWidget(scope)
        b.addWidget(mode)
        b.addWidget(
            title(
                "گزارش‌ها با نام جدید ذخیره می‌شوند. در بازبینی، موارد بدون تصمیم در «خارج از شهر» می‌مانند.",
                "muted",
                True,
            )
        )
        b.addLayout(
            bar(button("ادامه", d.accept, "primary"), button("انصراف", d.reject), 1)
        )
        if not d.exec():
            d.deleteLater()
            return
        chosen = self.analysis.plans if scope.currentIndex() == 0 else [self.plan]
        kind = ("combined", "cities", "both")[mode.currentIndex()]
        d.deleteLater()
        if any(
            r.choice == PENDING for p in chosen for r in p.rows
        ) and not self.review_outside(chosen):
            return
        base = self.analysis.path.parent
        folder = QFileDialog.getExistingDirectory(
            self,
            tr("محل ذخیرهٔ گزارش‌ها"),
            str(ROOT.parent if base == ROOT / "docs/examples" else base),
        )
        if folder:
            self.run(
                "آماده‌سازی گزارش‌های اکسل",
                lambda show: export(self.analysis, chosen, folder, kind, show),
                self.done_export,
            )

    def done_export(self, files):
        box = QMessageBox(self)
        box.setWindowTitle(tr("پایان گزارش‌گیری"))
        box.setText(tr("{p0} فایل اکسل ذخیره شد.", p0=fa(len(files))))
        box.setInformativeText(str(files[0].parent))
        openfile = box.addButton(
            tr("باز کردن گزارش"), QMessageBox.ButtonRole.AcceptRole
        )
        folder = box.addButton(tr("نمایش پوشه"), QMessageBox.ButtonRole.ActionRole)
        box.addButton(tr("بستن"), QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() in (openfile, folder):
            QDesktopServices.openUrl(
                QUrl.fromLocalFile(
                    str(
                        files[0] if box.clickedButton() == openfile else files[0].parent
                    )
                )
            )

    def copyright(self):
        QDesktopServices.openUrl(QUrl("https://www.openstreetmap.org/copyright"))

    def help(self):
        QDesktopServices.openUrl(
            QUrl.fromLocalFile(
                str(ROOT / ("README.en.txt" if is_english() else "README.txt"))
            )
        )

    def closeEvent(self, event):
        if self.job:
            event.ignore()
            self.message.setText(
                tr("پردازش در حال انجام است؛ پس از پایان آن می‌توانید خارج شوید.")
            )
        else:
            event.accept()


def create_app(language=None):
    configure_language(language)
    QLocale.setDefault(QLocale("en_US" if is_english() else "fa_IR"))
    app = QApplication(sys.argv)
    app.setApplicationName("RahYar")
    app.setOrganizationName("RahYar")
    app.setLayoutDirection(
        Qt.LayoutDirection.LeftToRight
        if is_english()
        else Qt.LayoutDirection.RightToLeft
    )
    if not is_english():
        translator = QTranslator(app)
        if translator.load(
            "qtbase_fa", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
        ):
            app.installTranslator(translator)
            app.qt_translator = translator
    app.styleHints().setColorScheme(Qt.ColorScheme.Dark)
    app.setStyle("Fusion")
    palette = app.palette()
    for role, rgb in (
        (QPalette.ColorRole.Window, "#0b1429"),
        (QPalette.ColorRole.Base, "#0d182f"),
        (QPalette.ColorRole.Button, "#182743"),
        (QPalette.ColorRole.ButtonText, "#d9e9ff"),
        (QPalette.ColorRole.Text, "#edf4ff"),
        (QPalette.ColorRole.WindowText, "#e6efff"),
        (QPalette.ColorRole.PlaceholderText, "#8da4c7"),
        (QPalette.ColorRole.Highlight, "#1c5997"),
    ):
        palette.setColor(role, QColor(rgb))
    app.setPalette(palette)
    app.setFont(QFont(use_fonts(), 10))
    app.setStyleSheet(CSS)
    return app


def main():
    parser = argparse.ArgumentParser(
        description="RahYar — customer sales territory planning"
    )
    parser.add_argument(
        "--lang", choices=("fa", "en"), help="Interface and report language"
    )
    parser.add_argument("file", nargs="?", type=Path, help="Customer Excel workbook")
    options = parser.parse_args()
    app = create_app(options.lang)
    if not all(
        (ROOT / n).is_file()
        for n in ["atlas.db", "areas.json", "cities.json", "rasht.json"]
    ):
        QMessageBox.critical(
            None,
            tr("راه‌یار"),
            tr(
                "فایل‌های نقشه کنار برنامه پیدا نشدند. تمام پوشهٔ راه‌یار را با هم جابه‌جا کنید."
            ),
        )
        return 1
    w = Window()
    w.show()
    if options.file and options.file.suffix.lower() in (".xlsx", ".xlsm"):
        QTimer.singleShot(40, lambda: w.load_file(options.file))
    return app.exec()
