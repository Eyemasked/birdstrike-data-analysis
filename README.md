# birdstrike-data-analysis

Analysis of the [FAA National Wildlife Strike Database](https://wildlife.faa.gov/),
which records reports of aircraft striking wildlife in the US since 1990.

## Data

| File | In git | Description |
|---|---|---|
| `data/strikes.parquet` | yes | Cleaned copy of the database (358,258 rows × 102 columns, 33 MB) |
| `data/Public.xlsx` | no | Raw FAA export (151 MB, too large for GitHub) |

The raw export used here is dated 2026-10-20 (downloaded 2026-10-22). To get it:

```sh
curl -L -o database_excel.zip https://wildlife.faa.gov/assets/database_excel.zip
unzip database_excel.zip -d data/ && rm database_excel.zip
```

The FAA updates the database roughly weekly, so a new download may have more rows.
We will just be working with what was downloaded in the parquet file, we will be working with a static database

## Setup

This project uses [uv](https://docs.astral.sh/uv/) to manage Python and its packages.
uv reads the project's dependency list and builds a private Python environment for
the project, so the packages it installs never mix with the rest of your system.

### 1. Install uv (once per computer)

Windows (PowerShell):

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Open a new terminal afterwards and check that `uv --version` prints a version number.
You don't need to install Python yourself, because uv downloads it if it's missing.

### 2. Install the project's packages

From the project folder (the one containing `pyproject.toml`), run:

```sh
uv sync
```

This command:

1. Reads `pyproject.toml`, which lists the packages the project needs (pandas,
   matplotlib, and so on) and the Python version (3.12 or newer).
2. Reads `uv.lock`, which records the exact version of every package, so everyone
   working on the project gets the same versions.
3. Downloads Python 3.12 if your computer doesn't have it already.
4. Creates a `.venv` folder in the project and installs the packages into it. The
   packages come from [PyPI](https://pypi.org/), the public Python package index.
   uv keeps a cache, so later runs are fast and mostly work offline.

`.venv` is not in git, and you can delete it at any time. `uv sync` rebuilds it.
`uv sync` doesn't download the data files, which are covered in [Data](#data).

Run `uv sync` again whenever you pull changes that modify `pyproject.toml` or
`uv.lock`. Running it when nothing changed is harmless and takes under a second.

### 3. Run code

Put `uv run` in front of a command to run it inside the project's environment:

```sh
uv run eda.py
uv run python            # interactive Python prompt
```

`uv run` syncs the environment first, so it also picks up dependency changes.
It works from any subfolder of the project, but file paths in the command are
relative to the folder you're in.

You can also activate the environment so plain `python` uses it:

```sh
source .venv/bin/activate     # macOS / Linux
.venv\Scripts\activate        # Windows
```

Run `deactivate` to leave it. In VS Code, choose **Python: Select Interpreter** and pick
the interpreter in `.venv`.

### Adding or removing packages

```sh
uv add seaborn       # install a package and record it in pyproject.toml and uv.lock
uv remove seaborn    # uninstall it and remove it from both files
```

Commit the changes to `pyproject.toml` and `uv.lock` so others get the package on
their next `uv sync`. Don't install packages with `pip install` or `uv pip install`.
They aren't recorded in either file, and the next `uv sync` uninstalls them.

### Loading the data

Load the data with:

```python
import pandas as pd
df = pd.read_parquet("data/strikes.parquet")
```

## Rebuilding the Parquet file

```sh
uv run scripts/convert_to_parquet.py data/Public.xlsx data/strikes.parquet
uv run scripts/verify_parquet.py data/Public.xlsx data/strikes.parquet
```

`verify_parquet.py` re-reads the workbook with a second Excel parser (openpyxl)
and compares every cell against the Parquet file. It should end with `RESULT: PASS`.
`scripts/inspect_xlsx.py` prints a workbook's sheets and first rows.

## Notes on the cleaned data

- Only empty cells are missing values. Text such as `"None"` is kept, because it
  is a real category in columns like `PRECIPITATION` and `EFFECT`.
- `INCIDENT_DATE` is a date, and whole-number columns are integers.
- `LATITUDE`/`LONGITUDE` are numeric. 22 values in the source were truncated
  or in degrees-minutes-seconds and are set to missing (the verifier lists them).
- 17 columns mix numbers and text in the source and are stored as text, e.g.
  `NUM_STRUCK` (ranges like `"2-10"`) and `RUNWAY` (`"35L"`). Clean them before
  numeric analysis.
- Reporting strikes to the FAA is voluntary, so counts reflect reporting effort as
  well as actual strikes, especially before about 2009.
- From 2016 the FAA grades most damaging strikes `M?` (damage of uncertain
  severity) instead of `M`/`S`, so counts of substantial damage drop sharply after
  2015. The per-part `DAM_*` flags stay consistent. `SIZE` is assigned from the
  species, not reported by pilots.

## Part 1: where strikes hurt aircraft, by part and by height

**Question:** which aircraft parts are damaged by bird strikes, and at what
height above ground is a strike most likely to cause damage?

```sh
uv run part_damage.py                     # tables to stdout, figures/part1_*.png
```

| Figure | Contents |
|---|---|
| `figures/part1_parts.png` | Strikes and damage per part, and damage rate per part (large vs. small airplanes) |
| `figures/part1_height.png` | Strikes and damage rate by height band (large vs. small airplanes) |
| `figures/part1_part_height_heatmap.png` | Damage rate by part × height band (large airplanes) |

Findings are in [`findings/part1.md`](findings/part1.md).

Method notes:

- **Strikes:** bird strikes 2009–2025 with a damage level recorded. When
  `DAMAGE_LEVEL` is blank no part is ever flagged damaged, so those 12% of
  reports are dropped (as in Part 2).
- **Aircraft:** airplanes over 5,700 kg (`AC_MASS` 3–5) are the main group;
  small airplanes (`AC_MASS` 1–2) are a comparison.
- **Parts:** a part counts as struck if its `STR_` or `DAM_` flag is set.
  Engines 1–4 count as one part, "Engine". A strike can hit several parts.
- **Outcomes:** *damaged* is the part's `DAM_` flag (coded the same way
  2009–2025). *Serious* is part damaged and flight affected (aborted take-off,
  precautionary landing or engine shutdown), as in Part 2. Substantial/destroyed
  is shown for 2009–2015 only as a check. Rates have 95% Wilson intervals;
  cells with fewer than 30 strikes are not shown.
- **Height:** `HEIGHT` is feet above ground; 0 means on the runway. It is
  missing for 35% of strikes (17% in 2009, 46% in 2025), almost always together
  with a missing or "Arrival"/"Departure" phase of flight. Strikes without a
  height are a separate "Not reported" row in the tables and left out of the
  figures.

## Part 2: bird mass vs. certification limits

**Question:** do the birds that damage aircraft weigh more than each part was
certified to withstand, and is that getting more common?

```sh
uv run scripts/build_species_list.py      # once: seeds data/reference/species_mass.csv
uv run python -I scripts/fill_species_mass.py data/external/AVONET2_eBird.csv \
    data/external/ebird_taxonomy_2021.csv data/external/ebird_taxonomy_2026.csv
uv run mass_vs_cert.py                    # tables to stdout, figures/mass_*.png
```

Findings are in [`findings/part2.md`](findings/part2.md).

| File | Contents |
|---|---|
| `data/reference/cert_limits.csv` | Bird-strike limit per aircraft part, checked against the eCFR on 2026-11-17 (text in `data/external/ecfr/`) |
| `data/reference/species_mass.csv` | Body mass for the 109 bird species/groups in 89% of identified damaging strikes, 2009–2025 |
| `data/external/avonet/AVONET_Supplementary_dataset_1.xlsx` | Original AVONET workbook from figshare (all sheets) |
| `data/external/AVONET2_eBird.csv` | Its `AVONET2_eBird` sheet: species averages, eBird 2021 taxonomy (masses mostly from Dunning 2008) |
| `data/external/ebird_taxonomy_*.csv` | eBird/Clements taxonomy, 2021 (AVONET's) and current, from the eBird API |

Method notes:

- **Aircraft:** airplanes over 5,700 kg (`AC_MASS` 3–5) stand in for the
  transport category (14 CFR Part 25). Engine results use turbine engines only.
- **Outcomes:** the standards require continued safe flight, not "no damage".
  The main outcome is *part damaged and flight affected* (aborted take-off,
  precautionary landing or engine shutdown). Substantial/destroyed is checked on
  2009–2015 only (see the grading note above).
- **Groups:** rows such as "Gulls" use the FAA's nested species codes (gulls are
  `NE1*`). Mass is a strike-weighted mean of member species, with min/max kept for
  robustness checks.
- **Engines:** the large-bird limit depends on inlet area (1.85, 2.75 or 3.65 kg),
  which the strike data doesn't record. The 1.85 kg floor is used.

Sources:

- Tobias, J. A. et al. (2022). AVONET: morphological, ecological and geographical
  data for all birds. *Ecology Letters* 25, 581–597. doi:10.1111/ele.13898 (CC BY 4.0).
  Workbook "AVONET Supplementary dataset 1.xlsx" from
  [figshare](https://doi.org/10.6084/m9.figshare.16586228.v7), saved as
  `data/external/avonet/AVONET_Supplementary_dataset_1.xlsx` (MD5
  `1445afdcfb6df784010c2ca034544bc8`, matches figshare's checksum). The CSV is its
  `AVONET2_eBird` sheet exported with pandas. figshare blocks scripted downloads,
  so the workbook was downloaded in a browser.
- eBird/Clements taxonomy: `https://api.ebird.org/v2/ref/taxonomy/ebird?fmt=csv&version=2021`
- 14 CFR 25.571(e), 25.631, 25.775(b), 33.76, 23.2320(b), 29.631 via
  [eCFR](https://www.ecfr.gov/).

Limitations: half of strikes to transport airplanes are by unidentified birds;
mass is a species average, not the struck bird's weight; `AC_MASS` only
approximates certification category; the data has no aircraft build year, so
planes certified before a rule took effect are included; reporting is voluntary.

## Part 3: strike rates by airport, and deer

**Question:** which airports have more damaging strikes than their traffic
explains, and do airport wildlife programs keep deer off runways?

```sh
uv run --with lxml python -I scripts/build_airport_ops.py \
    data/external/opsnet/atads_airport_ops_2009_2025.html \
    data/external/ourairports/airports.csv   # once: builds data/reference/airport_ops.csv
uv run airport_rates.py                       # tables to stdout and findings/part3/*.csv, charts to figures/
```

Each table is also saved as a CSV in `findings/part3/`, ready to open in Excel or
Google Sheets. `airport_ranking.csv` lists all 107 ranked airports and
`airport_change.csv` all 103 before/after airports (the printout shows only the
top rows).

Findings are in [`findings/part3.md`](findings/part3.md).

| Figure | Contents |
|---|---|
| `figures/airport_top_rates.png` | The 15 towered airports with the highest damaging-strike rates, 2016–2025 |
| `figures/airport_rate_trend.png` | National strike and damaging-strike rates per operation, 2009–2025 |
| `figures/ground_species.png` | Damaging land-mammal strikes by species |
| `figures/deer_by_airport_type.png` | Deer strikes at airports with vs. without scheduled airline service, 1995–2025 |

| File | Contents |
|---|---|
| `data/reference/airport_ops.csv` | Take-offs + landings per towered airport and year, 2009–2025, with ICAO code, name, state |
| `data/external/opsnet/atads_airport_ops_2009_2025.html` | FAA ATADS Airport Operations standard report ([OPSNET](https://aspm.faa.gov/opsnet/sys/Airport.asp)) |
| `data/external/ourairports/airports.csv` | [OurAirports](https://ourairports.com/data/) airport list (public domain): FAA → ICAO codes, scheduled service |

Method notes:

- **Rates:** damaging strikes (`M?`, `M`, `S`, `D`) per 100,000 operations.
  Damaging strikes are used instead of all strikes because total counts depend
  on how hard each airport searches for and reports strikes.
- **Ranking:** 2016–2025; only airports with ≥500,000 operations and ≥10
  damaging strikes are ranked. Each is compared to the national rate as a
  plain ratio ("× national").
- **Before/after:** 2009–2015 vs. 2016–2025 for each airport.
- **Deer:** airports are split by whether they have scheduled airline service
  (OurAirports). Those fall under 14 CFR Part 139, which requires wildlife
  hazard management (revised 2004, when the FAA also issued deer-fencing
  guidance, CertAlert 04-16). Deer strikes are counted per 10,000 reported
  strikes to adjust for each group's reporting effort.

Limitations: ATADS covers towered airports only, and only while the tower is
open, so untowered airports (15% of damaging strikes) aren't ranked; 22% of
strikes have no airport; scheduled service is today's status, not historical;
most of the deer decline at airline airports came before 2004, so it can't be
credited to the 2004 rule alone.
