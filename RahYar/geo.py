"""Offline map index. Project locally in kilometres (east, north)."""

from __future__ import annotations

import heapq
import json
import math
import re
import sqlite3
import struct
from collections import defaultdict
from dataclasses import dataclass
from functools import cached_property, lru_cache

from .source import FA, ROOT, city_key, key, normalize
from .i18n import tr

MAJOR = {"motorway": 5, "trunk": 4, "primary": 3, "secondary": 2, "tertiary": 1}
LOCAL = {"neighbourhood", "quarter", "suburb"}
SETTLED = {"city", "town", "village", "hamlet"}
ROAD_WORDS = r"(?:بلوار|خیابان|بزرگراه|جاده|ازادراه|میدان|کوچه|محله|کوی|شهرک|شهید|خیابان اصلی|فلکه|بل|خ)"
GENERIC = {
    key(x)
    for x in (
        "اصلی",
        "فرعی",
        "شرقی",
        "غربی",
        "شمالی",
        "جنوبی",
        "مرکز",
        "مرکزی",
        "انقلاب اسلامی ایران",
        "میدان",
        "بلوار",
        "محله",
        "فرعی اول",
        "خیابان",
        "کوچه",
        "اول",
        "دوم",
        "سوم",
        "بدون نام",
        "بن بست",
        "بالا",
        "پایین",
        "جدید",
        "قدیم",
        "امام",
        "شهید",
        "آباد",
        "آزادراه",
        "کمربندی",
        "جاده",
    )
}
ORIGIN = (0.0, 0.0)


def read_json(name):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf8"))


@dataclass(frozen=True)
class City:
    province: str
    name: str
    lon: float
    lat: float
    kind: str
    polygon: int | None

    @property
    def tag(self):
        return key(self.province) + "/" + city_key(self.name)

    @cached_property
    def scale(self):
        return 111.32 * math.cos(math.radians(self.lat))

    def xy(self, lon, lat):
        return (lon - self.lon) * self.scale, (lat - self.lat) * 111.2

    def coords(self, p):
        return self.lon + p[0] / self.scale, self.lat + p[1] / 111.2


@lru_cache(maxsize=1)
def cities():
    places = defaultdict(list)
    for row in read_json("cities"):
        city = City(*row)
        places[city_key(city.name)].append(city)
    return places


@lru_cache(maxsize=1)
def boundaries():
    return read_json("areas")


@lru_cache(maxsize=1)
def provinces():
    return {
        key(c.province): c.province for options in cities().values() for c in options
    }


def find_city(name, province=""):
    choices = cities().get(city_key(name), [])
    prov = city_key(province)
    if prov in provinces():
        choices = [c for c in choices if key(c.province) == prov]
    if len(choices) == 1:
        return choices[0]
    if choices and all(
        math.dist(ORIGIN, choices[0].xy(c.lon, c.lat)) < 2 for c in choices
    ):
        return choices[0]
    return None


def contains(polygon, point):
    x, y = point
    odd = False
    a, b = polygon[-1]
    for c, d in polygon:
        if (b > y) != (d > y) and x < (c - a) * (y - b) / (d - b) + a:
            odd = not odd
        a, b = c, d
    return odd


def distance(point):
    return math.hypot(*point)


def diff(a, b):
    return abs((a - b + 180) % 360 - 180)


def angle(p):
    return math.degrees(math.atan2(p[0], p[1])) % 360


def direction(a):
    return [
        "شمال",
        "شمال شرق",
        "شرق",
        "جنوب شرق",
        "جنوب",
        "جنوب غرب",
        "غرب",
        "شمال غرب",
    ][round(a / 45) % 8]


def base_name(name):
    return re.sub(r"^(?:" + ROAD_WORDS + r"\s+)+", "", normalize(name)).strip()


@dataclass
class Axis:
    name: str
    line: list
    inferred: bool = False

    @property
    def end(self):
        return self.line[-1]


@dataclass(frozen=True)
class Feature:
    name: str
    xy: tuple
    kind: str
    ambiguous: bool = False


def axis_distance(point, line):
    x, y = point
    best = math.inf
    a, b = line[0]
    for c, d in line[1:]:
        dx, dy = c - a, d - b
        t = min(1.0, max(0.0, ((x - a) * dx + (y - b) * dy) / (dx * dx + dy * dy or 1)))
        best = min(best, (x - a - t * dx) ** 2 + (y - b - t * dy) ** 2)
        a, b = c, d
    return math.sqrt(best)


