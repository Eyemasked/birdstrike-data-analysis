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

macOS / Linux:

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh
```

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
