import inkex            # Core library for Inkscape extensions
# from lxml import etree  # Inkscape uses lxml for its SVG DOM
import sys              # Used to terminate the script gracefully
import os               # Handles file paths
import csv              # Used to parse CSV file

class ReplaceAndExportExtension(inkex.EffectExtension):  
    """
    This extension provides automated text replacement functionality combined with batch export
    capabilities. It search-and-replace operations directly on SVG code, then exports the modified
    artwork.
    """

    REQUIRED_HEADERS = {'filename', 'skip'}
    VALID_DATATYPES = {'BOOLEAN', 'COLOR', 'STRING'} 
    
    def __init__(self):
        inkex.Effect.__init__(self)

    def add_arguments(self, pars):
        pars.add_argument("--csv_file", type=str, default=None)
        pars.add_argument("--export_png", type=inkex.Boolean, default=True)
        pars.add_argument("--dpi", type=int, default=900)

    def effect(self):
        """
        Main execution method called by Inkscape after argument parsing.
        Workflow:
        1. Validate CSV file path and extension
        2. Load and parse CSV (headers, datatypes, data rows)
        3. Filter out skipped rows
        4. Proceed to card generation (next phase)
        """ 

        inkex.utils.errormsg("⦿ Using current document as template.")  
        
        # Check current SVG template is available
        template_path = self.document_path()
        if self.document is None:
            raise inkex.utils.AbortExtension("× ERROR: No document is open. Open an SVG file first.")
        
        if template_path is None:
            raise inkex.utils.AbortExtension(
                "✗ ERROR: The current document has not been saved. Please save your SVG file first."
            )

        try:
            with open(template_path, 'r', encoding='utf-8') as svg_file:
                svg_template = svg_file.read()

        except FileNotFoundError:
            raise inkex.utils.AbortExtension(f"✗ ERROR: Source file not found at '{self.document_path}'. The file may have been moved or deleted.")
        except PermissionError:
            raise inkex.utils.AbortExtension(f"✗ ERROR: Permission denied reading '{self.document_path}'. Check file permissions.")
        except UnicodeDecodeError:
            raise inkex.utils.AbortExtension(f"✗ ERROR: The file '{self.document_path}' is not valid UTF-8 text. SVG files must be UTF-8 encoded.")
        except Exception as e:
            raise inkex.utils.AbortExtension(f"✗ ERROR: Failed to read source file: {str(e)}")

        inkex.utils.errormsg("✓ Raw SVG template loaded successfully.")  
        inkex.utils.errormsg("\n⦿ Checking CSV file path...")

        # Import arguments
        csv_path = self.options.csv_file
        export_png = self.options.export_png
        dpi = self.options.dpi

        # Check CSV path, file and extension
        if csv_path is None or csv_path.strip() == "":
            raise inkex.utils.AbortExtension("× ERROR: No CSV file path provided.")
        if not os.path.isfile(csv_path):
            raise inkex.utils.AbortExtension(f"× ERROR: CSV file not found at '{csv_path}'.")
        _, csv_ext = os.path.splitext(csv_path)
        if csv_ext.lower() != ".csv":
            raise inkex.utils.AbortExtension(f"× ERROR: '{csv_path}' is not a .csv file.")
                    
        inkex.utils.errormsg("✓ CSV file path validated.")
        inkex.utils.errormsg("\n⦿ Parsing CSV file...")

        # Read CSV file
        try:
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                csv_raw = list(reader)
            if not csv_raw:
                raise inkex.utils.AbortExtension("× ERROR: CSV file is empty.")
            if len(csv_raw) < 3:
                raise inkex.utils.AbortExtension("× ERROR: CSV must have at least 3 rows (Headers, Types, Data)")
            
            # Extract headers and datatypes
            headers = csv_raw[0]
            datatypes = csv_raw[1]
            data_all = csv_raw[2:]

        except FileNotFoundError:
            raise inkex.utils.AbortExtension(f"× ERROR: CSV file not found at '{csv_path}'")
        except Exception as e:
            raise inkex.utils.AbortExtension(f"× ERROR: Failed to parse CSV: {str(e)}.")

        inkex.utils.errormsg(f"✓ CSV loaded: {len(headers)} columns, {len(data_all)} data rows.")

        # Filter rows to skip
        if 'skip' in headers:
            skip_idx = headers.index('skip')
            data = [row for row in data_all if row[skip_idx].strip() == '0']
            inkex.utils.errormsg(f"✓ Filtered: {len(data)} rows remain.")
        else:
            data = data_all
            inkex.utils.errormsg("- WARNING: No 'skip' column found. Processing all rows.")
        
        inkex.utils.errormsg("\n⦿ Checking CSV data...")

        if not self.validate_data(headers, datatypes, data):
            return  

        inkex.utils.errormsg("✓ CSV data validated.")
        inkex.utils.errormsg("\n⦿ Replacing and exporting...")

        # Find the index of 'filename' if it exists, otherwise -1
        filename_idx = headers.index('filename') if 'filename' in headers else -1
        if filename_idx != -1:
            inkex.utils.errormsg("✓ Using 'filename' column for output filenames")
        else:
            inkex.utils.errormsg("- WARNING: Column 'filename' not found. Using row index for output filenames.")

        # Ensure export directory exists
        try:
            csv_dir = os.path.dirname(csv_path)
            export_path = os.path.join(csv_dir, "cards")
            os.makedirs(export_path, exist_ok=True)
        except Exception as e:
            raise inkex.utils.AbortExtension(f"× ERROR: Could not create export folder '{export_path}': {e}")

        # Replace and export
        inkex.utils.errormsg("")
        for row_idx, row in enumerate(data):
            # Get filename
            name = ""
            if filename_idx != -1:
                name = row[filename_idx]
                name = "".join([c for c in name if c.isalnum() or c in (' ', '_', '-', '.')]).rstrip()
            if not name:
                name = f"card_{row_idx}"

            inkex.utils.errormsg(f"  {(row_idx+1):0{len(str(len(data)))}d} Processing card '{name}'")

            # Use current SVG as template
            svg_string = svg_template

            # Text search and replace
            for col_idx, header in enumerate(headers):
                # Skip control columns
                if header in self.REQUIRED_HEADERS:
                    continue
                value = str(row[col_idx])
                # Warning about dangerous headers
                if header in ['id', 'class', 'style', 'width', 'height', 'viewBox', 'xmlns', 'transform']:
                    inkex.utils.errormsg(f"- WARNING: Replacing '{header}' may affect SVG structure.")

                svg_string = svg_string.replace(header, value)          

            # SVG file
            try:
                filename_svg = f"{name}.svg"
                export_file_svg = os.path.join(export_path, filename_svg)
                with open(export_file_svg, 'w', encoding='utf-8') as output_file_svg:
                    output_file_svg.write(svg_string)
            except UnicodeEncodeError as e:
                raise inkex.utils.AbortExtension(f"× ERROR: Could not encode replacement text to UTF-8: {e}")
            except IOError as e:
                raise inkex.utils.AbortExtension(f"  × ERROR: Failed to save {filename_svg}: {e}")
            except Exception as e:
                raise inkex.utils.AbortExtension(f"  × ERROR: Unexpected error saving {filename_svg}: {e}")

            # PNG file
            if export_png:
                try:
                    filename_png = f"{name}.png"
                    export_file_png = os.path.join(export_path, filename_png)
                    kwargs = {
                        'export_filename': export_file_png,
                        'export_type':'png',
                        'export_dpi':dpi,
                        'export_background':'#FFFFFF',
                    }
                    inkex.command.inkscape(export_file_svg, **kwargs)
                except inkex.command.ProgramRunError as e:
                    inkex.utils.errormsg(f"  ✗ Inkscape conversion failed for {filename_png}: {e}")
                except Exception as e:
                    inkex.utils.errormsg(f"  × ERROR: Unexpected error saving {filename_png}: {e}")

        inkex.utils.errormsg("\n✓ All rows were exported successfully.")
   
    def validate_data(self, headers, datatypes, data):
        
        # Check datatypes declarations
        invalid_datatypes = []
        for datatype in datatypes:
            if datatype.upper() not in self.VALID_DATATYPES:
                invalid_datatypes.append(datatype)
        if not invalid_datatypes:
            inkex.utils.errormsg("✓ Datatype declarations validated.")
        else:
            raise inkex.utils.AbortExtension(f"× ERROR: Invalid datatype declarations: {', '.join(invalid_datatypes)}")
            return False
      
        # Check values
        errors_found = False
        error_count = 0
        
        for row_idx, row in enumerate(data):
            for col_idx, header in enumerate(headers):
                value = row[col_idx]
                datatype = datatypes[col_idx]
                
                if not self.is_valid_value(datatype, value, header, row_idx):
                    errors_found = True
                    error_count += 1
        
        if errors_found:
            raise inkex.utils.AbortExtension(f"× ERROR: Found {error_count} validation errors. Please fix CSV.")
            return False
        
        inkex.utils.errormsg("✓ Replace values validated.")
        return True

    def is_valid_value(self, datatype, value, column, row):

        if datatype.upper() == 'BOOLEAN':
            if value not in ['0', '1']:
                inkex.utils.errormsg(f"× ERROR: Value '{value}' in cell C'{column}'-R{row+2+1} is not a valid string for type '{datatype}', it should be '0' or '1'.")
                return False

        elif datatype.upper() == 'COLOR':
            if not (isinstance(value, str) and len(value) == 6 and all(c in '0123456789abcdefABCDEF' for c in value)):
                inkex.utils.errormsg(f"× ERROR: Value '{value}' in cell C'{column}'-R{row+2+1} is not a valid color code for type '{datatype}'. It should be a 6-character hex string.")
                return False

        elif datatype.upper() == 'STRING':
            if not isinstance(value, str):
                inkex.utils.errormsg(f"× ERROR: Value '{value}' in cell C'{column}'-R{row+2+1} is not a valid string for type{datatype}'.")
                return False

        return True

if __name__ == "__main__":
    ReplaceAndExportExtension().run()


