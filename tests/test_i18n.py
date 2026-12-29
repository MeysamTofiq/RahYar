"""Run against synthetic data only: python -B -X utf8 .rsh_work/test_i18n.py."""

import json
import re
import sys
from pathlib import Path
from string import Formatter
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from openpyxl import load_workbook
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractButton, QLabel, QLineEdit

from RahYar.app import Window, create_app
from RahYar.core import CHOICES, OUT, PENDING, TRANSFER, analyze
from RahYar.i18n import EN, configure, tr
from RahYar.reports import ALL, export
from RahYar.source import fa, inspect
from RahYar.ui import Country, ImportDialog, OutsideDialog, RoutesDialog, combo

WORK = Path(__file__).resolve().parent / ".work"
WORK.mkdir(exist_ok=True)


def signature(analysis):
    return [
        (
            p.tag,
            p.names,
            [
                (r.num, r.values, r.region, r.place, r.point, r.choice, r.review)
                for r in p.rows
            ],
        )
        for p in analysis.plans
    ]


def check_catalog():
    formatter = Formatter()

    def fields(s):
        return {name for _, name, _, _ in formatter.parse(s) if name is not None}

    for source, target in EN.items():
        assert fields(source) == fields(target), (source, target)


def check_links(book):
    for sheet in book:
        for row in sheet:
            for cell in row:
                if cell.hyperlink and cell.hyperlink.location:
                    location = cell.hyperlink.location
                    name = location.rsplit("!", 1)[0].strip("'").replace("''", "'")
                    assert name in book.sheetnames, (
                        sheet.title,
                        cell.coordinate,
                        location,
                    )


check_catalog()
app = create_app("en")
assert app.layoutDirection() == Qt.LayoutDirection.LeftToRight
assert fa("1,234") == "1,234"
demo = Path("RahYar/docs/examples/four-cities.xlsx")
original = demo.read_bytes()
mapping = inspect(demo)[0].mapping
english = analyze(demo, mapping)
configure("fa")
assert fa("1,234") == "۱٬۲۳۴"
persian = analyze(demo, mapping)
assert signature(english) == signature(persian)
configure("en")

choices = combo(CHOICES)
for raw in CHOICES:
    choices.setCurrentText(raw)
    assert choices.currentValue() == raw
    assert choices.currentText() == tr(raw)

window = Window()
window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
window.resize(1480, 940)
window.show()
app.processEvents()
window.grab()
country = window.findChild(Country)
assert len(country.province_names) == 31
assert len(country.province_points) == 31
assert len(country.province_labels) == 31
assert window.windowTitle().startswith("RahYar")
assert all(
    not re.search("[آ-ی]", item.text()) for item in window.findChildren(QAbstractButton)
)
assert all(
    not re.search("[آ-ی]", item.placeholderText())
    for item in window.findChildren(QLineEdit)
)
assert all(not re.search("[آ-ی]", item.text()) for item in window.findChildren(QLabel))
dialog = ImportDialog(window, demo, inspect(demo))
dialog.check()
assert dialog.mapping == mapping
window.show_analysis(english)
app.processEvents()
window.grab()
assert window.total.text() == "15 rows  •  4 cities"
assert window.heading.text() == "Sales dashboard"
assert window.stats[0] == (12, 5, 3, 6)
assert window.chart.parts == (6, 3, 3)
assert window.customers.horizontalHeaderItem(5).text() == "Status"
assert all(
    not re.search("[آ-ی]", window.customers.item(i, 5).text())
    for i in range(window.customers.rowCount())
)
assert all(
    not re.search("[آ-ی]", item.text()) for item in window.findChildren(QAbstractButton)
)
for width, height in ((1480, 940), (1240, 800), (1030, 660)):
    window.resize(width, height)
    app.processEvents()
    window.grab()
    assert window.width() == width, (width, window.width(), window.minimumSizeHint())
window.resize(1480, 940)
outside = OutsideDialog(window, english.plans)
assert any(w.currentValue() == PENDING for _, _, w in outside.choices)
outside.keep()
outside.apply()
assert all(r.choice == OUT for p in english.plans for r in p.rows if r.outside)
window.refresh()
assert window.chart.parts == (9, 3, 0)
window.map_btn.click()
app.processEvents()
assert not window.bottom.isVisible()
window.overview_btn.click()
route = RoutesDialog(window, window.plan, None)
assert route.windowTitle() == "Configure sales territories"
assert route.names.toPlainText().splitlines() == window.plan.names
route.reject()

with TemporaryDirectory(dir=WORK) as folder:
    analysis = analyze(demo, mapping)
    origin = analysis.plans[0]
    target = next(r for r in origin.rows if r.outside)
    origin.decide([target], TRANSFER)
    files = export(analysis, analysis.plans, folder, "both")
    assert len(files) == 6
    book = load_workbook(files[0], data_only=True)
    try:
        assert "All customers" in book.sheetnames
        assert "Report guide" in book.sheetnames
        assert all(not ws.sheet_view.rightToLeft for ws in book)
        rows = list(book["All customers"].values)
        assert rows[0][: len(analysis.headers)] == analysis.headers
        assert "Source row" in rows[0] and "Detection reason" in rows[0]
        source_column = rows[0].index("Source row")
        assert [r[source_column] for r in rows[1:]] == list(range(2, 17))
        assert [r[: len(analysis.headers)] for r in rows[1:]] == [
            tuple(r.values) for p in analysis.plans for r in p.rows
        ]
        check_links(book)
    finally:
        book.close()
    configure("fa")
    fa_analysis = analyze(demo, mapping)
    (fa_file,) = export(fa_analysis, fa_analysis.plans, folder)
    book = load_workbook(fa_file, data_only=True)
    try:
        assert ALL in book.sheetnames
        assert book[ALL].sheet_view.rightToLeft
        check_links(book)
    finally:
        book.close()
    configure("en")

assert demo.read_bytes() == original
window.close()
print(
    json.dumps(
        {
            "catalog_entries": len(EN),
            "languages": ["fa", "en"],
            "identical_analysis": True,
            "english_reports_and_links": True,
            "original_unchanged": True,
        }
    )
)
