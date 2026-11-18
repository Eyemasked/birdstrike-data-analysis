"""Seed data/reference/species_mass.csv with the bird species that need a body mass.

Ranks identified bird species (2009-2025) by damaging strikes (M/S/D) and by
strikes to each aircraft part, keeps the union of the top lists, and writes
them with empty mass columns to fill by hand (AVONET or Dunning).
Refuses to overwrite an existing file so hand-entered masses are never lost.

Run with: uv run scripts/build_species_list.py
"""

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "strikes.parquet"
DST = ROOT / "data" / "reference" / "species_mass.csv"

START, END = 2009, 2025
TOP_DAMAGING = 100
TOP_PER_PART = 20
DAMAGED = ["M", "S", "D"]
PARTS = ["RAD", "WINDSHLD", "NOSE", "ENG1", "ENG2", "ENG3", "ENG4",
         "WING_ROT", "FUSE", "TAIL"]  # fmt: skip

if DST.exists():
    sys.exit(f"{DST.relative_to(ROOT)} already exists; delete it first to regenerate")

df = pd.read_parquet(SRC)
df = df[df.INCIDENT_YEAR.between(START, END)]
# Bird codes start with a letter; U* are unidentified birds (no species mass).
code = df.SPECIES_ID.str.slice(0, 1)
birds = df[code.str.isalpha().fillna(False) & (code != "U")]

damaging = birds[birds.DAMAGE_LEVEL.isin(DAMAGED)].SPECIES.value_counts()
keep = set(damaging.head(TOP_DAMAGING).index)
for part in PARTS:
    keep |= set(birds[birds[f"STR_{part}"].fillna(0) == 1].SPECIES.value_counts().head(TOP_PER_PART).index)

ids = birds.groupby("SPECIES").SPECIES_ID.first()
out = pd.DataFrame(
    {
        "species": sorted(keep),
    }
)
out["species_id"] = out.species.map(ids)
out["strikes"] = out.species.map(birds.SPECIES.value_counts())
out["damaging_strikes"] = out.species.map(damaging).fillna(0).astype(int)
for col in ["scientific_name", "mass_kg", "mass_min_kg", "mass_max_kg", "is_group", "source"]:
    out[col] = pd.NA
out = out.sort_values("damaging_strikes", ascending=False)

covered = out.damaging_strikes.sum() / damaging.sum()
DST.parent.mkdir(parents=True, exist_ok=True)
out.to_csv(DST, index=False)
print(f"wrote {len(out)} species to {DST.relative_to(ROOT)}")
print(f"they cover {covered:.1%} of identified damaging bird strikes {START}-{END}")
