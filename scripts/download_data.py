"""Download every outside dataset the project uses, then (optionally) rebuild
the processed files from them.

Sources (see the README for citations):
  1. FAA National Wildlife Strike Database   -> data/Public.xlsx
  2. AVONET (Tobias et al. 2022, figshare)   -> data/external/avonet/..., data/external/AVONET2_eBird.csv
  3. eBird/Clements taxonomy, 2021 and 2026  -> data/external/ebird_taxonomy_*.csv
  4. 14 CFR sections via the eCFR            -> data/external/ecfr/14CFR_*.txt
  5. OurAirports airport list                -> data/external/ourairports/airports.csv
  6. FAA ATADS airport operations            -> data/external/opsnet/atads_airport_ops_2009_2025.html
     (ATADS is a web form with no download link: this script prints the steps.)

Files that already exist are skipped, so running this never overwrites the copies
the analysis was done with. Use --force to download them again. Note that the FAA
database and OurAirports change over time, so a fresh download will not match
the copies used in the findings exactly.

--build then runs the scripts that turn the downloads into the processed files:
data/strikes.parquet, data/data_clean.parquet and data/reference/airport_ops.csv.
data/reference/species_mass.csv and cert_limits.csv were checked by hand and
are kept in git, so they are not rebuilt here.

Run with:
  uv run python -I scripts/download_data.py            # download what's missing
  uv run python -I scripts/download_data.py --build    # ...and rebuild processed files
  uv run python -I scripts/download_data.py --force    # download everything again
"""

import argparse
import hashlib
import html
import re
import shutil
import subprocess
import sys
import textwrap
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
EXT = DATA / "external"

USER_AGENT = "birdstrike-data-analysis download script (python urllib)"

FAA_ZIP = "https://wildlife.faa.gov/assets/database_excel.zip"
FAA_XLSX = DATA / "Public.xlsx"

AVONET_URL = "https://ndownloader.figshare.com/files/34480856"
AVONET_PAGE = "https://doi.org/10.6084/m9.figshare.16586228.v7"
AVONET_MD5 = "1445afdcfb6df784010c2ca034544bc8"
AVONET_XLSX = EXT / "avonet" / "AVONET_Supplementary_dataset_1.xlsx"
AVONET_CSV = EXT / "AVONET2_eBird.csv"

EBIRD_URL = "https://api.ebird.org/v2/ref/taxonomy/ebird?fmt=csv&version={}"
EBIRD_VERSIONS = [2021, 2026]  # 2021 is AVONET's taxonomy; 2026 is the current one used

# eCFR text as of the date the limits were checked.
ECFR_DATE = "2026-11-17"
ECFR_SECTIONS = ["25.571", "25.631", "25.775", "33.76", "23.2320", "29.631"]
ECFR_URL = "https://www.ecfr.gov/api/versioner/v1/full/{date}/title-14.xml?part={part}&section={section}"

OURAIRPORTS_URL = "https://davidmegginson.github.io/ourairports-data/airports.csv"
OURAIRPORTS_CSV = EXT / "ourairports" / "airports.csv"

ATADS_HTML = EXT / "opsnet" / "atads_airport_ops_2009_2025.html"
ATADS_STEPS = f"""\
ATADS has no direct download link, so save it from a browser:
  1. Open https://aspm.faa.gov/opsnet/sys/Airport.asp
  2. Choose Standard Report, all facilities, calendar years 2009-2025,
     grouped by Airport and Date.
  3. Choose MS Excel output and run the report. The file it gives is really an
     HTML table: save it as
     {ATADS_HTML.relative_to(ROOT)}"""


