"""Fill scientific names and body masses in data/reference/species_mass.csv.

FAA common name -> eBird/Clements taxonomy (scientific name) -> AVONET
species averages (eBird taxonomy sheet, mass in grams, mostly Dunning 2008).

Group rows such as "Gulls" (FAA code NE1) get the range of masses across the
identified species whose FAA code starts with the group's code, and a
strike-weighted mean of those species as mass_kg.

Only empty cells are filled, so values entered by hand are never overwritten.
Rows that can't be matched are printed for manual entry (or an ALIASES entry).

Run with:
  uv run python -I scripts/fill_species_mass.py data/external/AVONET2_eBird.csv \
      data/external/ebird_taxonomy_2021.csv data/external/ebird_taxonomy_2026.csv
"""

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
MASS = ROOT / "data" / "reference" / "species_mass.csv"
STRIKES = ROOT / "data" / "strikes.parquet"
START, END = 2009, 2025

# FAA common name -> scientific name, where the FAA name differs from eBird's
# or eBird's current name differs from AVONET's (2021) taxonomy.
ALIASES: dict[str, str] = {
    "Herring gull": "Larus argentatus",  # eBird split American herring gull (L. smithsonianus) after 2021
    "American barn owl": "Tyto alba",  # AVONET 2021 still lumps T. furcata into T. alba
    "Western cattle egret": "Bubulcus ibis",  # AVONET 2021 lumps western/eastern cattle egret
    "Whimbrel": "Numenius phaeopus",  # eBird later split Hudsonian whimbrel
    "Willet": "Tringa semipalmata",
}

# FAA "complex" rows that cover several species with no FAA member codes:
# mass range across the listed species, mean = unweighted mean.
COMPLEXES: dict[str, list[str]] = {
    "Snow goose/Ross's goose complex": ["Anser caerulescens", "Anser rossii"],
    "Western/Clark's grebe complex": ["Aechmophorus occidentalis", "Aechmophorus clarkii"],
    # Large white-headed gulls regularly found in the US.
    "White-headed gull complex": [
        "Larus delawarensis", "Larus argentatus", "Larus californicus",
        "Larus occidentalis", "Larus glaucescens", "Larus hyperboreus", "Larus marinus",
    ],  # fmt: skip
}


def norm(name: str) -> str:
    return name.casefold().replace("’", "'").replace("-", " ").strip()


avonet_path, tax2021_path, tax_now_path = sys.argv[1], sys.argv[2], sys.argv[3]
avonet = pd.read_csv(avonet_path, encoding="utf-8-sig")
avonet_mass = avonet.set_index("Species2").Mass / 1000  # g -> kg
avonet_src = avonet.set_index("Species2")["Mass.Source"]


def species_table(path: str) -> pd.DataFrame:
    tax = pd.read_csv(path)
    return tax[tax.CATEGORY == "species"]


# AVONET uses the 2021 eBird/Clements taxonomy, so match on it first; fall back
# to the current taxonomy for names coined since, mapped back to 2021 by the
# (stable) eBird species code.
tax2021 = species_table(tax2021_path)
tax_now = species_table(tax_now_path)
name_2021 = dict(zip(tax2021.COMMON_NAME.map(norm), tax2021.SCIENTIFIC_NAME))
code_2021 = dict(zip(tax2021.SPECIES_CODE, tax2021.SCIENTIFIC_NAME))
name_now = dict(zip(tax_now.COMMON_NAME.map(norm), zip(tax_now.SPECIES_CODE, tax_now.SCIENTIFIC_NAME)))


def scientific(faa_name: str) -> str | None:
    if faa_name in ALIASES:
        return ALIASES[faa_name]
    if norm(faa_name) in name_2021:
        return name_2021[norm(faa_name)]
    if norm(faa_name) in name_now:
        code, sci = name_now[norm(faa_name)]
        return code_2021.get(code, sci)
    return None


def mass_of(sci: str | None) -> float | None:
    return avonet_mass.get(sci) if sci else None


m = pd.read_csv(MASS, dtype={"is_group": "boolean"})
for col in ["scientific_name", "source"]:
    m[col] = m[col].astype("string")

strikes = pd.read_parquet(STRIKES, columns=["SPECIES", "SPECIES_ID", "INCIDENT_YEAR"])
strikes = strikes[strikes.INCIDENT_YEAR.between(START, END)]
counts = strikes.groupby(["SPECIES_ID", "SPECIES"]).size().rename("n").reset_index()

unmatched = []
group_gaps = []
for i, row in m.iterrows():
    if pd.notna(row.mass_kg):
        continue
    if row.species in COMPLEXES:
        masses = pd.Series([mass_of(s) for s in COMPLEXES[row.species]]).dropna()
        m.loc[i, "is_group"] = True
        m.loc[i, ["mass_min_kg", "mass_max_kg", "mass_kg"]] = [masses.min(), masses.max(), masses.mean()]
        m.loc[i, "source"] = f"AVONET; unweighted mean of {len(masses)} species: " + "; ".join(COMPLEXES[row.species])
        continue
    children = counts[
        counts.SPECIES_ID.str.startswith(row.species_id)
        & (counts.SPECIES_ID != row.species_id)
        & ~counts.SPECIES.str.startswith("Unknown")
    ]
    if len(children):
        children = children.assign(mass=children.SPECIES.map(lambda s: mass_of(scientific(s))))
        known = children.dropna(subset=["mass"])
        missing = children[children.mass.isna()]
        if len(missing):
            group_gaps.append((row.species, missing.sort_values("n", ascending=False)))
        if known.empty:
            unmatched.append(row.species)
            continue
        m.loc[i, "is_group"] = True
        m.loc[i, "mass_min_kg"] = known.mass.min()
        m.loc[i, "mass_max_kg"] = known.mass.max()
        m.loc[i, "mass_kg"] = (known.mass * known.n).sum() / known.n.sum()
        share = known.n.sum() / children.n.sum()
        m.loc[i, "source"] = (
            f"AVONET; strike-weighted mean of {len(known)} member species "
            f"(FAA code {row.species_id}*, {share:.0%} of member strikes matched)"
        )
        continue

    sci = scientific(row.species)
    mass = mass_of(sci)
    if mass is None:
        unmatched.append(row.species)
        if sci and pd.isna(row.scientific_name):
            m.loc[i, "scientific_name"] = sci
        continue
    m.loc[i, ["mass_kg", "mass_min_kg", "mass_max_kg"]] = mass
    m.loc[i, "is_group"] = False
    if pd.isna(row.scientific_name):
        m.loc[i, "scientific_name"] = sci
    if pd.isna(row.source):
        m.loc[i, "source"] = f"AVONET ({avonet_src.get(sci)})"

for col in ["mass_kg", "mass_min_kg", "mass_max_kg"]:
    m[col] = m[col].astype(float).round(4)
m.to_csv(MASS, index=False)

filled = m.mass_kg.notna()
print(f"{filled.sum()} of {len(m)} species have a mass")
print(f"covering {m.loc[filled, 'damaging_strikes'].sum() / m.damaging_strikes.sum():.1%} of their damaging strikes")
if unmatched:
    print("\nNo mass found (add to ALIASES or enter by hand):")
    for name in unmatched:
        print(f"  {name}")
if group_gaps:
    print("\nGroup members with no mass (excluded from the group's range):")
    for name, missing in group_gaps:
        items = ", ".join(f"{r.SPECIES} ({r.n})" for r in missing.itertuples())
        print(f"  {name}: {items}")