def nearest(axes, point):
    return min(range(len(axes)), key=lambda i: axis_distance(point, axes[i].line))


def features_in(con, city, radius, places):
    x, y = city.lon * 20, city.lat * 20
    dx, dy = radius * 20 / city.scale, radius * 20 / 111.2
    test = "is null" if places else "is not null"
    query = f"SELECT x, y, k, n, g FROM geo WHERE x/5000=? AND y/5000 BETWEEN ? AND ? AND g {test}"
    for i in range(int(x - dx), int(x + dx) + 1):
        for lon, lat, kind, name, geom in con.execute(
            query, (i, int(y - dy), int(y + dy))
        ):
            pt = city.xy(lon / 100000, lat / 100000)
            if distance(pt) < radius:
                yield pt, kind, name, geom


def shorter(points, step):
    path = [points[0]]
    for p in points[1:-1]:
        if math.dist(path[-1], p) > step:
            path.append(p)
    path.append(points[-1])
    return path


class StreetMap:
    def __init__(self, city):
        self.city = city
        self.outline = []
        if city.polygon is not None:
            self.outline = [city.xy(*p) for p in boundaries()[city.polygon][2]]
        if self.outline:
            area = (
                abs(
                    sum(
                        a * d - b * c
                        for (a, b), (c, d) in zip(self.outline, self.outline[1:])
                    )
                )
                / 2
            )
            self.radius = max(1.15, min(20.0, (area / math.pi) ** 0.5 * 1.4))
        else:
            self.radius = 6.0 if city.kind == "city" else 3.0
        self.features = defaultdict(list)
        self.places = defaultdict(list)
        self.roads = []
        self.major = []
        self.graph = defaultdict(list)
        self.profile = read_json("rasht") if city.tag == "گیلان/رشت" else {}
        db = ROOT / "atlas.db"
        if not db.is_file():
            raise ValueError(tr("فایل atlas.db باید کنار برنامه باشد."))
        con = sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)
        try:
            self._load(con)
        finally:
            con.close()
        self.prev = None

    def _add_feature(self, f):
        for k in {key(f.name), key(base_name(f.name))}:
            if len(k) >= 3 and k not in GENERIC and not k.isdigit():
                self.features[k].append(f)

    def _load(self, con):
        city, radius = self.city, self.radius
        for pt, kind, name, _ in features_in(con, city, 85.0, True):
            if kind in SETTLED and city_key(name) != city_key(city.name):
                self.places[city_key(name)].append(Feature(name, pt, kind))
            elif kind in LOCAL and distance(pt) < radius * 1.25:
                self._add_feature(Feature(name, pt, kind))
        for entries in self.places.values():
            entries.sort(key=lambda f: (f.kind not in ("city", "town"), distance(f.xy)))
        streets = defaultdict(list)
        for pt, kind, name, geom in features_in(
            con, city, max(10.0, 1.95 * radius), False
        ):
            dist = distance(pt)
            major = kind in MAJOR
            if dist > 1.45 * radius and not major:
                continue
            if name and kind not in ("river", "rail") and dist <= radius * 1.25:
                streets[name, kind].append(pt)
            if (
                not major
                and kind not in ("river", "rail")
                and (radius > 10 or dist > 1.25 * radius)
            ):
                continue
            points = [
                city.xy(x / 100000, y / 100000)
                for x, y in struct.iter_unpack("<ii", geom)
            ]
            if major:
                self.major.append((pt, kind, name))
                weight = 1.25 - 0.11 * MAJOR[kind]
                for a, b in zip(points, points[1:]):
                    d = math.dist(a, b) * weight
                    self.graph[a].append((b, d))
                    self.graph[b].append((a, d))
            if major or kind in ("river", "rail") or len(self.roads) < 18000:
                self.roads.append((kind, shorter(points, 0.005 * radius)))
        for (name, kind), pts in streets.items():
            mean = tuple(sum(z) / len(pts) for z in zip(*pts))
            midpoint = min(pts, key=lambda p: math.dist(mean, p))
            self._add_feature(
                Feature(
                    name,
                    midpoint,
                    kind,
                    any(math.dist(p, midpoint) > radius * 0.6 for p in pts),
                )
            )

    def _paths(self):
        # Undirected connectivity is used to trace sales corridors, not turn-by-turn navigation.
        self.prev = {}
        if not self.graph:
            return
        start = min(self.graph, key=distance)
        queue = [(0.0, start)]
        best = {start: 0.0}
        self.prev[start] = None
        while queue:
            cost, a = heapq.heappop(queue)
            if cost > best[a]:
                continue
            for b, d in self.graph[a]:
                if cost + d < best.get(b, math.inf):
                    best[b] = cost + d
                    self.prev[b] = a
                    heapq.heappush(queue, (cost + d, b))
        self.graph.clear()

    def route(self, name, point, inferred=False):
        if self.prev is None:
            self._paths()
        if not self.prev or distance(point) < 0.1:
            return Axis(name, [ORIGIN, point], True)
        end = min(self.prev, key=lambda p: math.dist(p, point))
        if math.dist(end, point) > distance(point) * 0.48:
            return Axis(name, [ORIGIN, point], True)
        reverse = [point]
        while end is not None:
            reverse.append(end)
            end = self.prev[end]
        return Axis(
            name, shorter([ORIGIN] + reverse[::-1], self.radius * 0.027), inferred
        )

    def exits(self):
        choices = []
        for pt, kind, name in self.major:
            r = distance(pt) / self.radius
            if not name or not 0.63 < r < 2.4:
                continue
            parts = re.split(r"\s*[-–—/]+\s*|\s+به\s+", name.replace("ـ", ""))
            dest = ""
            for i, s in enumerate(parts):
                if (
                    city_key(base_name(s)) == city_key(self.city.name)
                    and len(parts) > 1
                ):
                    dest = parts[i + 1 if i == 0 else i - 1]
                    break
            if dest:
                name = "جاده " + re.sub("^(بزرگراه|جاده|آزادراه) +", "", dest).strip()
            elif "پایانه مرزی" in name:
                dest = name
            if (
                key(name) in GENERIC
                or city_key(base_name(name)) == city_key(self.city.name)
                or re.search("کنارگذر|کمربندی|^میدان|^پل ", name)
            ):
                continue
            score = MAJOR[kind] + 8 * bool(dest) - 1.5 * abs(1.22 - r)
            choices.append((score, name, pt))
        return sorted(choices, reverse=True)

    def propose(self, count, customers):
        if self.profile and count in (0, 5):
            return [
                Axis(name, shorter([self.city.xy(*p) for p in points], 0.15))
                for name, points in self.profile["routes"]
            ]
        options = self.exits()
        selected = []
        if count:
            limit = count
        else:
            strong = len({key(s) for score, s, p in options if score >= 9.5})
            limit = min(
                10,
                max(
                    2 if customers > 30 else 1,
                    min(7, strong),
                    round(self.radius * 0.55),
                ),
            )
        if limit == 1:
            return [Axis("کل شهر", [ORIGIN, ORIGIN])]
        for score, name, p in options:
            separation = 12 if score >= 9.5 else min(50, 235 / limit)
            if any(
                key(base_name(name)) == key(base_name(n))
                or diff(angle(p), angle(q)) < separation
                for n, q, _ in selected
            ):
                continue
            selected.append((name, p, score < 7))
            if len(selected) == limit:
                break
        while len(selected) < limit:
            a = max(
                range(0, 360, 5),
                key=lambda d: min(
                    (diff(d, angle(p)) for n, p, _ in selected), default=0
                ),
            )
            pt = (
                math.sin(math.radians(a)) * self.radius,
                math.cos(math.radians(a)) * self.radius,
            )
            selected.append(
                (f"{direction(a)} • {str(len(selected) + 1).translate(FA)}", pt, True)
            )
        return [
            self.route(*args) for args in sorted(selected, key=lambda e: angle(e[1]))
        ]

    def manual(self, names, customers):
        defaults = self.propose(len(names), customers)
        options = self.exits()
        desired = []
        for i, name in enumerate(names):
            term = re.sub(
                r"^(?:سمت|مسیر|محور|جاده|بلوار|منطقه|خیابان)+", "", key(name)
            ) or key(name)
            exact = next((a for a in defaults if term == key(base_name(a.name))), None)
            pt = next((p for _, s, p in options if term == key(base_name(s))), None)
            if exact:
                desired.append(Axis(name, exact.line, exact.inferred))
                continue
            if not pt and term in self.features:
                pt = self.features[term][0].xy
            if not pt and city_key(term) in self.places:
                pt = self.places[city_key(term)][0].xy
            if pt:
                ratio = min(1.0, self.radius * 1.3 / (distance(pt) or 1))
                desired.append(self.route(name, tuple(a * ratio for a in pt)))
            else:
                desired.append(Axis(name, defaults[i].line, True))
        return desired
