"""Build new Excel workbooks and verify their row partitions before publication."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import re

from xlsxwriter import Workbook

from .core import PENDING, REVIEW, SEPARATE, TRANSFER
from .geo import find_city
from .i18n import is_english, tr
from .maps import NAVY, color, report_map
from .source import fa, key, value

SUMMARY = "راهنمای گزارش"
ALL = "تمام مشتریان"
AUDIT = "بازبینی و اصلاحات"
DUP = "شماره‌های تکراری"
EXTRAS = (
    "شهر مبدا",
    "مکان پیشنهادی",
    "شهر گزارش",
    "منطقه فروش",
    "مسیر پیشنهادی",
    "وضعیت",
    "مبنای تشخیص",
    "ردیف مبدا",
    "شیت مبدا",
    "نشانی بررسی‌شده",
    "طول تقریبی",
    "عرض تقریبی",
    "بازگشت",
)


@dataclass
class Destination:
    plan: object
    name: str
    province: str
    entries: list = field(default_factory=list)

    @property
    def title(self):
        return self.name + (" • " + self.province if self.province else "")


def partition(plans):
    groups = {p.tag: Destination(p, p.name, p.province) for p in plans}
    expected = []
    for p in plans:
        for r in p.rows:
            expected.append(r.num)
            tag = p.tag
            if r.choice == TRANSFER:
                city = find_city(r.place, p.province) or find_city(r.place)
                tag = city.tag if city else key(p.province) + "/" + key(r.place)
                if tag not in groups:
                    groups[tag] = Destination(
                        None,
                        city.name if city else r.place,
                        city.province if city else p.province,
                    )
            groups[tag].entries.append((p, r))
    result = [d for d in groups.values() if d.entries]
    actual = [r.num for d in result for p, r in d.entries]
    if sorted(actual) != sorted(expected) or len(set(actual)) != len(actual):
        raise ValueError(tr("تطابق شماره ردیف‌های ورودی و گزارش برقرار نیست."))
    return result


def bucket(r):
    if r.choice == TRANSFER:
        return tr("منتقل‌شده به مقصد")
    if r.choice == SEPARATE:
        return tr("مستقل • ") + r.place
    return r.region


def safe(s):
    s = re.sub(r'[\[\]:*?"<>/\\|\x00-\x1f]', " ", s).strip(" .'")
    return s or tr("گزارش")


def link(sheet, row=1):
    return "internal:'" + tr(sheet).replace("'", "''") + "'!A" + str(row)


class Report:
    def __init__(self, book, analysis):
        self.book = book
        self.data = analysis
        self.taken = {tr(n).casefold() for n in (SUMMARY, ALL, AUDIT, DUP, "History")}
        self.styles = {}
        self.seen = []

    def style(
        self, bg="white", fg=NAVY, size=10, bold=False, align="center", underline=False
    ):
        k = (bg, fg, size, bold, align, underline)
        if k not in self.styles:
            self.styles[k] = self.book.add_format(
                {
                    "font_name": "Tahoma",
                    "font_size": size,
                    "font_color": fg,
                    "bg_color": bg,
                    "bold": bold,
                    "align": "left" if is_english() and align == "right" else align,
                    "valign": "vcenter",
                    "text_wrap": True,
                    "reading_order": 1 if is_english() else 2,
                    "underline": underline,
                }
            )
        return self.styles[k]

    def unique(self, title):
        base = safe(tr(title))
        candidate = base[:31].strip("'")
        i = 1
        while candidate.casefold() in self.taken:
            i += 1
            suffix = " " + str(i)
            candidate = base[: 31 - len(suffix)] + suffix
        self.taken.add(candidate.casefold())
        return candidate

    def sheet(self, name, tint=NAVY):
        ws = self.book.add_worksheet(tr(name))
        if not is_english():
            ws.right_to_left()
        ws.hide_gridlines(2)
        ws.set_tab_color(tint)
        ws.set_landscape()
        ws.fit_to_pages(1, 0)
        ws.set_zoom(85)
        ws.set_margins(0.2, 0.2, 0.4, 0.4)
        return ws

    def write_rows(self, name, entries, title, tint, source_index=False):
        ws = self.sheet(name, tint)
        m = self.data.mapping
        labels = self.data.headers + tuple(tr(s) for s in EXTRAS)
        base = len(self.data.headers)
        widths = [
            50 if j == m.address else 26 if j == m.name else 18 for j in range(base)
        ]
        widths += [16, 22, 18, 22, 22, 20, 48, 14, 20, 48, 16, 16, 20]
        ws.set_row(0, 36)
        for i, s in enumerate(labels):
            ws.set_column(i, i, widths[i])
            ws.write_string(
                0, i, s, self.style(tint if i >= base else NAVY, "white", 10, True)
            )
        ws.write_url(
            0,
            0,
            link(title),
            self.style(tint, "white", 10, True, "center", True),
            labels[0],
        )
        ws.freeze_panes(1, 1)
        if entries:
            ws.autofilter(0, 0, len(entries), len(labels) - 2)
        ws.repeat_rows(0)
        for i, (dest, plan, r) in enumerate(entries, 1):
            bg = "#FFF5DF" if r.review else ("#F1F6FA" if i % 2 == 0 else "#FFFFFF")
            info = " • ".join(
                s
                for s in [
                    r.reason,
                    r.caution,
                    (tr("قبلی: ") + tr(r.previous)) if r.previous else "",
                ]
                if s
            )
            coords = (
                tuple(round(v, 5) for v in plan.city.coords(r.point))
                if plan.city and r.point
                else ("", "")
            )
            extra = [
                plan.name,
                r.place,
                dest.name,
                tr(bucket(r)),
                r.suggested,
                tr(r.status),
                info,
                r.num,
                m.sheet,
                r.address,
                *coords,
            ]
            ws.set_row(
                i,
                min(
                    185,
                    max(
                        39,
                        17
                        * (
                            1
                            + max(
                                len(info),
                                len(r.address),
                                len(value(r.values, m.address)),
                            )
                            // 44
                        ),
                    ),
                ),
            )
            for j, v in enumerate(r.values + extra):
                fmt = self.style(
                    bg,
                    NAVY,
                    10,
                    False,
                    "right"
                    if j in (m.address, m.name, base + 6, base + 9)
                    else "center",
                )
                if j == base + 3:
                    fmt = self.style("#EBF0F6", tint, 10, True)
                if j == base + 5:
                    fmt = self.style(
                        "#FFE6AF" if r.review else "#DDF3ED",
                        "#874308" if r.review else "#076255",
                        10,
                        True,
                    )
                if isinstance(v, (date, datetime)):
                    v = v.isoformat()
                if isinstance(v, str):
                    ws.write_string(i, j, v, fmt)
                else:
                    ws.write(i, j, v, fmt)
            ws.write_url(
                i,
                len(labels) - 1,
                link(title),
                self.style(bg, "#0C638D", 10, True, "center", True),
                tr("راهنما"),
            )
            if source_index:
                self.seen.append(r.num)

    def city(self, dest, guide, overall):
        p = dest.plan
        ws = self.sheet(guide, "#008576")
        ws.set_column(0, 0, 30)
        ws.set_column(1, 2, 14)
        ws.set_column(3, 3, 34)
        ws.set_column(4, 4, 3)
        ws.set_column(5, 14, 10)
        ws.set_default_row(26)
        ws.set_row(0, 43)
        ws.merge_range(
            "A1:O1",
            tr("راه‌یار   |   مسیرهای فروش  •  ") + dest.title,
            self.style(NAVY, "white", 16, True),
        )
        ws.merge_range(
            "A2:D2",
            tr(
                "مجموع {p0} مشتری   •   {p1} نیازمند بازبینی",
                p0=fa(len(dest.entries)),
                p1=fa(sum(r.review for _, r in dest.entries)),
            ),
            self.style("#DDF3ED", "#076255", 11, True),
        )
        ws.merge_range(
            "F2:O2",
            tr("محدوده‌های پیشنهادی و موقعیت تقریبی محله‌ها و معابر"),
            self.style("#E4EEF5", NAVY, 11, True),
        )
        for i, h in enumerate(("فهرست مسیر", "ردیف‌ها", "بازبینی", "محل‌های پرتکرار")):
            ws.write_string(2, i, tr(h), self.style("#31536D", "white", 10, True))
        grouped = {n: [] for n in (p.names if p else [])}
        for src, r in dest.entries:
            grouped.setdefault(bucket(r), []).append((dest, src, r))
        for i, (reg, items) in enumerate(grouped.items(), 3):
            tint = (
                color(p.names.index(reg))
                if p and reg in p.names
                else ("#A45B16" if reg == REVIEW else "#506477")
            )
            ws.set_row(i, 33)
            fmt = self.style(tint, "white", 10, True, "center", True)
            if items:
                title = self.unique((dest.name + " • " if overall else "") + tr(reg))
                items.sort(key=lambda v: (not v[2].review, v[2].place, v[2].num))
                self.write_rows(title, items, guide, tint, True)
                ws.write_url(i, 0, link(title), fmt, tr(reg))
            else:
                ws.write_string(i, 0, tr(reg), fmt)
            ws.write_number(i, 1, len(items), self.style("#EFF5F8", tint, 12, True))
            ws.write_number(
                i,
                2,
                sum(r.review for _, _, r in items),
                self.style("#FFF2DC", "#8B510B", 11, True),
            )
            places = Counter(r.place for _, _, r in items if r.place)
            ws.write_string(
                i,
                3,
                "، ".join(s for s, _ in places.most_common(3)),
                self.style("#EFF5F8", NAVY, 9),
            )
        line = 4 + len(grouped)
        ws.merge_range(line, 0, line, 3, "", self.style("#D9EEF4"))
        ws.write_url(
            line,
            0,
            link(SUMMARY),
            self.style("#D9EEF4", "#17567D", 10, True, "center", True),
            tr("بازگشت به گزارش جامع"),
        )
        ws.merge_range(
            line + 1,
            0,
            line + 2,
            3,
            tr(
                "با کلیک روی نام مسیر، فهرست آن باز می‌شود. موارد زرد به بازبینی نیاز دارند. شماره ردیف مبدا به فایل ورودی مربوط است."
            ),
            self.style("#F1F5F8", NAVY, 10, False, "right"),
        )
        if p and p.city:
            png = BytesIO(report_map(p))
            ws.insert_image(
                "F3",
                "map.png",
                {
                    "image_data": png,
                    "x_scale": 0.82,
                    "y_scale": 0.82,
                    "description": tr("نقشه ") + p.name,
                },
            )
            ws.merge_range(
                "F18:O18",
                tr("خط‌چین: مسیر یا مرز تقریبی   •   نقاط، موقعیت دقیق مشتری نیستند."),
                self.style("#FFF1D8", "#73410C", 9),
            )
        else:
            ws.merge_range(
                "F3:O7",
                tr("برای این گروه نقشهٔ مستقل محاسبه نشده است."),
                self.style("#F4F7F9"),
            )
        ws.merge_range("F19:O19", "", self.style("#F1F5F8"))
        ws.write_url(
            "F19",
            "https://www.openstreetmap.org/copyright",
            self.style("#F1F5F8", "#245379", 9, False, "center", True),
            "© OpenStreetMap contributors  •  ODbL  •  Geofabrik",
        )

    def build(self, groups, progress):
        ws = self.sheet(SUMMARY)
        ws.activate()
        for i, width in enumerate([26, 20, 17, 17, 17, 23]):
            ws.set_column(i, i, width)
        ws.set_default_row(29)
        ws.set_row(0, 44)
        rows = [(d, p, r) for d in groups for p, r in d.entries]
        rows.sort(key=lambda v: v[2].num)
        ws.merge_range(
            "A1:F1",
            tr("راه‌یار   |   گزارش منطقه‌بندی مشتریان فروش"),
            self.style(NAVY, "white", 16, True),
        )
        ws.merge_range(
            "A2:F2",
            tr(
                "{p0} ردیف    •    {p1} مقصد گزارش    •    فایل: {p2}",
                p0=fa(len(rows)),
                p1=fa(len(groups)),
                p2=self.data.path.name,
            ),
            self.style("#DDF3ED", "#086457", 10, True),
        )
        for i, n in enumerate((ALL, AUDIT, DUP)):
            ws.merge_range(2, i * 2, 2, i * 2 + 1, "", self.style("#DCF0F7"))
            ws.write_url(
                2,
                i * 2,
                link(n),
                self.style("#DCF0F7", "#175C8B", 10, True, "center", True),
                tr(n),
            )
        for j, n in enumerate(
            ("شهر و نقشه", "استان", "تعداد", "خارج از مبدا", "بازبینی", "منتظر تصمیم")
        ):
            ws.write_string(4, j, tr(n), self.style("#2F536D", "white", 11, True))
        for i, d in enumerate(groups, 5):
            progress(tr("تهیهٔ گزارش ") + d.name)
            guide = self.unique(tr("راهنمای ") + d.name)
            ws.write_url(
                i,
                0,
                link(guide),
                self.style("#008576", "white", 10, True, "center", True),
                d.name,
            )
            for j, v in enumerate(
                (
                    d.province,
                    len(d.entries),
                    sum(r.outside for _, r in d.entries),
                    sum(r.review for _, r in d.entries),
                    sum(r.choice == PENDING for _, r in d.entries),
                ),
                1,
            ):
                ws.write(i, j, v, self.style("#EAF4F8" if i % 2 else "#F3F7F8"))
            self.city(d, guide, len(groups) > 1)
        if sorted(self.seen) != [r.num for d, p, r in rows]:
            raise ValueError(tr("کنترل یکتایی ردیف‌های مسیرها موفق نبود."))
        i = 6 + len(groups)
        ws.merge_range(
            i,
            0,
            i + 1,
            5,
            tr(
                "هر ردیف فقط یک‌بار در فهرست‌های مسیر شمرده شده است. فهرست جامع و بازبینی برای پیگیری هستند. موارد منتظر تصمیم موقتاً در «خارج از شهر» قرار گرفته‌اند."
            ),
            self.style("#FFF4DF", "#724111", 10),
        )
        self.write_rows(ALL, rows, SUMMARY, "#145C8E")
        self.write_rows(
            AUDIT,
            [
                t
                for t in rows
                if t[2].review or t[2].choice or t[2].caution or t[2].previous
            ],
            SUMMARY,
            "#935619",
        )
        dup = self.sheet(DUP, "#A76123")
        dup.set_column(0, 0, 28)
        dup.set_column(1, 1, 18)
        dup.set_column(2, 2, 65)
        dup.set_default_row(30)
        for j, s in enumerate(
            ("شماره تلفن یا همراه", "تعداد ردیف", "شماره ردیف‌های مبدا در همین گزارش")
        ):
            dup.write_string(0, j, tr(s), self.style(NAVY, "white", 10, True))
        ids = set(self.seen)
        line = 1
        for number, nums in self.data.duplicates.items():
            matched = sorted(ids.intersection(nums))
            if len(matched) < 2:
                continue
            for j, s in enumerate((number, len(matched), "، ".join(map(fa, matched)))):
                dup.write(line, j, s, self.style("#F2F7F9"))
            line += 1
        dup.write_url(
            line + 1, 0, link(SUMMARY), self.style("#DDF2EB"), tr("بازگشت به راهنما")
        )


def export(analysis, plans, folder, mode="combined", progress=lambda s: None):
    groups = partition(plans)
    root = Path(folder)
    jobs = []
    if mode in ("combined", "both"):
        jobs.append((tr("گزارش جامع مشتریان"), groups))
    if mode in ("cities", "both"):
        jobs.extend((tr("گزارش ") + d.title, [d]) for d in groups)
    if not jobs:
        raise ValueError(tr("هیچ شهری برای گزارش انتخاب نشده است."))
    root.mkdir(parents=True, exist_ok=True)
    created = []
    with TemporaryDirectory(dir=root, prefix=".rahyar-") as tmp:
        for i, (name, subset) in enumerate(jobs):
            stage = Path(tmp) / f"{i}.xlsx"
            with Workbook(
                stage,
                {"strings_to_formulas": False, "strings_to_urls": False, "tmpdir": tmp},
            ) as book:
                Report(book, analysis).build(subset, progress)
            with ZipFile(stage) as archive:
                if archive.testzip() is not None:
                    raise ValueError(tr("کنترل سلامت اکسل ناموفق بود."))
        for i, (name, subset) in enumerate(jobs):
            dest = root / (safe(name) + ".xlsx")
            suffix = 1
            while dest.exists() or dest.resolve() == analysis.path.resolve():
                suffix += 1
                dest = root / (safe(name) + f" ({suffix}).xlsx")
            (Path(tmp) / f"{i}.xlsx").rename(dest)
            created.append(dest)
    return created
