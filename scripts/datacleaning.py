"""Clean the strike data for modeling and write it to data/data_clean.parquet.

data/strikes.parquet is left unchanged because the EDA scripts report on
missing values across all rows.

Steps:
  - drop rows with no DAMAGE_LEVEL (the model estimates damage given a
    strike, so reports with an unknown damage level can't be used)

Run with: uv run scripts/datacleaning.py
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "strikes.parquet"
DST = ROOT / "data" / "data_clean.parquet"

df = pd.read_parquet(SRC)
print(f"read {len(df):,} rows")

# Drop rows with no damage level.
before = len(df)
df = df.dropna(subset=["DAMAGE_LEVEL"])
print(f"dropped {before - len(df):,} rows with no DAMAGE_LEVEL")
print(df.DAMAGE_LEVEL.value_counts().to_string())

# Flag substantial (S) or destroyed (D) damage as severe.
df["SEVERE_DAMAGE"] = df["DAMAGE_LEVEL"].isin(["S", "D", "M?"]).astype("int8")
print(
    f"SEVERE_DAMAGE: {df.SEVERE_DAMAGE.sum():,} severe "
    f"({df.SEVERE_DAMAGE.mean():.2%} of rows)"
)

df.to_parquet(DST, index=False, compression="zstd")
print(f"wrote {len(df):,} rows to {DST.relative_to(ROOT)}")
