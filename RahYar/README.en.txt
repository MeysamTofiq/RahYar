RahYar | Windows version 1.3 | Sales territory planning

Does your company need to divide the working areas of delivery vehicles, field sales representatives or sales teams?
RahYar groups customers from Excel into suggested geographic sales territories, providing a basis for assigning each area to a salesperson or vehicle.

This is customer territory-planning software. It does not maintain a fleet roster, track vehicles, enforce vehicle capacity, balance workloads automatically, or optimize the sequence of stops.

GETTING STARTED
1. Extract the entire ZIP and run RahYar.exe. No Python installation is needed. Keep _internal, docs, atlas.db, buildings.db and the JSON files together.
2. Select Explore the four-city demo to try 15 synthetic customers across Rasht, Arak, Yazd and Mehran.
3. Choose an .xlsx or .xlsm customer file, or drag it onto the window. Convert old .xls files to .xlsx in Excel first.
4. Confirm one worksheet, its header row and the address, city, province, name and optional phone columns. Only that worksheet is read. The demo sheet is named فروش; columns A–E are store name, city, address, mobile and province.
5. For multi-city lists leave Fixed city empty. For a single-city file you can provide a fixed city/province in Persian; it applies to every row.
6. Select Analyze and suggest territories and choose the city from the top of the dashboard.

LANGUAGES
The Persian package defaults to a Persian right-to-left interface and Persian report labels. The English package defaults to English left-to-right labels and Latin digits. The analysis engine and saved decision values are the same.
Place names, road names, addresses and original worksheet columns remain in their original language. Current geographic data and address rules target Iran and Persian-language Iranian addresses; an English interface is not an English-to-Persian address translator.
To override a package default, run RahYar.exe --lang en or RahYar.exe --lang fa. language.json controls the portable package default. An optional customer workbook path can follow the language option.

DASHBOARD
The statistics apply to the selected city. In multi-city files, miniature charts follow the city list: left-to-right in English and right-to-left in Persian. The highlighted point represents the current city.
Ready shows the share of rows that currently need no review. It is NOT a map-accuracy or address-accuracy score.
Click the Outside city statistic to filter the list. The Outside city navigation button opens the group decision dialog.
Use Sales map or Customers for a larger view; Dashboard shows both. Tooltips identify compact navigation icons. Pause at the top stops the animated lights and card movement; this preference is saved in the current Windows account.

TERRITORIES AND CORRECTIONS
Configure territories supports automatic detection, a chosen count from 1 to 24, one editable territory name per line, and saved settings.
Road or neighborhood names help match a manually named territory to the map. Unmatched names receive approximate axes: check and adjust their endpoints.
Click a territory to filter its customers. Drag the endpoint marker to recalculate the route. Removing or renaming a territory causes affected manual assignments to be reviewed.
Double-click a row to edit it. Select multiple rows with Ctrl/Shift, or hold Shift and drag a map rectangle to select located in-city customers from the current list.
Set location lets you click a customer's approximate position and assigns the nearest territory. Choose another row to cancel.

MAPS
The road map, address analysis and reports work locally without a map API key. Zoom using the wheel or +/−, drag to pan, and use Fit city to reset the view.
The optional Online map layer downloads visible OpenStreetMap tiles and caches them locally. It does not update the offline address database. The service sees your IP and displayed map area, not your workbook, customer names, phone numbers or address text.
Use the layers button to switch between flat and tilted views. Building footprints appear where available. Shadows and tilt are visual effects, not measured building heights. The tilted-view scale applies horizontally.

OUT-OF-CITY CUSTOMERS
Nearby towns/villages are kept separate for a supervisor's decision. Assign a group to an existing sales territory, keep it outside the city, create a separate sheet, or transfer it to a destination report.
Undecided rows remain in Outside city and Awaiting decision. A newly transferred destination is not automatically subdivided internally; analyze its list separately if needed.
Remembered decisions apply by place name to future imports for the same city. Save city settings stores axes and remembered rules in the current Windows account. Unsaved individual edits are not a saved project: export a report before closing.

EXCEL REPORTS
Export all cities or the current city as a combined workbook, separate per-city workbooks, or both.
The application always creates a NEW filename. It does not modify the input workbook or overwrite existing reports.
The guide links to city maps and territory lists. Each source row belongs to one final territory/group list. All customers, Review and corrections, and Duplicate phone numbers are additional reference sheets, not extra customers.
Original columns and source-row identifiers are retained. English report labels do not translate original customer data.
Formula cells use their last values saved by Excel. Recalculate and save the source in Excel before importing if needed. Original formulas, macros, PivotTables and formatting stay in the input and are not recreated in the new report.
Reports contain customer information. Check the destination and recipients before sharing them. No rows are automatically removed for repeated phone numbers.

ACCURACY AND COVERAGE
The package covers all 31 Iranian provinces. Map and address quality varies locally. Rasht, Arak, Yazd and Mehran are tested examples, not proof of equal accuracy everywhere.
Positions are approximate neighborhood/street matches rather than verified customer coordinates. Multiple customers may share a point. Review incomplete addresses, same-named places, dashed/approximate axes and city-boundary cases.
Routes divide sales responsibility. Traffic, one-way driving restrictions and travel times are not modeled. A missing city boundary is represented by an approximate circle.

EXPANSION TO IRAN AND THE WORLD
RahYar can be expanded throughout Iran and adapted to other countries. Improving Iranian coverage means enriching local map data and place rules. Another country requires its own geographic database, administrative boundaries, address and phone conventions, language support and local validation. Worldwide address support is not implemented in this release.

SOURCES, LICENSES AND DOWNLOADS
https://github.com/MeysamTofiq/RahYar
https://github.com/MeysamTofiq/RahYar/releases
Map data: © OpenStreetMap contributors; Geofabrik Iran extract, 2026-12-26. Derived map databases are under ODbL 1.0. Rasht reference corridors were prepared using OSRM/OpenStreetMap.
https://www.openstreetmap.org/copyright
https://opendatacommons.org/licenses/odbl/1-0/
https://download.geofabrik.de/asia/iran.html
https://operations.osmfoundation.org/policies/tiles/
The owner has not yet selected a separate software license for RahYar's original code. Public source visibility does not by itself grant redistribution or commercial-use rights. Map-data and third-party component licenses are separate; see NOTICE.md and licenses/.
The executable is not commercially code-signed. Verify the download source and SHA-256 checksum if Windows displays a reputation warning; do not disable system security.
