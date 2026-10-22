"""Convert the FAA wildlife strike workbook (Public.xlsx) to Parquet.

Types are tightened without changing values:
  - float columns whose values are all whole numbers become nullable Int64
  - columns holding a mix of Python types become strings
  - INCIDENT_DATE becomes a date
  - LATITUDE/LONGITUDE become floats (unparseable entries -> null)
"""
import sys
from collections import Counter

import pandas as pd

src, dst = sys.argv[1], sys.argv[2]
# Only empty cells are missing: pandas would otherwise null text such as
# "None" and "N/A", and "None" is a real category (e.g. PRECIPITATION, EFFECT).
df = pd.read_excel(src, engine="calamine", keep_default_na=False, na_values=[""])
print(f"read {len(df):,} rows x {df.shape[1]} cols")

for col in df.columns:
    s = df[col]
    if pd.api.types.is_float_dtype(s):
        nonnull = s.dropna()
        if (nonnull == nonnull.round()).all():
            df[col] = s.astype("Int64")
    elif s.dtype == object or pd.api.types.is_string_dtype(s):
        kinds = Counter(type(v).__name__ for v in s.dropna())
        if len(kinds) > 1:
            print(f"  mixed types in {col}: {dict(kinds)} -> string")
        df[col] = s.map(lambda v: v if pd.isna(v) else str(v)).astype("string")


# A handful of coordinates in the source are truncated ("37.07,-77") or in
# degrees-minutes-seconds; they cannot be read reliably, so they become null.
for col in ["LATITUDE", "LONGITUDE"]:
    num = pd.to_numeric(df[col], errors="coerce")
    print(f"{col}: {(num.isna() & df[col].notna()).sum()} unparseable values set to null")
    df[col] = num

dates = pd.to_datetime(df["INCIDENT_DATE"], format="%Y-%m-%d", errors="coerce")
bad = dates.isna() & df["INCIDENT_DATE"].notna()
print(f"INCIDENT_DATE: {bad.sum()} unparseable values")
if not bad.any():
    df["INCIDENT_DATE"] = dates.dt.date

df.to_parquet(dst, index=False, compression="zstd")
print(f"wrote {dst}")
print(df.dtypes.value_counts().to_string())
