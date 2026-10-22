"""Check strikes.parquet against Public.xlsx cell by cell.

The workbook is re-read with openpyxl, a different parser from the one used
for the conversion, so a reader bug cannot hide itself. Values are compared
after normalizing representation only: empty cell == null, numbers compare
numerically, dates compare as ISO strings, and text columns compare against
the text form of the Excel value.
"""
import datetime as dt
import math
import re
import sys
from collections import Counter, defaultdict

import openpyxl
import pyarrow.parquet as pq
import pyarrow.types as pat

xlsx_path, parquet_path = sys.argv[1], sys.argv[2]
KNOWN_NULLED = {"LATITUDE", "LONGITUDE"}  # unparseable coordinates set to null


def as_text(v):
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


XML_ESCAPE = re.compile(r"_x([0-9A-Fa-f]{4})_")


def norm_excel(v):
    if v is None or v == "":
        return None
    if isinstance(v, str):
        # openpyxl leaves OOXML control-character escapes (e.g. _x0000_) as-is
        return XML_ESCAPE.sub(lambda m: chr(int(m.group(1), 16)), v)
    if isinstance(v, dt.datetime):
        return v.date().isoformat()
    if isinstance(v, dt.date):
        return v.isoformat()
    return v


def same(xv, pv, kind):
    if xv is None or pv is None:
        return xv is None and pv is None
    if kind == "text":
        return as_text(xv) == pv
    if kind == "date":
        return str(xv)[:10] == pv.isoformat()
    if kind == "bool":
        return (xv if isinstance(xv, bool) else str(xv).upper() == "TRUE") == pv
    try:
        return math.isclose(float(xv), float(pv), rel_tol=1e-12, abs_tol=1e-12)
    except (TypeError, ValueError):
        return False


pf = pq.ParquetFile(parquet_path)
schema = pf.schema_arrow
kinds = []
for f in schema:
    t = f.type
    kinds.append("text" if pat.is_string(t) or pat.is_large_string(t)
                 else "date" if pat.is_date(t)
                 else "bool" if pat.is_boolean(t) else "num")

wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
print("sheets:", wb.sheetnames)
rows = wb[wb.sheetnames[0]].iter_rows(values_only=True)
header = list(next(rows))
print("header matches:", header == schema.names, f"({len(header)} columns)")
if header != schema.names:
    sys.exit("column names/order differ")

n = 0
mismatches = defaultdict(list)
known = []
nulls_x, nulls_p = Counter(), Counter()
for batch in pf.iter_batches(batch_size=50_000):
    cols = [c.to_pylist() for c in batch.columns]
    for i in range(batch.num_rows):
        xrow = next(rows)
        n += 1
        for j, name in enumerate(header):
            xv = norm_excel(xrow[j] if j < len(xrow) else None)
            pv = cols[j][i]
            nulls_x[name] += xv is None
            nulls_p[name] += pv is None
            if not same(xv, pv, kinds[j]):
                if name in KNOWN_NULLED and pv is None and isinstance(xv, str):
                    known.append((n + 1, name, xv))
                else:
                    mismatches[name].append((n + 1, xv, pv))
    print(f"  checked {n:,} rows", flush=True)

extra = sum(1 for r in rows if any(v not in (None, "") for v in r))
cells = n * len(header)
bad = sum(len(v) for v in mismatches.values())
print(f"\nrows: parquet {pf.metadata.num_rows:,}, compared {n:,}, extra non-empty Excel rows {extra}")
print(f"cells compared: {cells:,}")
print(f"known nulled coordinates: {len(known)}")
for r, c, v in known:
    print(f"    sheet row {r} {c}: {v!r}")
print(f"unexpected mismatches: {bad}")
for name, items in mismatches.items():
    print(f"  {name}: {len(items)} e.g. {items[:3]}")
null_diff = {c: (nulls_x[c], nulls_p[c]) for c in header
             if nulls_x[c] != nulls_p[c]}
print("null-count differences (excel, parquet):", null_diff or "none")
ok = bad == 0 and extra == 0 and n == pf.metadata.num_rows
print("\nRESULT:", "PASS" if ok else "FAIL")