def fetch(url: str, dst: Path) -> None:
    """Download url to dst through a temporary file, so a failed download leaves nothing behind."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".part")
    print(f"  downloading {url}")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp, open(tmp, "wb") as out:
            shutil.copyfileobj(resp, out)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    tmp.replace(dst)
    print(f"  saved {dst.relative_to(ROOT)} ({dst.stat().st_size / 1e6:.1f} MB)")


def md5(path: Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def skip(path: Path, force: bool) -> bool:
    if path.exists() and not force:
        print(f"  {path.relative_to(ROOT)} already exists, skipping")
        return True
    return False


# ---------------------------------------------------------------- sources


def faa(force: bool) -> None:
    if skip(FAA_XLSX, force):
        return
    zip_path = DATA / "database_excel.zip"
    fetch(FAA_ZIP, zip_path)
    with zipfile.ZipFile(zip_path) as z:
        print(f"  extracting {', '.join(z.namelist())}")
        z.extractall(DATA)
    zip_path.unlink()
    if not FAA_XLSX.exists():
        raise RuntimeError(f"the FAA zip did not contain {FAA_XLSX.name}")


def avonet(force: bool) -> None:
    if not skip(AVONET_XLSX, force):
        fetch(AVONET_URL, AVONET_XLSX)
        got = md5(AVONET_XLSX)
        if got != AVONET_MD5:
            AVONET_XLSX.unlink()
            raise RuntimeError(
                f"AVONET checksum {got} does not match figshare's {AVONET_MD5}. "
                "figshare sometimes answers scripts with a 'verify you are human' page "
                f"instead of the file. Download it in a browser from {AVONET_PAGE} "
                f"and save it as {AVONET_XLSX.relative_to(ROOT)}, then run this again."
            )
        print("  checksum matches figshare")
    if skip(AVONET_CSV, force):
        return
    # The CSV is the AVONET2_eBird sheet exported with pandas (this reproduces the
    # project's copy byte for byte).
    df = pd.read_excel(AVONET_XLSX, sheet_name="AVONET2_eBird", engine="openpyxl")
    df.to_csv(AVONET_CSV, index=False)
    print(f"  saved {AVONET_CSV.relative_to(ROOT)} ({len(df):,} species)")


def ebird(force: bool) -> None:
    for version in EBIRD_VERSIONS:
        dst = EXT / f"ebird_taxonomy_{version}.csv"
        if not skip(dst, force):
            fetch(EBIRD_URL.format(version), dst)


def ecfr_text(xml: str) -> str:
    """Section XML -> one paragraph of plain text wrapped at 100 characters."""
    text = re.sub(r"<[^>]+>", " ", xml)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return textwrap.fill(text, width=100, break_on_hyphens=False) + "\n"


def ecfr(force: bool) -> None:
    for section in ECFR_SECTIONS:
        dst = EXT / "ecfr" / f"14CFR_{section}.txt"
        if skip(dst, force):
            continue
        xml_path = dst.with_suffix(".xml")
        url = ECFR_URL.format(date=ECFR_DATE, part=section.split(".")[0], section=section)
        fetch(url, xml_path)
        dst.write_text(ecfr_text(xml_path.read_text(encoding="utf-8")), encoding="utf-8")
        xml_path.unlink()
        print(f"  converted to {dst.relative_to(ROOT)}")


def ourairports(force: bool) -> None:
    if not skip(OURAIRPORTS_CSV, force):
        fetch(OURAIRPORTS_URL, OURAIRPORTS_CSV)


def atads(force: bool) -> None:
    if ATADS_HTML.exists():
        print(f"  {ATADS_HTML.relative_to(ROOT)} already exists")
        return
    raise RuntimeError(ATADS_STEPS)


SOURCES = {
    "FAA wildlife strike database": faa,
    "AVONET": avonet,
    "eBird/Clements taxonomy": ebird,
    "eCFR (14 CFR bird-strike rules)": ecfr,
    "OurAirports": ourairports,
    "FAA ATADS airport operations": atads,
}


# ---------------------------------------------------------------- build


BUILD = [
    ["scripts/convert_to_parquet.py", "data/Public.xlsx", "data/strikes.parquet"],
    ["scripts/verify_parquet.py", "data/Public.xlsx", "data/strikes.parquet"],
    ["scripts/datacleaning.py"],
    ["--with", "lxml", "scripts/build_airport_ops.py",
     str(ATADS_HTML.relative_to(ROOT)), str(OURAIRPORTS_CSV.relative_to(ROOT))],
]  # fmt: skip


def build() -> bool:
    for step in BUILD:
        if step[0] == "--with":
            cmd = ["uv", "run", "--with", step[1], "python", "-I", *step[2:]]
        else:
            cmd = ["uv", "run", "python", "-I", *step]
        print(f"\n$ {' '.join(cmd)}")
        if subprocess.run(cmd, cwd=ROOT).returncode != 0:
            print(f"build step failed: {' '.join(step)}")
            return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--force", action="store_true", help="download files again even if they exist")
    parser.add_argument("--build", action="store_true", help="rebuild the processed files afterwards")
    args = parser.parse_args()

    failed = []
    for name, step in SOURCES.items():
        print(f"\n== {name}")
        try:
            step(args.force)
        except Exception as e:  # report and carry on with the other sources
            print(f"  FAILED: {e}")
            failed.append(name)

    print("\n== Summary")
    for name in SOURCES:
        print(f"  {'FAILED' if name in failed else 'ok    '}  {name}")
    if failed:
        print("\nFix the failures above and run this again (existing files are skipped).")
        return 1

    if args.build and not build():
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
