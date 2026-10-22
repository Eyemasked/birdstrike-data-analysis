"""Print sheet names, dimensions and the first rows of an Excel workbook."""
import sys
from python_calamine import CalamineWorkbook

wb = CalamineWorkbook.from_path(sys.argv[1])
for name in wb.sheet_names:
    sheet = wb.get_sheet_by_name(name)
    print(f"{name}: {sheet.height} rows x {sheet.width} cols")
    for row in sheet.to_python(nrows=3):
        print("   ", row[:12])
