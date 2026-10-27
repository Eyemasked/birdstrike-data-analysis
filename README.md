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

```sh
uv venv .venv
uv pip install -r requirements.txt
```

(or `python -m venv .venv && .venv/bin/pip install -r requirements.txt`)

Load the data with:

```python
import pandas as pd
df = pd.read_parquet("data/strikes.parquet")
```

## Rebuilding the Parquet file

```sh
.venv/bin/python scripts/convert_to_parquet.py data/Public.xlsx data/strikes.parquet
.venv/bin/python scripts/verify_parquet.py data/Public.xlsx data/strikes.parquet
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
