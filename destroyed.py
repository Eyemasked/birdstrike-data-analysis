"""Strikes that destroyed the aircraft (FAA damage level "D").

Prints every destroyed-aircraft strike plus summary tables, and saves
charts to figures/.
Run with: uv run destroyed.py
"""

import matplotlib.pyplot as plt
import pandas as pd

from eda import BLUE, FIG_DIR, hbar, load, save, section

DESTROYED = "D"
COLUMNS = [
    "INCIDENT_DATE",
    "AIRPORT",
    "STATE",
    "AIRCRAFT",
    "OPERATOR",
    "PHASE_OF_FLIGHT",
    "HEIGHT",
    "SPECIES",
    "NR_INJURIES",
    "NR_FATALITIES",
]


def overview(df: pd.DataFrame, destroyed: pd.DataFrame) -> None:
    section("Destroyed aircraft overview")
    known = df.DAMAGE_LEVEL.notna().sum()
    print(f"Strikes that destroyed the aircraft: {len(destroyed):,}")
    print(
        f"Share of strikes with a known damage level: {len(destroyed) / known * 100:.3f}%"
    )
    print(f"Years: {destroyed.INCIDENT_YEAR.min()}–{destroyed.INCIDENT_YEAR.max()}")
    print(
        f"Injuries: {destroyed.NR_INJURIES.sum():,}   Fatalities: {destroyed.NR_FATALITIES.sum():,}"
    )
    cost = destroyed.COST_REPAIRS_INFL_ADJ.dropna()
    print(
        f"Inflation-adjusted repair cost reported for {len(cost):,} of them, total ${cost.sum():,.0f}"
    )


def listing(destroyed: pd.DataFrame) -> None:
    section("Every destroyed-aircraft strike")
    table = destroyed.sort_values("INCIDENT_DATE")[COLUMNS].copy()
    table["INCIDENT_DATE"] = table.INCIDENT_DATE.dt.date
    table["AIRPORT"] = table.AIRPORT.str.slice(0, 30)
    print(table.to_string(index=False))


def breakdowns(destroyed: pd.DataFrame) -> None:
    for column, title in [
        ("SPECIES", "Species"),
        ("SIZE", "Animal size"),
        ("AC_CLASS", "Aircraft class (A = airplane, B = helicopter)"),
        ("OPERATOR", "Operator"),
        ("PHASE_OF_FLIGHT", "Phase of flight"),
        ("TIME_OF_DAY", "Time of day"),
    ]:
        section(title)
        print(destroyed[column].value_counts(dropna=False).head(15).to_string())

    hbar(
        destroyed.SPECIES.value_counts().head(15),
        "Species involved in strikes that destroyed the aircraft",
        "Reports",
        "destroyed_species.png",
    )
    hbar(
        destroyed.PHASE_OF_FLIGHT.value_counts(),
        "Phase of flight when the aircraft was destroyed",
        "Reports",
        "destroyed_phase_of_flight.png",
    )


def by_year(destroyed: pd.DataFrame) -> None:
    section("Destroyed aircraft by year")
    years = destroyed.INCIDENT_YEAR.value_counts().sort_index()
    print(years.to_string())

    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(years.index, years.to_numpy(), color=BLUE, width=0.7)
    ax.grid(axis="x", visible=False)
    ax.set_title("Strikes that destroyed the aircraft, by year")
    ax.set_ylabel("Reports")
    save(fig, "destroyed_by_year.png")


def main() -> None:
    FIG_DIR.mkdir(exist_ok=True)
    pd.set_option("display.width", 200)
    df = load()
    destroyed = df.loc[df.DAMAGE_LEVEL == DESTROYED]
    overview(df, destroyed)
    listing(destroyed)
    breakdowns(destroyed)
    by_year(destroyed)


if __name__ == "__main__":
    main()
