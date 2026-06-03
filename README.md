# Replace and Export - Inkscape Extension

This extension facilitates batch card production by performing search-and-replace operations on SVG source code. It reads a CSV file where each row defines a set of replacements, performs string substitution directly on the raw SVG source, and writes each result as a separate output SVG (optionally exports to PNG). 

It can be useful for producing decks of cards for boardgames.

## Functionality

The extension takes two inputs: the source code of the currently open SVG document, and a CSV file defining the search-and-replace data. For each data row in the CSV, the extension copies the raw SVG, performs text substitutions based on the CSV, and writes out a distinct file. The result is one exported asset per CSV row, each populated with its corresponding values.

1. Read raw SVG source of the currently open document. The document must be saved first, so the file path is available on disk.
2. Parse CSV data. The CSV file must follow a three-row header structure:

   | Row | Purpose |
   |-----|---------|
   | Row 1 | Headers: placeholder strings that will be searched for in the SVG source |
   | Row 2 | Datatypes: type declarations for validation (`STRING`, `BOOLEAN`, `COLOR`) |
   | Row 3+ | Data rows: one row per output card |

   There are two predefined headers that are excluded from search-and-replace operations:
   - `filename` — used as the output file name for that row
   - `skip` — when set different to `0`, the row is excluded from processing

3. Data validation before any replacement, each cell is checked against its declared datatype:
   - `STRING` — any string
   - `BOOLEAN` — must be `0` or `1`
   - `COLOR` — a 6-character hexadecimal colour code (without leading `#`)
4. Search-and-replace: For each data row, the extension copies the SVG template string and replaces every occurrence of each header placeholder with the corresponding cell value. This operates on raw text — it is **not** a DOM-aware replacement, so placeholders must be chosen to be unique enough to avoid unintended matches in SVG markup, metadata, or comments.

5. Export modified SVG to `cards/` subfolder in current document directory. 

## Installation

Download the two files `ReplaceAndExport.inx` and `ReplaceAndExport.py`. Copy these files to your Inkscape extension folder. To find the location of that folder
open the Inkscape preferences dialog (menu `Edit/Preferences`) and look at `System/System info/User extensions`.

You must restart Inkscape after copying the files to your Inkscape extension folder. There should now be a menu item called `Extensions/Boardgames/ReplaceAndExport...`. This opens the settings window for the extension.

## Example

After installing the extension you can test how it works with the provided example. 

1. Download the folder `example`

2. Open the SVG file `template.svg`

<img src="https://github.com/pablodemergelina/inkscape-extension-replace-and-export/blob/main/assets/example-svg.png" alt="SVG Template" width="600" />

3. On Inkscape, go to `Extensions/Boardgames/Replace and export`

4. On CSV dataset select the CSV file `replacements.csv`

<img src="https://github.com/pablodemergelina/inkscape-extension-replace-and-export/blob/main/assets/example-csv.png" alt="CSV Dataset" width="600" />

5. Click on `Apply` and check resulting assets inside `cards` folder

<img src="https://github.com/pablodemergelina/inkscape-extension-replace-and-export/blob/main/assets/example-output.png" alt="Exported Cards" width="600" />



