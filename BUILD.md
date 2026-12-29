# Build and run / راهنمای ساخت

## English

The portable releases run on Windows x64 without Python. To run or rebuild the **source**, use Windows and Python **3.13** (tested with 3.13.4).

1. Clone this repository and open a terminal in its root.
2. Download `RahYar-1.3.0-Iran-map-data.zip` from [Releases](https://github.com/MeysamTofiq/RahYar/releases/tag/v1.3.0). Extract its files into the source package directory `RahYar/` so `RahYar/atlas.db` and `RahYar/buildings.db` exist. These large databases are deliberately not committed to Git.
3. Install the pinned runtime dependencies, preferably inside a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python start_rahyar.py --lang en
.venv\Scripts\python start_rahyar.py --lang fa
```

An optional workbook path can follow the options:

```powershell
.venv\Scripts\python start_rahyar.py --lang en "customers.xlsx"
```

### Tests

Run from the repository root after installing runtime dependencies and adding the map databases:

```powershell
.venv\Scripts\python -B -X utf8 tests/test_rahyar.py
.venv\Scripts\python -B -X utf8 tests/test_i18n.py
.venv\Scripts\python -B -X utf8 tests/test_ui.py
```

Tests use synthetic customer rows. They check geographic lookup, territory assignment, out-of-city decisions, unchanged inputs, source-row uniqueness, reports, internal Excel hyperlinks, bilingual labels and compatible saved decision values.

### Portable executable

```powershell
.venv\Scripts\python -m pip install -r requirements-build.txt
.venv\Scripts\python scripts/build_windows.py --lang en
```

The complete application folder is written to `dist/RahYar/`. Use `--lang fa` for a Persian-default build. Both editions include the same translation catalog and analysis engine. The `--lang` executable option overrides `language.json`. A single Qt/PyInstaller runtime is sufficient for both languages; the portable package default selects the edition.

Keep the entire output directory together. Do not distribute just the executable. The builder includes the offline data, demo workbook, help texts, Qt Persian standard-dialog translation and third-party notices. Python packages are pinned to the versions tested for this release. Animated frame lighting requires Qt 6.10 or newer.

The application reads selected Excel data locally. No GitHub token or customer file is required to build it. No signing certificate is bundled, so the generated executable is not commercially code-signed.

### Map data and another country

The release map-data archive is the complete distributed adapted database under ODbL. Use it to reproduce application behavior for this release. Country expansion is a data-preparation and localization task, not a language switch; see [EXTENDING.md](RahYar/docs/EXTENDING.md).

## فارسی

نسخهٔ آمادهٔ ویندوز به نصب پایتون احتیاج ندارد. برای اجرای کد یا ساخت دوباره، از ویندوز ۶۴ بیتی و Python 3.13 استفاده کنید. ابتدا بستهٔ دادهٔ نقشه را از Releases بگیرید و داخل پوشهٔ `RahYar` استخراج کنید؛ بانک‌های بزرگ نقشه در Git ذخیره نشده‌اند.

وابستگی‌های ثابت در `requirements.txt` و وابستگی ساخت در `requirements-build.txt` آمده‌اند. دستورهای بالا را از ریشهٔ مخزن اجرا کنید. گزینهٔ `--lang fa` رابط و گزارش فارسی و `--lang en` رابط و گزارش انگلیسی را انتخاب می‌کند. بستهٔ ساخته‌شده در `dist/RahYar` قرار می‌گیرد و همهٔ محتویات آن باید با هم جابه‌جا شوند.

آزمایش‌ها فقط از داده‌های ساختگی استفاده می‌کنند. نام خیابان‌ها و داده‌های اصلی ورودی با تغییر زبان ترجمه نمی‌شوند. برای نسخهٔ یک کشور دیگر باید دادهٔ مکانی و قواعد نشانی و شماره تلفن آن کشور نیز آماده و آزموده شود.
