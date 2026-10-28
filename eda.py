"""Basic exploratory data analysis of the FAA wildlife strike database.

Prints summary tables to stdout and saves charts to figures/.
Run with: uv run eda.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import StrMethodFormatter

ROOT = Path(__file__).parent
DATA_PATH = ROOT / "data" / "strikes.parquet"
FIG_DIR = ROOT / "figures"

# Dark theme: black surface, light ink, and a single-hue blue ramp
# (dim to bright) for magnitude, so the most severe level stands out.
SURFACE = "#000000"
TEXT = "#f2f2f0"
TEXT_MUTED = "#a8a7a3"
GRID = "#2a2a28"
BLUE = "#4a90e2"
BLUE_RAMP = ["#1a4a85", "#2a69b8", "#3d86de", "#6ea6ea", "#a9cbf3"]

# FAA damage codes, in order of severity.
DAMAGE_LABELS = {
    "N": "None",
    "M?": "Uncertain",
    "M": "Minor",
    "S": "Substantial",
    "D": "Destroyed",
}

plt.rcParams.update(
    {
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "axes.edgecolor": GRID,
        "axes.labelcolor": TEXT_MUTED,
        "axes.titlecolor": TEXT,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": TEXT_MUTED,
        "ytick.color": TEXT_MUTED,
        "font.size": 10,
        "savefig.dpi": 150,
        "savefig.bbox": "tight",
    }
)


def load() -> pd.DataFrame:
    df = pd.read_parquet(DATA_PATH)
    df["INCIDENT_DATE"] = pd.to_datetime(df["INCIDENT_DATE"])
    df["AC_CLASS"] = df["AC_CLASS"].str.strip()
    return df


def section(title: str) -> None:
    print(f"\n{'=' * 70}\n{title}\n{'=' * 70}")


def save(fig: Figure, name: str) -> None:
    path = FIG_DIR / name
    fig.savefig(path)
    plt.close(fig)
    print(f"  saved {path.relative_to(ROOT)}")


def hbar(series: pd.Series, title: str, xlabel: str, name: str) -> None:
    """Horizontal bar chart of a value_counts-style series, largest at top."""
    series = series.iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 0.32 * len(series) + 1.2))
    ax.barh(series.index.astype(str), series.to_numpy(), color=BLUE, height=0.7)
    ax.grid(axis="y", visible=False)
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    save(fig, name)


def overview(df: pd.DataFrame) -> None:
    section("Overview")
    print(f"Rows: {len(df):,}   Columns: {df.shape[1]}")
    print(
        f"Date range: {df.INCIDENT_DATE.min():%Y-%m-%d} to {df.INCIDENT_DATE.max():%Y-%m-%d}"
    )
    print(
        f"Airports: {df.AIRPORT_ID.nunique():,}   Operators: {df.OPID.nunique():,}   "
        f"Species: {df.SPECIES_ID.nunique():,}"
    )
    print(f"Duplicate INDEX_NR values: {df.INDEX_NR.duplicated().sum()}")


def missingness(df: pd.DataFrame) -> None:
    section("Missing values (columns with any missing, worst 25)")
    missing = df.isna().mean().sort_values(ascending=False)
    missing = missing.loc[missing > 0]
    print((missing.head(25) * 100).round(1).astype(str).add("%").to_string())

    top = missing.head(30) * 100
    hbar(
        top,
        "Share of reports missing each field (top 30)",
        "% missing",
        "missing_values.png",
    )


def over_time(df: pd.DataFrame) -> None:
    section("Strikes over time")
    yearly = df.groupby("INCIDENT_YEAR").size()
    print(yearly.to_string())

    last_year = yearly.index[-1]
    complete = yearly.drop(last_year)
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(complete.index, complete.to_numpy(), color=BLUE, linewidth=2)
    ax.plot(complete.index[-1], complete.to_numpy()[-1], "o", color=BLUE, markersize=6)
    ax.annotate(
        f"{complete.to_numpy()[-1]:,}",
        (complete.index[-1], complete.to_numpy()[-1]),
        textcoords="offset points",
        xytext=(-8, 8),
        ha="right",
        color=TEXT,
    )
    ax.set_title(f"Reported wildlife strikes per year, 1990–{last_year - 1}")
    ax.set_ylabel("Reports")
    ax.set_ylim(bottom=0)
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.text(
        0,
        -0.16,
        f"{last_year} omitted (partial year). Reporting is voluntary, "
        "so growth partly reflects reporting effort.",
        transform=ax.transAxes,
        color=TEXT_MUTED,
        fontsize=8,
    )
    save(fig, "strikes_per_year.png")

    # Seasonality, averaged over complete years since 2009 (when reporting stabilised).
    recent = df[(df.INCIDENT_YEAR >= 2009) & (df.INCIDENT_YEAR < last_year)]
    monthly = recent.groupby("INCIDENT_MONTH").size() / recent.INCIDENT_YEAR.nunique()
    print("\nAverage strikes per month (2009 onward):")
    print(monthly.round(0).astype(int).to_string())

    months = [
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "May",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Oct",
        "Nov",
        "Dec",
    ]
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(months, monthly.to_numpy(), color=BLUE, width=0.7)
    ax.grid(axis="x", visible=False)
    ax.set_title(f"Average strikes per month, 2009–{last_year - 1}")
    ax.set_ylabel("Reports per month")
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    save(fig, "strikes_by_month.png")


def categories(df: pd.DataFrame) -> None:
    section("Categorical breakdowns (share of reports where known)")
    for col in [
        "TIME_OF_DAY",
        "PHASE_OF_FLIGHT",
        "SKY",
        "SIZE",
        "NUM_STRUCK",
        "AC_CLASS",
        "WARNED",
        "EFFECT",
    ]:
        counts = df[col].value_counts()
        known = df[col].notna().mean() * 100
        print(f"\n{col} (known for {known:.0f}% of reports)")
        print((counts / counts.sum() * 100).round(1).head(10).to_string())

    hbar(
        df.PHASE_OF_FLIGHT.value_counts(),
        "Strikes by phase of flight",
        "Reports (where phase is known)",
        "phase_of_flight.png",
    )
    hbar(
        df.TIME_OF_DAY.value_counts(),
        "Strikes by time of day",
        "Reports (where time of day is known)",
        "time_of_day.png",
    )


def species(df: pd.DataFrame) -> None:
    section("Species")
    unknown = df.SPECIES.str.startswith("Unknown")
    print(f"Reports with an unidentified species: {unknown.mean() * 100:.1f}%")
    top = df.loc[~unknown, "SPECIES"].value_counts().head(20)
    print("\nTop 20 identified species:")
    print(top.to_string())
    hbar(
        top,
        "Most frequently struck identified species (top 20)",
        "Reports",
        "top_species.png",
    )


def airports(df: pd.DataFrame) -> None:
    section("Airports and states")
    top = df.loc[df.AIRPORT_ID != "ZZZZ", "AIRPORT"].value_counts().head(20)
    print(
        f"Reports without a named airport (ZZZZ): {(df.AIRPORT_ID == 'ZZZZ').sum():,}"
    )
    print("\nTop 20 airports:")
    print(top.to_string())
    hbar(
        top,
        "Airports with the most reported strikes (top 20)",
        "Reports",
        "top_airports.png",
    )

    print("\nTop 15 states:")
    print(df.STATE.value_counts().head(15).to_string())


def damage(df: pd.DataFrame) -> None:
    section("Damage and cost")
    levels = (
        df.DAMAGE_LEVEL.map(DAMAGE_LABELS)
        .value_counts()
        .reindex(DAMAGE_LABELS.values())
    )
    print(
        f"Damage level known for {df.DAMAGE_LEVEL.notna().mean() * 100:.0f}% of reports"
    )
    print(levels.to_string())
    print(
        f"\nINDICATED_DAMAGE flag set: {df.INDICATED_DAMAGE.mean() * 100:.1f}% of reports"
    )

    fig, ax = plt.subplots(figsize=(8, 3.5))
    ax.barh(levels.index[::-1], levels.values[::-1], color=BLUE_RAMP[::-1], height=0.7)
    ax.set_xscale("log")
    ax.grid(axis="y", visible=False)
    for y, v in enumerate(levels.values[::-1]):
        ax.text(v * 1.1, y, f"{v:,}", va="center", color=TEXT, fontsize=9)
    ax.set_title("Strikes by damage level")
    ax.set_xlabel("Reports (log scale)")
    save(fig, "damage_level.png")

    # Damage rate by bird size: bigger birds should do more damage.
    damaged = df.DAMAGE_LEVEL.isin(["M", "M?", "S", "D"])
    rate = (
        damaged[df.DAMAGE_LEVEL.notna()]
        .groupby(df.SIZE)
        .mean()
        .reindex(["Small", "Medium", "Large"])
        * 100
    )
    print("\nDamage rate by bird size (% of reports with a known damage level):")
    print(rate.round(1).to_string())

    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.bar(rate.index, rate.values, color=BLUE, width=0.6)
    ax.grid(axis="x", visible=False)
    for x, v in enumerate(rate.values):
        ax.text(x, v + 0.5, f"{v:.1f}%", ha="center", color=TEXT)
    ax.set_title("Share of strikes causing damage, by bird size")
    ax.set_ylabel("% damaged")
    save(fig, "damage_by_size.png")

    cost = df.COST_REPAIRS_INFL_ADJ.dropna()
    print(f"\nInflation-adjusted repair cost reported for {len(cost):,} strikes")
    print(cost.describe().apply(lambda v: f"{v:,.0f}").to_string())
    print(f"Total: ${cost.sum():,.0f}")

    print(
        f"\nInjuries: {df.NR_INJURIES.sum():,}   Fatalities: {df.NR_FATALITIES.sum():,}"
    )


def numeric(df: pd.DataFrame) -> None:
    section("Numeric fields")
    cols = ["HEIGHT", "SPEED", "DISTANCE", "AC_MASS", "NUM_ENGS"]
    print(df[cols].describe().round(1).to_string())

    height = df.HEIGHT.dropna()
    print(
        f"\nStrikes at 0 ft: {(height == 0).mean() * 100:.1f}%   "
        f"under 500 ft: {(height < 500).mean() * 100:.1f}%   "
        f"above 3,000 ft: {(height > 3000).mean() * 100:.1f}%"
    )

    fig, ax = plt.subplots(figsize=(9, 4))
    ax.hist(
        height[height <= 5000], bins=50, color=BLUE, edgecolor=SURFACE, linewidth=0.5
    )
    ax.grid(axis="x", visible=False)
    ax.set_title("Height above ground at time of strike (up to 5,000 ft)")
    ax.set_xlabel("Height (ft)")
    ax.set_ylabel("Reports")
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    save(fig, "height_distribution.png")


def main() -> None:
    FIG_DIR.mkdir(exist_ok=True)
    pd.set_option("display.width", 120)
    df = load()
    overview(df)
    missingness(df)
    over_time(df)
    categories(df)
    species(df)
    airports(df)
    damage(df)
    numeric(df)


if __name__ == "__main__":
    main()
