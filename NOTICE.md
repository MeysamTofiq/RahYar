# Third-party notices / اعلامیهٔ اجزای ثالث

## RahYar application

The owner has not selected a separate license for RahYar's original application code. No MIT, GPL or other application-wide license is implied by public hosting. This does **not** replace or restrict the independent rights granted by the map-data or third-party component licenses below.

مجوز مستقل کد اصلی راه‌یار هنوز توسط مالک انتخاب نشده است. انتشار در گیت‌هاب به‌خودی‌خود مجوز نرم‌افزار را تعیین نمی‌کند. مجوز داده‌های نقشه و اجزای ثالث مستقل است.

## Geographic database

- © OpenStreetMap contributors: <https://www.openstreetmap.org/copyright>
- Iran extract provided by Geofabrik: <https://download.geofabrik.de/asia/iran.html>
- Source extract date used for this map package: **2026-12-26**.
- `atlas.db`, `buildings.db`, `areas.json`, `cities.json` and the OSM-derived Rasht corridors form an adapted geographic database under **Open Database License 1.0 (ODbL)**. The separate map-data ZIP in this release provides the complete distributed database files in their machine-readable form.
- ODbL text: `licenses/ODbL-1.0.txt`; official terms: <https://opendatacommons.org/licenses/odbl/1-0/>.
- Rasht reference corridors were prepared with OSRM: <https://project-osrm.org/>. The application does not bundle an OSRM server.
- Optional online tiles are not bundled; requests are subject to <https://operations.osmfoundation.org/policies/tiles/>.

The database includes public map features, not customer workbook contents. A map feature such as a named shop in OpenStreetMap is part of the public map data, not a customer record supplied to RahYar.

## Windows runtime components

Portable builds include unmodified dynamically linked runtime components. Individual component licenses do not license RahYar's original code.

| Component | Version used | License / source |
| --- | --- | --- |
| Python | 3.13.4 | PSF license and bundled notices; <https://www.python.org/downloads/release/python-3134/> |
| PySide6 / Shiboken6 / Qt | 6.12.0 | LGPL v3 option for Core, Gui, Widgets, Network, OpenGL and SVG; <https://code.qt.io/cgit/pyside/pyside-setup.git/?h=v6.12.0>, <https://code.qt.io/cgit/qt/qtbase.git/?h=v6.12.0> and <https://code.qt.io/cgit/qt/qtsvg.git/?h=v6.12.0> |
| openpyxl | 3.1.5 | MIT; <https://pypi.org/project/openpyxl/3.1.5/> |
| et_xmlfile | 2.0.0 | MIT; <https://pypi.org/project/et-xmlfile/2.0.0/> |
| XlsxWriter | 3.2.9 | BSD-2-Clause; <https://pypi.org/project/XlsxWriter/3.2.9/> |
| PyInstaller bootloader | 6.19.0 | GPL with the PyInstaller bootloader exception; <https://pyinstaller.org/en/stable/license.html> |

License texts and third-party notices are included in `licenses/`. Qt's additional bundled third-party notices are included under `licenses/qtbase/`. Corresponding source archives are available from the versioned upstream links and PyPI source distributions; `licenses/SOURCES.json` records the source URLs used for these notices.

The Qt/PySide libraries are not statically linked into RahYar. `_internal/PySide6/` and `_internal/shiboken6/` contain replaceable runtime libraries. You may exercise the rights granted by their licenses, including replacing compatible LGPL components and reverse engineering for debugging modifications to those components. Do not interpret the absence of an application-wide license as restricting those component rights. Rebuilding instructions are in `BUILD.md`.
