"""Strikes with substantial damage or that destroyed the aircraft
(FAA damage levels "S" and "D").

Prints summary tables and saves charts to figures/, stacking substantial
and destroyed in each bar.
Run with: uv run severe.py
"""

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import StrMethodFormatter

from eda import BLUE_RAMP, DAMAGE_LABELS, FIG_DIR, load, save, section

SEVERE = ["S", "D"]
# Dimmer blue for substantial, brightest for destroyed (most severe).
COLORS = {"S": BLUE_RAMP[1], "D": BLUE_RAMP[4]}
TOP_N = 20


def counts(severe: pd.DataFrame, column: str) -> pd.DataFrame:
    """Rows = values of `column`, columns = S and D, sorted by total."""
    table = (
        severe.assign(**{column: severe[column].astype("string").fillna("Unknown")})
        .groupby([column, "DAMAGE_LEVEL"])
        .size()
        .unstack(fill_value=0)
        .reindex(SEVERE, axis=1, fill_value=0)
    )
    return table.loc[table.sum(axis=1).sort_values(ascending=False).index]


def stacked_hbar(table: pd.DataFrame, title: str, xlabel: str, name: str) -> None:
    """Horizontal stacked bars (substantial + destroyed), largest at top."""
    table = table.iloc[::-1]
    labels = table.index.astype(str)
    fig, ax = plt.subplots(figsize=(8, 0.32 * len(table) + 1.2))
    left = None
    for level in SEVERE:
        ax.barh(
            labels,
            table[level].to_numpy(),
            left=left,
            color=COLORS[level],
            height=0.7,
            label=DAMAGE_LABELS[level],
        )
        left = (
            table[level].to_numpy() if left is None else left + table[level].to_numpy()
        )
    ax.grid(axis="y", visible=False)
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.legend(frameon=False, labelcolor="linecolor", loc="lower right")
    save(fig, name)


def overview(df: pd.DataFrame, severe: pd.DataFrame) -> None:
    section("Substantial damage / destroyed overview")
    known = df.DAMAGE_LEVEL.notna().sum()
    for level in SEVERE:
        n = (severe.DAMAGE_LEVEL == level).sum()
        print(f"{DAMAGE_LABELS[level]}: {n:,} ({n / known * 100:.2f}% of known)")
    print(
        f"Combined: {len(severe):,} ({len(severe) / known * 100:.2f}% of strikes with a known damage level)"
    )
    print(f"Years: {severe.INCIDENT_YEAR.min()}–{severe.INCIDENT_YEAR.max()}")
    print(
        f"Injuries: {severe.NR_INJURIES.sum():,}   Fatalities: {severe.NR_FATALITIES.sum():,}"
    )
    cost = severe.COST_REPAIRS_INFL_ADJ.dropna()
    print(
        f"Inflation-adjusted repair cost reported for {len(cost):,} of them, total ${cost.sum():,.0f}"
    )


def breakdowns(severe: pd.DataFrame) -> None:
    for column, title in [
        ("SPECIES", f"Species (top {TOP_N})"),
        ("SIZE", "Animal size"),
        ("AC_CLASS", "Aircraft class (A = airplane, B = helicopter)"),
        ("OPERATOR", f"Operator (top {TOP_N})"),
        ("PHASE_OF_FLIGHT", "Phase of flight"),
        ("TIME_OF_DAY", "Time of day"),
    ]:
        section(title)
        table = counts(severe, column).head(TOP_N)
        table["Total"] = table.sum(axis=1)
        print(table.rename(columns=DAMAGE_LABELS).to_string())

    stacked_hbar(
        counts(severe, "SPECIES").head(TOP_N),
        f"Top {TOP_N} species in strikes with substantial damage or destroyed aircraft",
        "Reports",
        "severe_species.png",
    )
    stacked_hbar(
        counts(severe, "PHASE_OF_FLIGHT"),
        "Phase of flight for substantial damage or destroyed aircraft",
        "Reports",
        "severe_phase_of_flight.png",
    )


def by_year(severe: pd.DataFrame) -> None:
    section("Substantial damage / destroyed by year")
    years = counts(severe, "INCIDENT_YEAR").sort_index()
    years.index = years.index.astype(int)
    print(years.rename(columns=DAMAGE_LABELS).to_string())

    fig, ax = plt.subplots(figsize=(9, 4))
    bottom = None
    for level in SEVERE:
        ax.bar(
            years.index,
            years[level].to_numpy(),
            bottom=bottom,
            color=COLORS[level],
            width=0.7,
            label=DAMAGE_LABELS[level],
        )
        bottom = (
            years[level].to_numpy()
            if bottom is None
            else bottom + years[level].to_numpy()
        )
    ax.grid(axis="x", visible=False)
    ax.set_title("Strikes with substantial damage or destroyed aircraft, by year")
    ax.set_ylabel("Reports")
    ax.legend(frameon=False, labelcolor="linecolor", loc="upper left")
    save(fig, "severe_by_year.png")


def main() -> None:
    FIG_DIR.mkdir(exist_ok=True)
    pd.set_option("display.width", 200)
    df = load()
    severe = df.loc[df.DAMAGE_LEVEL.isin(SEVERE)]
    overview(df, severe)
    breakdowns(severe)
    by_year(severe)


if __name__ == "__main__":
    main()
