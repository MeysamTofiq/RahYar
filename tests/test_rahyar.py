"""Run `python -B -X utf8 .rsh_work/test_rahyar.py` from the workspace root."""

from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest
import json
from zipfile import ZipFile
from openpyxl import Workbook, load_workbook

sys.path.insert(0, ".")
from RahYar.app import create_app
from RahYar.core import Plan, Record, PENDING, REVIEW, TRANSFER, SEPARATE, analyze, infer_city
from RahYar.geo import find_city, provinces
from RahYar.reports import export, partition, ALL
from RahYar.source import inspect, key, phone

WORK = Path(__file__).resolve().parent / ".work"
WORK.mkdir(exist_ok=True)


def setUpModule():
    global app
    app = create_app()


class RouteTests(unittest.TestCase):
    def test_nationwide(self):
        self.assertEqual(31, len(provinces()))
        self.assertIsNone(find_city("رودبار"))
        self.assertNotEqual(find_city("رود بار", "گیلان"), find_city("رودبار", "کرمان"))
        self.assertEqual(find_city("طالش"), find_city("تالش ( هشت پر )"))
        self.assertEqual("شهرکرد", find_city("شهرکرد").name)
        self.assertEqual("اراک", infer_city("استان مرکزی، شهرستان اراک، بخش مرکزی"))
        self.assertFalse(infer_city("جاده قم"))
        self.assertEqual(key("آج‌بیشه"), key("اج بيشه"))
        self.assertEqual("09120000123", phone("+۹۸ ۹۱۲ ۰۰۰۰۱۲۳"))

    def test_routes(self):
        for name, road in [("اراک", "جاده قم"), ("یزد", "جاده بافق"), ("مهران", "جاده پایانه مرزی مهران")]:
            c = find_city(name)
            p = Plan(name, c.province, c, [Record(2, [], road)])
            p.setup()
            self.assertIn(road, p.names)
            self.assertEqual(p.rows[0].region, road)
            self.assertFalse(p.rows[0].outside)
            p.setup("count", 6)
            self.assertEqual(len(set(p.names)), 6)
            p.setup("manual", [road, "منطقه آزمایشی راهیار ۹۴۳۱"])
            self.assertTrue(p.axes[1].inferred)
            self.assertEqual(p.rows[0].region, road)

    def test_import_decisions_and_export(self):
        with TemporaryDirectory(dir=WORK) as d:
            root = Path(d)
            path = root / "ورودی.xlsx"
            wb = Workbook()
            ws = wb.active
            ws.append(["مشتریان"])
            ws.append(["استان", "موبایل", "نشانی", "نام مشتری", "شهر"])
            for i, addr in enumerate(
                [
                    "رشت، بلوار امام رضا(جاده کوچصفهان)",
                    "استان گیلان، شهرستان رشت، شهر خمام، خیابان امام",
                    "سنگر - جاده کوچصفهان",
                    None,
                    "شهر رشت، گلسار",
                ]
            ):
                ws.append(["گیلان", 9120000123 if i == 0 else "۰۹۱۲۰۰۰۰۱۲۳", addr, "مغازه", "رشت"])
            ws.append(["گیلان", None, "خمام - بلوار امام", "نمونه", "خمام"])
            ws.append(["گیلان", None, "نشانی ناشناخته", "نمونه", "شهر ناموجود"])
            wb.save(path)
            original = path.read_bytes()
            m = inspect(path)[0].mapping
            self.assertEqual((m.header, m.address, m.city, m.name), (2, 2, 4, 3))
            a = analyze(path, m)
            self.assertEqual(a.total, 7)
            p = a.plans[0]
            self.assertFalse(p.rows[0].outside)
            self.assertEqual(p.rows[0].region, "جاده لاهیجان")
            self.assertEqual(p.rows[1].choice, PENDING)
            self.assertEqual(p.rows[2].place, "سنگر")
            self.assertEqual(p.rows[3].region, REVIEW)
            self.assertEqual(a.plans[-1].rows[0].region, REVIEW)
            self.assertEqual(len(a.duplicates["09120000123"]), 5)
            p.decide([p.rows[1]], TRANSFER, True)
            p.decide([p.rows[2]], SEPARATE)
            config = json.loads(json.dumps(p.settings()))
            p2 = Plan(p.name, p.province, p.city, [Record(108, [], "خمام - میدان اصلی")])
            p2.setup(config=config)
            self.assertEqual(p2.rows[0].choice, TRANSFER)
            dests = partition(a.plans)
            self.assertEqual(len(next(g for g in dests if g.name == "خمام").entries), 2)
            out = export(a, a.plans, root, "both")
            self.assertEqual(len(out), 4)
            self.assertEqual(original, path.read_bytes())
            for f in out:
                with ZipFile(f) as z:
                    self.assertIsNone(z.testzip())
            book = load_workbook(out[0], read_only=True, data_only=True)
            try:
                rows = list(book[ALL].values)[1:]
                self.assertEqual([r[12] for r in rows], list(range(3, 10)))
                self.assertEqual(rows[0][1], "09120000123")
                self.assertTrue(any("مستقل" in n and "سنگر" in n for n in book.sheetnames))
            finally:
                book.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
