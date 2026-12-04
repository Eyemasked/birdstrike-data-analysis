"""Tidy the FAA ATADS airport-operations report into data/reference/airport_ops.csv.

Input: ATADS > Airport Operations > Standard Report, all facilities, calendar
years 2009-2025, grouped by Airport and Date, saved from
https://aspm.faa.gov/opsnet/sys/Airport.asp (MS Excel output is really an HTML
table). ATADS counts operations (take-offs + landings) at FAA and contract
towers while the tower is open, so untowered airports are not in it.

Second input: OurAirports airports.csv (public domain,
https://davidmegginson.github.io/ourairports-data/airports.csv) for the
FAA -> ICAO code lookup, name, state and coordinates.

Output columns: faa_id (3-letter FAA code), airport_id (ICAO code as used in the
strike data), name, state, lat, lon, year, air_carrier, air_taxi, general_aviation, military
(itinerant), local_civil, local_military, total_ops, commercial_ops
(air carrier + air taxi).

Run with:
  uv run --with lxml python -I scripts/build_airport_ops.py \
      data/external/opsnet/atads_airport_ops_2009_2025.html \
      data/external/ourairports/airports.csv
"""

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DST = ROOT / "data" / "reference" / "airport_ops.csv"
STRIKES = ROOT / "data" / "strikes.parquet"

COLUMNS = ["faa_id", "year", "air_carrier", "air_taxi", "general_aviation", "military",
           "itinerant_total", "local_civil", "local_military", "local_total", "total_ops"]  # fmt: skip

US = ["US", "PR", "VI", "GU", "AS", "MP"]  # states and territories
OVERRIDES = {"XFL": "KFIN"}

raw = pd.read_html(sys.argv[1])[0].iloc[:, : len(COLUMNS)]
raw.columns = COLUMNS
ops = raw[raw.year.astype(str).str.fullmatch(r"\d{4}")].copy()  # drop sub-total and total rows
for col in COLUMNS[1:]:
    ops[col] = pd.to_numeric(ops[col]).astype("int64")
ops["commercial_ops"] = ops.air_carrier + ops.air_taxi

# Match the FAA code to the ICAO code the strike database uses. The ICAO code is
# K + FAA code in the contiguous US but has no fixed pattern in Alaska, Hawaii
# and the territories (FAI -> PAFA, OGG -> PHOG), so look it up in OurAirports,
# whose local_code column is the FAA code.
airports = pd.read_csv(sys.argv[2], keep_default_na=False, na_values=[""])
airports = airports[airports.iso_country.isin(US) & airports.local_code.notna()]
airports = airports.assign(icao=airports.icao_code.fillna(airports.gps_code).fillna(airports.ident))
info = (
    airports.drop_duplicates("local_code")
    .set_index("local_code")[["icao", "name", "iso_region", "latitude_deg", "longitude_deg"]]
    .rename(columns={"icao": "airport_id", "iso_region": "state", "latitude_deg": "lat", "longitude_deg": "lon"})
)
info["state"] = info.state.str.split("-").str[-1].where(info.state.str.startswith("US-"), info.state.str[:2])

ops = ops.drop(columns=["itinerant_total", "local_total"]).join(info, on="faa_id")
# Codes OurAirports no longer lists under their old FAA code (closed or renamed
# airports): the strike data uses K + code, except Flagler, which it files
# under the new code KFIN for every year.
ops["airport_id"] = ops.airport_id.fillna(ops.faa_id.map(OVERRIDES)).fillna("K" + ops.faa_id)
# PBI was renamed DJT in 2025; ATADS and the strike data still use PBI.
ops.loc[ops.faa_id == "PBI", "airport_id"] = "KPBI"
ops = ops[["faa_id", "airport_id", "name", "state", "lat", "lon"] + [c for c in ops.columns if c not in info.columns and c != "faa_id"]]

DST.parent.mkdir(parents=True, exist_ok=True)
ops.to_csv(DST, index=False)

strike_ids = set(pd.read_parquet(STRIKES, columns=["AIRPORT_ID"]).AIRPORT_ID.dropna())
ids = ops.drop_duplicates("faa_id")
no_code = ids[ids.airport_id.isna()].faa_id
no_strikes = ids[ids.airport_id.notna() & ~ids.airport_id.isin(strike_ids)]
print(f"wrote {len(ops)} airport-years for {len(ids)} airports to {DST.relative_to(ROOT)}")
print(f"no ICAO code found ({len(no_code)}): {' '.join(no_code)}")
print(f"ICAO code never appears in the strike data ({len(no_strikes)}): "
      + " ".join(f"{r.faa_id}={r.airport_id}" for r in no_strikes.itertuples()))
