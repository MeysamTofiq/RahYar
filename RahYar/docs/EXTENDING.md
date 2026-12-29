# Expansion guide / توسعهٔ پوشش جغرافیایی

## What exists today

RahYar 1.3 ships a local OpenStreetMap-derived database for all **31 Iranian provinces**. Persian and English are interface/report languages, not separate geographic engines. The address parser, city catalog and phone-number normalization currently target Iran.

The shipped Rasht profile is one city-specific starting profile. Other cities use their own map data and automatically suggested main-road axes; they do not inherit Rasht's five corridors. Tested examples include Rasht, Arak, Yazd and Mehran. Address quality and map completeness still vary, so these tests are not a nationwide accuracy benchmark.

## Expanding within Iran

1. Refresh the Iran OSM/Geofabrik extract while retaining attribution and the ODbL notices.
2. Prepare compatible road/settlement records in `atlas.db`, boundaries in `areas.json`, the province/city catalog in `cities.json` and optional building footprints in `buildings.db`.
3. Add local synonyms and city-specific corridor/place rules only where field evidence supports them.
4. Validate same-named cities, nearby villages, road names that contain a different city's name, unknown addresses, missing boundaries and out-of-city decisions.
5. Compare proposed territories with supervisors' reviewed examples in each new area. Report the evaluation sample and coverage limits instead of assuming equal accuracy everywhere.
6. Recheck row uniqueness, report links and unchanged source workbooks after every data refresh.

The distributed map-data ZIP contains the complete geographic files used by the release. It is separate from the application license and remains subject to ODbL.

## Adapting to another country

The local database, map rendering, editable territories and Excel workflow provide a foundation, but a production country extension requires engineering and validation:

| Area | Current assumption / required work |
| --- | --- |
| Geography | Replace Iran's extract, administrative boundaries, province/city catalog and reference profiles with the target country's data. |
| Text normalization | `source.py` normalizes Persian/Arabic variants. Add language-appropriate normalization without destroying distinctions in local names. |
| Address parsing | `core.py` recognizes Persian address components and settlement/road terms. Implement and test the target country's conventions. |
| Phone numbers | Current normalization includes Iran's `+98` convention and local mobile format. Add country-aware rules. |
| City matching | Support local administrative levels, aliases and same-named settlements; do not translate names blindly. |
| Territory suggestions | Calibrate main-road/settlement rules, distance assumptions, boundary fallbacks and review thresholds against local distribution practices. |
| Interface | Extend the presentation catalog in `i18n.py`, fonts, direction, number formatting and report labels while preserving original customer data. |
| Maps | Preserve OSM attribution, database licensing, service policies and visible-area-only tile loading. |
| Validation | Use authorized, representative local datasets privately and publish only synthetic examples or properly consented, anonymized results. |

## Possible future fleet features — not implemented

Vehicle/personnel rosters, territory-to-staff assignments, vehicle capacities, workload balancing, live GPS, traffic-aware routing and stop-order optimization could be separate future modules. They are **not capabilities of the current release**. Territory lists can already be allocated to staff or vehicles operationally outside the program.

## فارسی

**راه‌یار قابل گسترش به کل ایران و کشورهای دیگر است؛ ولی نسخهٔ فعلی نقشه و قواعد نشانی ایران را دارد.** رابط انگلیسی صرفاً منوها، پیام‌ها، اعداد و عنوان‌های گزارش را انگلیسی می‌کند و به معنی فعال بودن تحلیل نشانی‌های سراسر جهان نیست.

برای گسترش در ایران، دادهٔ راه‌ها، مرزها، نام‌های محلی و قواعد هر شهر کامل‌تر می‌شود و نتیجه با تجربهٔ سرپرست فروش همان منطقه سنجیده می‌شود. پوشش ۳۱ استان به معنی تشخیص قطعی تمام نشانی‌های شهری و روستایی نیست.

برای کشور دیگر، دادهٔ جغرافیایی آن کشور، ساختار تقسیمات کشوری، شکل نوشتاری نشانی‌ها، قالب تلفن‌ها، زبان و جهت متن باید آماده یا اصلاح شوند. پس از آن باید نمونه‌های محلی، شهرهای هم‌نام، حومه، نشانی‌های ناقص و گزارش‌ها به‌طور مستقل آزموده شوند.

در نسخهٔ فعلی می‌توان مشتریان را به محدوده‌ها تقسیم و فهرست هر محدوده را برای واگذاری به فروشنده یا خودرو دریافت کرد. ثبت ناوگان، ردیابی زنده، ظرفیت خودرو، توازن حجم کار و ترتیب بهینهٔ توقف‌ها قابلیت‌های احتمالی آینده‌اند، نه امکانات فعلی.
