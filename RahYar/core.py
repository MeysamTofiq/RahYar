"""Address matching, review decisions, and sales territories."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from functools import lru_cache
import math
from pathlib import Path
import re

from .geo import (
    Axis,
    City,
    LOCAL,
    MAJOR,
    StreetMap,
    axis_distance,
    cities,
    contains,
    distance,
    find_city,
    nearest,
    provinces,
)
from .source import Mapping, city_key, key, normalize, phone, read_data, text, value
from .i18n import tr

REVIEW = "نیاز به تأیید"
OUT = "خارج از شهر"
PENDING = "در انتظار تصمیم"
SEPARATE = "شیت مستقل"
TRANSFER = "گزارش مقصد"
CHOICES = (PENDING, OUT, SEPARATE, TRANSFER)
SPLIT = re.compile(r"[،,؛;|/–—]+|\s*-\s*")
NAMED = re.compile(r"^(شهر|آبادی|ابادی|روستای|روستا)\s+(.+)")
ROAD = re.compile(
    r"^(جاده|بلوار|بزرگراه|ازادراه|خیابان|کوچه|فلکه|میدان|کیلومتر|مسیر|به سمت|کوی|محله|پل|بعد از|قبل از|خ |بل |ج )"
)


def parts(address):
    return [s.strip() for s in SPLIT.split(address) if key(s)]


def infer_city(address, province=""):
    chunks = parts(address)
    for s in chunks:
        if s.startswith("شهر "):
            return text(s[4:]).split("،")[0]
    for s in chunks[:3]:
        if s.startswith("شهرستان "):
            return text(s[8:])
        if city_key(s) in provinces() and (
            s.startswith("استان ")
            or len(chunks) > 1
            and city_key(chunks[1]) in cities()
        ):
            continue
        if ROAD.match(normalize(s)):
            break
        for n in range(min(4, len(s.split())), 0, -1):
            name = " ".join(s.split()[:n])
            if find_city(name, province):
                return name
        break
    return ""


def cleaned(values, m):
    addr, prov = value(values, m.address), value(values, m.province)
    caution = ""
    if (
        city_key(prov) not in provinces()
        and len(prov) > 18
        and (SPLIT.search(prov) or "خیابان" in prov)
    ):
        addr, prov = prov, ""
        caution = tr("احتمال جابه‌جایی ستون‌ها؛ نشانی از ستون استان خوانده شد.")
    first = city_key(parts(addr)[0]) if key(addr) else ""
    prov = m.fixed_province or provinces().get(city_key(prov), "")
    if not prov and first in provinces() and not find_city(parts(addr)[0]):
        prov = provinces()[first]
    name = m.fixed_city or value(values, m.city) or infer_city(addr, prov)
    if not name and find_city(m.sheet, prov):
        name = m.sheet
    return name, prov, addr, caution


@dataclass
class Record:
    num: int
    values: list
    address: str
    caution: str = ""
    place: str = ""
    point: tuple | None = None
    outside: bool = False
    suggested: str = ""
    reason: str = ""
    uncertain: bool = False
    choice: str = ""
    previous: str = ""
    manual_point: tuple | None = None

    @property
    def region(self):
        if self.choice in (SEPARATE, TRANSFER):
            return self.place
        if self.choice in (OUT, PENDING):
            return OUT
        return self.choice or self.suggested or REVIEW

    @property
    def review(self):
        return self.choice == PENDING or (
            not self.choice
            and (self.uncertain or bool(self.caution) or not self.suggested)
        )

    @property
    def status(self):
        if self.choice == PENDING:
            return PENDING
        if self.choice:
            return self.choice if self.choice in CHOICES else "تأیید کاربر"
        return REVIEW if self.review else "پیشنهاد نقشه"


def tokens(chunk):
    words = re.findall("[ا-یa-z0-9]+", normalize(chunk))
    for i in range(len(words)):
        for j in range(min(len(words), i + 6), i, -1):
            term = "".join(words[i:j])
            if len(term) >= 3 and not term.isdigit():
                yield i, term


def settlement(chunks, geo):
    """Treat a leading settlement or an explicit address component as a candidate, never a road destination."""
    ck = city_key(geo.city.name)
    urban = False
    for raw in chunks[:7]:
        s = normalize(raw).strip()
        k = city_key(raw)
        if not k:
            continue
        if s.startswith(("استان ", "شهرستان ", "بخش ", "دهستان ")) or (
            k in (key(geo.city.province), "مرکزی") and k != ck
        ):
            continue
        if k == ck or s.startswith("شهر ") and city_key(s[4:]) == ck:
            urban = True
            continue
        if ROAD.match(s):
            break
        explicit = NAMED.match(raw)
        clean = (explicit.group(2) if explicit else raw).split("(")[0].strip()
        if city_key(clean) == ck:
            urban = True
            continue
        words = clean.split()
        for n in range(min(6, len(words)), 0, -1):
            prefix = " ".join(words[:n])
            name = city_key(prefix)
            if (
                len(name) < 3
                or name == ck
                or name in ("مرکزی", "مرکز", "حومه", "جدید", "قدیم", "بالا", "پایین")
            ):
                continue
            found = geo.places.get(name, [])
            known = geo.settlements.get(name)
            if not found and not known:
                continue
            f = found[0] if found else None
            if not explicit and not known:
                if urban and (
                    f.kind not in ("city", "town")
                    or n < len(words)
                    and not ROAD.match(normalize(" ".join(words[n:])))
                ):
                    continue
                if name in geo.features and any(
                    item.kind in LOCAL for item in geo.features[name]
                ):
                    continue
                if f.kind not in ("city", "town") and (
                    distance(f.xy) > 32 or (n < len(words) and len(name) < 5)
                ):
                    continue
                if geo.outline and contains(geo.outline, f.xy):
                    continue
            return (
                known[0] if known else f.name,
                f.xy if f else None,
                known[1] if known else "",
                tr(
                    "نام مستقل در ابتدای نشانی"
                    if not explicit
                    else "شهر یا روستای ذکرشده در نشانی"
                ),
            )
        if (
            explicit
            and 1 < len(key(clean)) < 36
            and key(clean) not in ("مرکزی", "مرکز", "حومه")
        ):
            return clean, None, "", tr("نام محل در نشانی آمده است؛ در نقشه تأیید نشد.")
        break
    return None


def local_match(chunks, geo):
    scored = []
    for pos, chunk in enumerate(chunks):
        if normalize(chunk).startswith(
            ("پلاک", "طبقه", "واحد ", "فروشگاه", "تلفن", "ساختمان")
        ):
            break
        if city_key(chunk) in (
            city_key(geo.city.name),
            key(geo.city.province),
            "مرکزی",
        ):
            continue
        if normalize(chunk).startswith(("شهرستان ", "استان ", "بخش ", "دهستان ")):
            continue
        for i, term in tokens(chunk):
            for f in geo.features.get(term, ()):
                score = 8 if f.kind in LOCAL else MAJOR.get(f.kind, 0)
                score += (
                    4 * (key(f.name) == term)
                    + 3 * (key(chunk) == term)
                    + min(6, len(term) * 0.55)
                    - pos * 0.6
                    - i * 0.42
                )
                scored.append((score, f))
    if not scored:
        return None, False
    scored.sort(key=lambda e: -e[0])
    score, best = scored[0]
    ambiguous = any(
        math.dist(best.xy, f.xy) > max(1.0, geo.radius * 0.32)
        for s, f in scored[1:]
        if score - s < 2.6
    )
    return best, ambiguous or best.ambiguous or score < 7


def label_key(name):
    return re.sub("^(?:سمت|مسیر|محور|جاده|بلوار|خیابان)+", "", key(name))


@dataclass
class Plan:
    name: str
    province: str
    city: City | None
    rows: list[Record] = field(default_factory=list)
    axes: list[Axis] = field(default_factory=list)
    rules: dict = field(default_factory=dict)
    saved: bool = False

    @property
    def tag(self):
        return (
            self.city.tag
            if self.city
            else key(self.province) + "/" + city_key(self.name)
        )

    @property
    def names(self):
        return [a.name for a in self.axes]

    def settings(self):
        return {
            "axes": [[a.name, a.line, a.inferred] for a in self.axes],
            "rules": self.rules,
        }

    def setup(self, mode="auto", param=None, config=None):
        geo = get_map(self.city) if self.city else None
        self.saved = bool(config and config.get("axes"))
        if self.saved:
            axes = [
                Axis(n, [tuple(p) for p in pts], guess)
                for n, pts, guess in config["axes"]
            ]
        elif mode == "manual":
            names = [text(s) for s in param if text(s)]
            if (
                not 1 <= len(names) <= 24
                or len(set(map(key, names))) != len(names)
                or any(n in (*CHOICES, REVIEW) or not key(n) for n in names)
            ):
                raise ValueError(tr("بین ۱ تا ۲۴ نام متفاوت و معتبر وارد کنید."))
            axes = (
                geo.manual(names, len(self.rows))
                if geo
                else [Axis(n, [(0.0, 0.0), (0.0, 0.0)], True) for n in names]
            )
        elif geo:
            axes = geo.propose(int(param) if mode == "count" else 0, len(self.rows))
        else:
            axes = [Axis("کل شهر", [(0.0, 0.0), (0.0, 0.0)], True)]
        self.axes = axes
        self.rules = (
            config.get("rules", {})
            if self.saved
            else {
                k: rule
                for k, rule in self.rules.items()
                if rule in self.names or rule in CHOICES
            }
        )
        self.recalculate()

    def recalculate(self):
        geo = get_map(self.city) if self.city else None
        for row in self.rows:
            if (
                row.choice
                and row.choice not in CHOICES
                and row.choice not in self.names
            ):
                row.previous = row.choice
                row.choice = ""
            row.suggested = row.place = row.reason = ""
            row.outside = row.uncertain = False
            row.point = None
            if row.manual_point is not None:
                row.point = row.manual_point
                row.suggested = self.axes[nearest(self.axes, row.point)].name
                row.reason = tr("موقعیت تعیین‌شده توسط کاربر روی نقشه")
                continue
            if not key(row.address):
                row.reason = tr("نشانی خالی است.")
                continue
            if not geo:
                row.reason = tr("نام شهر یا استان یکتا نیست یا در نقشه پیدا نشد.")
                continue
            self.locate(row, geo)
            if row.choice == PENDING and not row.outside:
                row.choice = ""
            if not row.choice or row.choice == PENDING:
                rule = self.rules.get(
                    ("out:" if row.outside else "site:") + key(row.place)
                )
                if rule and (rule in self.names or rule in CHOICES):
                    row.choice = rule
                elif row.outside:
                    row.choice = PENDING

    def locate(self, row, geo):
        chunks = parts(row.address)
        outside = settlement(chunks, geo)
        if outside:
            row.place, row.point, access, row.reason = outside
            row.outside = True
            if access in self.names:
                row.suggested = access
            elif row.point:
                row.suggested = self.axes[nearest(self.axes, row.point)].name
            return
        match, ambiguous = local_match(chunks, geo)
        if match:
            row.place, row.point = match.name, match.xy
            row.uncertain = ambiguous
        raw = key(" ".join(chunks))
        direct = [
            (raw.index(t), -len(t), n, route)
            for t, (n, route) in geo.sites.items()
            if t in raw and route in self.names
        ]
        for axis in self.axes:
            t = label_key(axis.name)
            if (
                t
                and t in raw
                and (
                    "جاده" + t in raw
                    or len(key(axis.name)) >= 4
                    and key(axis.name) in raw
                    or len(t) >= 3
                    and any(key(s) == t for s in chunks)
                )
            ):
                direct.append((raw.index(t), -len(t), axis.name, axis.name))
        if direct:
            _, _, label, row.suggested = min(direct)
            row.place = label
            row.reason = tr("تطبیق نام مسیر یا محله: ") + label
            if (
                match
                and len(self.axes) > 1
                and self.axes[nearest(self.axes, match.xy)].name != row.suggested
            ):
                row.uncertain = True
                row.reason += tr("؛ محل هم‌نام با مسیر پیشنهادی سازگار نیست.")
                row.point = None
            if not match:
                row.uncertain = "کیلومتر" in row.address or "بعد از" in row.address
        elif match:
            ranking = sorted(
                (axis_distance(match.xy, a.line), i) for i, a in enumerate(self.axes)
            )
            best, i = ranking[0]
            row.suggested = self.axes[i].name
            row.reason = tr("نزدیک‌ترین محور به موقعیت تقریبی «") + match.name + "»"
            if len(ranking) > 1 and ranking[1][0] - best < max(0.12, best * 0.15):
                row.uncertain = True
                row.reason += tr("؛ نزدیک مرز دو مسیر")
        else:
            row.reason = tr("محله یا معبر مشخصی در نقشه یافت نشد.")
        if ambiguous and row.point:
            row.reason += tr("؛ تطبیق نام یا مکان نیازمند بازبینی است.")
        if row.point and geo.outline and not contains(geo.outline, row.point):
            row.uncertain = True
            row.reason += tr("؛ محل تطبیق‌شده بیرون مرز نقشه است.")
        if any(a.inferred and a.name == row.suggested for a in self.axes):
            row.uncertain = True
            row.reason += tr("؛ محور تقریبی است.")

    def decide(self, items, choice, remember=False):
        if choice and choice not in self.names and choice not in CHOICES:
            raise ValueError(tr("نام مسیر در فهرست این شهر وجود ندارد."))
        for r in items:
            r.previous = r.region
            if not choice and r.manual_point is not None:
                r.manual_point = None
                r.point = None
                r.reason = r.suggested = ""
                if self.city and key(r.address):
                    self.locate(r, get_map(self.city))
                elif not key(r.address):
                    r.reason = tr("نشانی خالی است.")
            r.choice = choice or (PENDING if r.outside else "")
            if remember and r.place:
                rule = ("out:" if r.outside else "site:") + key(r.place)
                if choice and choice != PENDING:
                    self.rules[rule] = choice
                else:
                    self.rules.pop(rule, None)


@lru_cache(maxsize=2)
def get_map(city):
    geo = StreetMap(city)
    geo.sites = {
        key(n): (n, route) for n, route in geo.profile.get("sites", {}).items()
    }
    geo.settlements = {
        city_key(n): (n, route)
        for n, route in geo.profile.get("settlements", {}).items()
    }
    return geo


@dataclass
class Analysis:
    path: Path
    mapping: Mapping
    headers: tuple
    plans: list[Plan]
    duplicates: dict

    @property
    def total(self):
        return sum(len(plan.rows) for plan in self.plans)


def analyze(path, mapping, settings=None, report=lambda msg: None):
    headers, data = read_data(path, mapping)
    groups = {}
    numbers = defaultdict(set)
    known = Counter()
    for _, values in data:
        pr = city_key(value(values, mapping.province))
        if pr in provinces():
            known[pr] += 1
    single_prov = provinces()[next(iter(known))] if len(known) == 1 else ""
    for num, values in data:
        name, prov, addr, caution = cleaned(values, mapping)
        if not prov and caution:
            prov = single_prov
        city = find_city(name, prov)
        tag = city.tag if city else key(prov) + "/" + city_key(name)
        if tag not in groups:
            groups[tag] = Plan(
                city.name if city else name or "شهر نامشخص",
                city.province if city else prov,
                city,
            )
        groups[tag].rows.append(Record(num, values, addr, caution))
        for col in (mapping.mobile, mapping.phone):
            number = phone(value(values, col))
            if number:
                numbers[number].add(num)
    plans = sorted(groups.values(), key=lambda p: len(p.rows), reverse=True)
    for i, plan in enumerate(reversed(plans), 1):
        report(
            tr(
                "بررسی نقشه و نشانی‌ها  •  {p0}  ({p1} / {p2})",
                p0=plan.name,
                p1=i,
                p2=len(plans),
            )
        )
        plan.setup(config=(settings or {}).get(plan.tag))
    return Analysis(
        Path(path),
        mapping,
        headers,
        plans,
        {n: sorted(v) for n, v in numbers.items() if len(v) > 1},
    )
