import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from math import dist

sys.path.insert(0, ".")
from RahYar.app import create_app, Window
from RahYar.ui import OutsideDialog, ImportDialog, RoutesDialog
from RahYar.source import inspect
from RahYar.core import analyze, OUT
from PySide6.QtCore import Qt, QPoint, QPointF
from PySide6.QtTest import QTest
from openpyxl import Workbook

WORK = Path(__file__).resolve().parent / ".work"
WORK.mkdir(exist_ok=True)


def grab(w, name):
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    w.show()
    app.processEvents()
    print(name, w.size(), w.minimumSizeHint(), flush=True)
    assert w.grab().save(str(WORK / (name + ".png")))


app = create_app()
print("font", app.font().family(), flush=True)
w = Window()
w.resize(1240, 800)
grab(w, "home-win")
book = Workbook()
sheet = book.active
sheet.title = "فروش"
sheet.append(["عنوان", "شهر", "نشانی", "موبایل", "استان"])
addresses = [
    "رشت، بلوار امام رضا (جاده کوچصفهان)",
    "رشت - گلسار، خیابان ۱۰۱",
    "رشت، میدان گیل",
    "رشت، میدان انتظام",
    "خمام - خیابان امام خمینی",
    "سنگر - جاده کوچصفهان",
    "رشت، بلوار معلم",
    "رشت - شهرداری",
    "رشت، جاده انزلی",
    "آبادی آتشگاه، گاراژ",
    "",
    "آدرس نامشخص",
]
for i, addr in enumerate(addresses):
    sheet.append(["فروشگاه نمونه", "رشت", addr, "", "گیلان"])
for n, pr, addr in [
    ("اراک", "مرکزی", "جاده قم"),
    ("یزد", "یزد", "جاده بافق"),
    ("مهران", "ایلام", "جاده پایانه مرزی مهران"),
]:
    sheet.append(["فروشگاه نمونه", n, addr, "", pr])
work = TemporaryDirectory(dir=WORK)
p = Path(work.name) / "synthetic.xlsx"
book.save(p)
dialog = ImportDialog(w, p, inspect(p))
grab(dialog, "import-win")
dialog.check()
result = analyze(p, dialog.mapping)
result.mapping = type(dialog.mapping)("فروش", 1, 2, 1, 4, 0, 3, None)
w.show_analysis(result)
grab(w, "dashboard-win")
assert len(w.filtered) == len(addresses)
assert w.stats[0] == (12, 5, 3, 6)
assert w.chart.parts == (6, 3, 3)
assert w.map.tilted and not w.map.online
w.metrics[2].click()
assert len(w.filtered) == 3 and all(r.outside for r in w.filtered)
w.metrics[3].click()
assert len(w.filtered) == 6 and all(r.review for r in w.filtered)
w.metrics[0].click()
assert len(w.filtered) == 12
w.map_btn.click()
app.processEvents()
assert w.map.isVisible() and not w.bottom.isVisible()
for tilt in (True, False):
    if w.map.tilted != tilt:
        w.tilt.click()
    app.processEvents()
    w.map.grab()
    v = w.map.view
    assert len(v.labels) == 5 and (v.scale_y < v.scale) == tilt
    for axis in w.plan.axes:
        assert dist(axis.end, v.to_local(v.to_screen(axis.end))) < 1e-8
    anchor = QPointF(201.0, 198.0)
    before = v.to_local(anchor)
    w.map.change_zoom(3.2, anchor)
    app.processEvents()
    w.map.grab()
    assert w.map.buildings_available
    assert dist(before, w.map.view.to_local(anchor)) < 1e-8
    w.map.home()
    app.processEvents()
    w.map.grab()
w.tilt.click()
w.overview_btn.click()
app.processEvents()
w.map.grab()
assert w.bottom.isVisible()
mouse = Qt.MouseButton.LeftButton
no = Qt.KeyboardModifier.NoModifier
QTest.mouseClick(w.map, mouse, no, w.map.view.labels[0].center().toPoint())
assert len(w.filtered) == 3 and w.map.active == 0
w.show_all()
w.customers_btn.click()
app.processEvents()
assert not w.map.isVisible() and w.bottom.isVisible()
w.overview_btn.click()
app.processEvents()
QTest.mouseClick(
    w.customers.viewport(),
    Qt.MouseButton.LeftButton,
    Qt.KeyboardModifier.NoModifier,
    w.customers.visualItemRect(w.customers.item(0, 0)).center(),
)
assert w.selected()[0].num == 2
w.select_route(0)
assert all(r.region == "جاده انزلی" for r in w.filtered)
w.show_all()
outside = OutsideDialog(w, result.plans)
grab(outside, "outside-win")
outside.keep()
outside.apply()
assert all(r.choice == OUT for r in w.plan.rows if r.outside)
w.refresh()
assert w.chart.parts == (9, 3, 0)
app.processEvents()
cell = w.customers.item(1, 1)
w.customers.scrollToItem(cell)
QTest.mouseClick(w.customers.viewport(), mouse, no, w.customers.visualItemRect(cell).center())
assert [r.num for r in w.selected()] == [3]
w.marker.click()
assert w.map.marking
at = QPoint(225, 136)
expected = w.map.view.to_local(at)
QTest.mouseClick(w.map, mouse, no, at)
assert dist(w.plan.rows[1].manual_point, expected) < 1e-6
assert not w.map.marking
end = w.map.view.to_screen(w.plan.axes[0].end)
pos = end.toPoint() - QPoint(0, 15)
offset = QPoint(-22, 17)
expected = w.map.view.to_local(end + offset)
QTest.mousePress(w.map, mouse, no, pos)
QTest.mouseMove(w.map, pos + offset)
QTest.mouseRelease(w.map, mouse, no, pos + offset)
assert dist(w.plan.axes[0].end, expected) < 1e-6
routes = RoutesDialog(w, w.plan, None)
grab(routes, "routes-win")
routes.reject()
w.resize(1030, 660)
w.city.setCurrentIndex(1)
grab(w, "compact-win")
w.close()
work.cleanup()
print("Dashboard, charts, projections, filtering, zoom, pin dragging and marking passed.")
