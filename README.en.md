# RahYar — sales territories for distribution teams

**[فارسی](README.md)** · English

**Does your company need to divide the working areas of delivery vehicles, field sales representatives or sales teams?** RahYar turns customer addresses from Excel into suggested geographic sales territories. A supervisor can review those territories, allocate each one to a salesperson or vehicle, and hand over a separate customer list.

RahYar is a Windows desktop application built for customer territory planning across Iran. It matches Persian addresses against local OpenStreetMap data and uses main roads and the road network to suggest territories. It is **territory-planning software, not live fleet tracking or a stop-order optimizer**.

**Version 1.3 · Windows x64 · Persian and English editions · 31 Iranian provinces · local processing · no map API key**

## Download

| Edition | Portable Windows download | Interface and report language |
| --- | --- | --- |
| English | [Download the English edition](https://github.com/MeysamTofiq/RahYar/releases/download/v1.3.0/RahYar-1.3.0-Windows-en.zip) | English, left-to-right, Latin digits |
| فارسی | [Download the Persian edition](https://github.com/MeysamTofiq/RahYar/releases/download/v1.3.0/RahYar-1.3.0-Windows-fa.zip) | Persian, right-to-left, Persian digits |

[Release notes and SHA-256 checksums](https://github.com/MeysamTofiq/RahYar/releases/tag/v1.3.0) · [Build from source](BUILD.md)

Extract the **entire ZIP**, then run `RahYar.exe`. Python does not need to be installed. Keep `_internal`, `docs`, the database files and the JSON files with the executable. The executable is not commercially code-signed. If Windows displays a reputation warning, verify the source and checksum rather than disabling system security.

Both editions use the same analysis engine. **Iranian place names, road names, customer addresses and original input columns stay in their original language.** The English edition does not translate English addresses into Persian or add worldwide geocoding.

![Nationwide Iran map: all 31 provinces equally highlighted and marked, with their original Persian names](RahYar/docs/images/en/welcome.png)

## What it can do

- Import `.xlsx` and `.xlsm` files, detect likely columns, and let the user confirm the sheet and header row.
- Normalize common Persian/Arabic letter variants while keeping the source workbook unchanged.
- Suggest sales territories using neighborhoods, main roads and road-network connectivity.
- Detect territories automatically, choose **1–24 territories**, edit their names, or reuse saved city settings.
- Show interactive local maps with colored routes, approximate customer locations, flat/tilted views and available building footprints.
- Offer an optional cached OpenStreetMap tile layer for extra visual detail, without an API key.
- Adjust route endpoints, correct individual or multiple rows, and select located customers with Shift-drag on the map.
- Review out-of-city customers separately and choose how each nearby town or village should be handled.
- Flag repeated phone numbers without automatically deleting customer rows.
- Export a combined Excel workbook, a workbook per city, or both, with maps, linked territory lists and review sheets.
- Use Persian or English interface/report labels, with a dark dashboard and optional animated lights and cards.

**For vehicles and salespeople:** territory lists provide the basis for allocating geographic responsibility. The current release does not maintain a vehicle roster, track GPS positions, enforce vehicle capacities, automatically balance workload, calculate travel times or optimize the sequence of stops.

## A distribution-company example

A branch in Rasht may visit customers in nearby Khomam while travelling along the Anzali corridor. RahYar keeps a customer's **place** separate from its **sales territory**. A supervisor can put Khomam customers on the Anzali territory while retaining Khomam as their place.

| Address in the spreadsheet | Suggested interpretation | Supervisor's next step |
| --- | --- | --- |
| `رشت، گلسار، خیابان ۱۰۱` | Anzali-road territory in Rasht | Review the territory list |
| `رشت، بلوار امام رضا (جاده کوچصفهان)` | Lahijan-road territory in Rasht | Keep the street context; Kuchesfahan is part of the road name here |
| `خمام، خیابان امام خمینی` | Outside Rasht, accessible from the Anzali corridor | Choose an existing territory, destination report or separate list |

## Quick start

1. Launch the application. Select **Explore the four-city demo** to try synthetic data first.
2. Choose or drag in an Excel customer file. Confirm one worksheet, its header row and the relevant columns.
3. Select **Analyze and suggest territories**, then choose a city from the dashboard.
4. Review the map and customer list. Use **Configure territories** to change the territories and **Outside city** to resolve nearby settlements.
5. Select **Export Excel report**, choose the cities and export mode, then select an output folder.

<details>
<summary>Welcome screen and Excel column mapping</summary>

![English welcome screen with local Iran map and demo button](RahYar/docs/images/en/welcome.png)

![English import dialog with a synthetic Persian-language worksheet](RahYar/docs/images/en/columns.png)

</details>

### Input columns

| Field | Purpose |
| --- | --- |
| Address | Required. Neighborhood, street, square and road names help identify a territory. |
| City | Recommended for multi-city files. For a single-city sheet, a fixed city can be supplied in Persian. |
| Province / state | Helps distinguish cities with the same name. |
| Customer / store name | Useful for searching and reviewing the list. |
| Mobile / phone | Optional. Repeated numbers are flagged, not automatically removed. |

Only **one explicitly selected worksheet** is read per analysis. If a workbook includes an original list and several derived lists of the same customers, choose the original once. Leave Fixed city empty for a multi-city file. The current geographic catalog and address rules target Persian-language Iranian addresses, even when English column headers are used.

## Review, maps and saved decisions

![English dashboard: suggested Rasht territories, review statistics and synthetic customer rows](RahYar/docs/images/en/sales-map.png)

The four dashboard statistics apply to the selected city. In a multi-city file, each miniature chart follows the city-list order; the highlighted point is the current city. Click Outside city or Needs review to filter those rows.

**Ready is not an accuracy score.** It is the share of rows that currently need no review. An unresolved out-of-city decision counts as needing review.

Click a territory in the list or on the map to filter its customers. Drag its endpoint to recalculate it. Double-click a customer row to change its assignment, select several rows for batch editing, or hold Shift and draw a rectangle on the map. Set location assigns a manually chosen point to the nearest territory.

Local map rendering and analysis work offline. The optional online layer downloads only visible map tiles; it does not update the local address database. The tilted view and building shadows are visual effects, not measured 3D heights. The scale in the tilted view applies horizontally.

![Expanded English sales map with a territory callout](RahYar/docs/images/en/routes-map.png)

City settings save territory axes and remembered place-based decisions in the current Windows account. Unsaved per-row corrections are not a project file; export a report before closing. Both editions use compatible decision values and the same Windows settings location.

## Out-of-city customers

Nearby places are grouped separately. For each group, choose an existing city territory, keep it outside the city, create a separate sheet, or transfer it to a destination report. Unresolved rows stay in Outside city with Awaiting decision status. A newly transferred destination is not automatically subdivided internally; analyze its own list separately when needed.

![English dialog for group decisions on nearby towns and villages](RahYar/docs/images/en/outside-city.png)

## Excel reports and samples

- [Synthetic input: 15 customers across Rasht, Arak, Yazd and Mehran](RahYar/docs/examples/four-cities.xlsx)
- [English sample report](RahYar/docs/examples/sales-report-en.xlsx)
- [Persian sample report](RahYar/docs/examples/sales-report.xlsx)
- [Screenshot of a sample workbook in Excel](RahYar/docs/images/excel-report.png)

The report guide links to cities and territory lists. Original columns are retained, followed by source-row identifiers, suggested places, sales territories, status and detection reasons. Each source row belongs to exactly one final territory/group list. All customers and Review and corrections are additional reference views, not extra customers.

Reports always use a **new filename**. Existing files and the input workbook are not overwritten. Formula cells are read using their last values saved by Excel. Formulas, macros, pivot tables and original workbook formatting are not recreated in the new report.

## Coverage today and expansion to Iran and the world

**RahYar can be expanded throughout Iran and adapted to other countries.** Today's downloadable map package contains all **31 Iranian provinces**, with about 1.79 million geographic records and 568,050 building footprints. Coverage quality still varies by town, village and neighborhood. Rasht, Arak, Yazd and Mehran are tested scenarios, not proof of equal address accuracy nationwide.

Expanding within Iran means improving the geographic data, local place vocabulary and city-specific rules. Adapting the software to another country requires that country's map database, administrative boundaries, address conventions, phone-number rules and language support, followed by validation with local examples.

**English UI does not mean worldwide address support is already implemented.** See the [extension guide](RahYar/docs/EXTENDING.md) for current assumptions and realistic next steps.

## Accuracy, cost and privacy

- Locations are approximate neighborhood/street matches, not verified customer coordinates. Review ambiguous addresses, dashed routes and boundary cases before assigning work.
- Territories are for dividing sales responsibility. One-way restrictions, traffic and driving-time optimization are not modeled.
- Offline analysis and report generation need no map subscription or API key.
- Customer workbooks, names, phone numbers and address text stay on the device. When the online layer is enabled, the tile service sees the device IP and displayed map area.
- Reports contain customer information. Review them before sharing. Public screenshots and examples in this repository use synthetic customer data only.
- No account token, real customer workbook, private report, local Windows setting or backup is part of the public repository or release packages.

## Technology and licensing

Python, PySide6 / Qt, SQLite, openpyxl and XlsxWriter. Large map databases are distributed as release assets rather than Git commits. See [BUILD.md](BUILD.md) to run and build the application from source.

Map data: [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [Geofabrik Iran extract](https://download.geofabrik.de/asia/iran.html), licensed under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The Rasht reference corridors were prepared using [OSRM](https://project-osrm.org/). Optional public tiles are subject to the [OSM tile usage policy](https://operations.osmfoundation.org/policies/tiles/).

The owner has not yet selected a separate software license for RahYar's original code. Public source visibility alone does not grant redistribution or commercial-use rights. Map-data and third-party component licenses apply independently; see [NOTICE.md](NOTICE.md).
