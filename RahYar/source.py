"""Read one explicitly selected worksheet. All column indices in memory are zero based."""

from __future__ import annotations

import re
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

from .i18n import is_english, tr

ROOT = (
    Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
)
TRANS = str.maketrans(
    "آأإٱىيكۀةؤ۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "ااااییکههو01234567890123456789"
)
FA = str.maketrans("0123456789,", "۰۱۲۳۴۵۶۷۸۹٬")


def fa(number):
    return str(number) if is_english() else str(number).translate(FA)


def text(value):
    return "" if value is None else " ".join(str(value).split())


def normalize(value):
    raw = unicodedata.normalize("NFKC", text(value)).lower().translate(TRANS)
    return re.sub("[ـًٌٍَُِّْٰ\u200e\u200f]", "", raw).replace("\u200c", " ")


def key(value):
    return re.sub("[^ا-یa-z0-9]", "", normalize(value))


def city_key(value):
    name = key(re.sub(r"^(?:شهرستان|شهر|استان)\s+", "", text(value)))
    return {
        "هشتپر": "تالش",
        "طالش": "تالش",
        "تالشهشتپر": "تالش",
        "هشتپرتالش": "تالش",
        "انزلی": "بندرانزلی",
        "اتاقور": "اطاقور",
        "بندرکیاشهر": "کیاشهر",
        "ابوموسی": "بوموسی",
    }.get(name, name)


FIELDS = {
    "address": ("آدرس", "نشانی", "آدرس مشتری", "آدرس محل کار", "address"),
    "city": ("شهر", "نام شهر", "شهر مشتری", "شهرستان", "city"),
    "province": ("استان", "نام استان", "province", "state"),
    "name": (
        "نام صنف",
        "نام فروشگاه",
        "نام مغازه",
        "نام مشتری",
        "نام شرکت",
        "نام",
        "عنوان",
        "name",
    ),
    "mobile": ("موبایل", "شماره همراه", "تلفن همراه", "همراه", "mobile"),
    "phone": ("تلفن", "تلفن ثابت", "شماره تماس", "phone"),
}


@dataclass(frozen=True)
class Mapping:
    sheet: str
    header: int
    address: int | None = None
    city: int | None = None
    province: int | None = None
    name: int | None = None
    mobile: int | None = None
    phone: int | None = None
    fixed_city: str = ""
    fixed_province: str = ""


def detect(sheet, row, headers):
    labels = list(map(key, headers))
    found = {}
    for field, names in FIELDS.items():
        options = list(map(key, names))
        index = next((labels.index(s) for s in options if s in labels), None)
        if index is None:
            index = next(
                (
                    i
                    for i, s in enumerate(labels)
                    if any(s.startswith(opt) for opt in options)
                    and len(s) < 24
                    and not (field == "city" and s.startswith("شهرک"))
                ),
                None,
            )
        if index is not None and index not in found.values():
            found[field] = index
    return Mapping(sheet, row, **found)


@dataclass
class Sheet:
    mapping: Mapping
    headers: tuple
    estimate: int
    report: bool


def labels(row):
    return tuple(text(v) or get_column_letter(i + 1) for i, v in enumerate(row))


def inspect(path):
    book = load_workbook(path, read_only=True, data_only=True, keep_links=False)
    sheets = []
    try:
        for ws in book.worksheets:
            best = -1
            info = None
            for num, row in enumerate(
                ws.iter_rows(
                    max_row=32, max_col=min(ws.max_column or 200, 512), values_only=True
                ),
                1,
            ):
                if not any(text(v) for v in row):
                    continue
                m = detect(ws.title, num, row)
                score = 10 * (m.address is not None) + sum(
                    getattr(m, f) is not None for f in FIELDS
                )
                if score > best:
                    last = max(i for i, v in enumerate(row) if text(v)) + 1
                    report_headers = {
                        "ردیفمبدا",
                        "مبنایتشخیص",
                        "شناسهراهیار",
                        "sourcerow",
                        "detectionreason",
                        "rahyarid",
                    }
                    is_report = bool(report_headers & set(map(key, row)))
                    info = Sheet(
                        m,
                        labels(row[:last]),
                        max(0, (ws.max_row or num) - num),
                        is_report,
                    )
                    best = score
                if score == 16:
                    break
            if info:
                sheets.append(info)
    finally:
        book.close()
    if not sheets:
        raise ValueError(tr("هیچ شیت دارای داده‌ای پیدا نشد."))
    return sorted(
        sheets,
        key=lambda s: (
            s.report,
            s.mapping.address is None,
            s.mapping.city is None,
            -s.estimate,
        ),
    )


def sheet_header(path, name, num):
    book = load_workbook(path, read_only=True, data_only=True, keep_links=False)
    try:
        ws = book[name]
        row = next(
            ws.iter_rows(
                min_row=num,
                max_row=num,
                max_col=min(ws.max_column or 200, 512),
                values_only=True,
            ),
            (),
        )
        if not any(text(v) for v in row):
            raise ValueError(tr("سطر انتخابی عنوان ندارد."))
        headers = labels(row[: max(i for i, v in enumerate(row) if text(v)) + 1])
        return Sheet(
            detect(name, num, headers),
            headers,
            max(0, (ws.max_row or num) - num),
            False,
        )
    finally:
        book.close()


def phone(value):
    digits = re.sub(r"[^0-9]", "", normalize(value))
    for prefix in ("0098", "98"):
        if digits.startswith(prefix) and len(digits) == len(prefix) + 10:
            digits = "0" + digits[len(prefix) :]
    if len(digits) == 10 and digits.startswith("9"):
        digits = "0" + digits
    return digits if 7 <= len(digits) <= 11 and len(set(digits)) > 1 else ""


def value(row, col):
    return text(row[col]) if col is not None and col < len(row) else ""


def read_data(path, m):
    if m.address is None:
        raise ValueError(tr("ستون آدرس را مشخص کنید."))
    selected = [getattr(m, f) for f in FIELDS if getattr(m, f) is not None]
    if len(selected) != len(set(selected)):
        raise ValueError(tr("برای هر مورد یک ستون متفاوت انتخاب کنید."))
    book = load_workbook(path, read_only=True, data_only=True, keep_links=False)
    records = []
    try:
        ws = book[m.sheet]
        if (ws.max_column or 0) > 512:
            raise ValueError(
                tr("فایل بیش از ۵۱۲ ستون دارد. یک نسخه با ستون‌های مورد نیاز تهیه کنید.")
            )
        data = ws.iter_rows(min_row=m.header)
        head = next(data, ())
        width = max(len(head), max(selected) + 1)
        if not head:
            raise ValueError(tr("سربرگ انتخابی خالی است."))
        for num, cells in enumerate(data, m.header + 1):
            row = [c.value for c in cells]
            if not any(text(v) for v in row):
                continue
            if len(row) > width:
                width = len(row)
            for i in (m.phone, m.mobile):
                if i is None or i >= len(row) or not isinstance(row[i], (int, float)):
                    continue
                digits = str(int(row[i])) if float(row[i]).is_integer() else str(row[i])
                fmt = cells[i].number_format or ""
                if re.fullmatch(r"0{7,15}", fmt):
                    digits = digits.zfill(len(fmt))
                elif len(digits) == 10 and digits.startswith("9"):
                    digits = "0" + digits
                row[i] = digits
            records.append((num, row))
    finally:
        book.close()
    if not records:
        raise ValueError(tr("زیر سربرگ انتخابی داده‌ای پیدا نشد."))
    for _, row in records:
        row.extend([None] * (width - len(row)))
    return labels([c.value for c in head] + [None] * (width - len(head))), records
