"""Mourning dove strikes: top airports, damage, and seasonality.

Prints summary tables to stdout and saves charts to figures/.
Run with: uv run morningdove.py
"""

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import StrMethodFormatter

from eda import (
    BLUE,
    BLUE_RAMP,
    DAMAGE_LABELS,
    FIG_DIR,
    TEXT,
    TEXT_MUTED,
    hbar,
    load,
    save,
    section,
)

SPECIES = "Mourning dove"
DAMAGED = ["M?", "M", "S", "D"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]  # fmt: skip


def overview(df: pd.DataFrame, doves: pd.DataFrame) -> None:
    section("Mourning dove overview")
    print(f"Mourning dove strikes: {len(doves):,} ({len(doves) / len(df) * 100:.1f}% of all reports)")
    identified = df.loc[~df.SPECIES.str.startswith("Unknown")]
    rank = identified.SPECIES.value_counts().index.get_loc(SPECIES) + 1
    print(f"Rank among identified species: #{rank}")
    print(f"Years: {doves.INCIDENT_YEAR.min()}–{doves.INCIDENT_YEAR.max()}")


def top_airports(df: pd.DataFrame, doves: pd.DataFrame) -> None:
    section("Mourning doves at the top 20 airports (by total strikes)")
    named = df.loc[df.AIRPORT_ID != "ZZZZ"]
    top20 = named.AIRPORT.value_counts().head(20)
    at_top = doves.loc[doves.AIRPORT.isin(top20.index)]
    damaged = at_top.DAMAGE_LEVEL.isin(DAMAGED)

    table = pd.DataFrame(
        {
            "all_strikes": top20,
            "dove_strikes": at_top.AIRPORT.value_counts().reindex(top20.index, fill_value=0),
            "dove_damaged": at_top.loc[damaged, "AIRPORT"].value_counts().reindex(top20.index, fill_value=0),
        }
    )
    table["dove_share_%"] = (table.dove_strikes / table.all_strikes * 100).round(1)
    table = table.sort_values("dove_strikes", ascending=False)
    print(table.to_string())
    print(
        f"\nTotal: {len(at_top):,} mourning dove strikes at the top 20 airports "
        f"({len(at_top) / len(doves) * 100:.1f}% of all mourning dove strikes), "
        f"{damaged.sum()} with damage"
    )

    hbar(
        table.dove_strikes,
        "Mourning dove strikes at the 20 busiest-strike airports",
        "Reports",
        "dove_top_airports.png",
    )

    print("\nAirports with the most mourning dove strikes overall:")
    print(doves.loc[doves.AIRPORT_ID != "ZZZZ", "AIRPORT"].value_counts().head(10).to_string())


def damage(doves: pd.DataFrame) -> None:
    section("Mourning dove damage")
    known = doves.DAMAGE_LEVEL.notna()
    print(f"Damage level known for {known.mean() * 100:.0f}% of mourning dove reports")
    levels = (
        doves.DAMAGE_LEVEL.map(DAMAGE_LABELS)
        .value_counts()
        .reindex(DAMAGE_LABELS.values(), fill_value=0)
    )
    print(levels.to_string())
    rate = doves.loc[known, "DAMAGE_LEVEL"].isin(DAMAGED).mean() * 100
    print(f"\nDamage rate (where known): {rate:.1f}%")

    fig, ax = plt.subplots(figsize=(8, 3.5))
    ax.barh(levels.index[::-1], levels.values[::-1], color=BLUE_RAMP[::-1], height=0.7)
    ax.set_xscale("log")
    ax.grid(axis="y", visible=False)
    for y, v in enumerate(levels.values[::-1]):
        if v:
            ax.text(v * 1.1, y, f"{v:,}", va="center", color=TEXT, fontsize=9)
    ax.set_title("Mourning dove strikes by damage level")
    ax.set_xlabel("Reports (log scale)")
    save(fig, "dove_damage_level.png")

    effects = doves.EFFECT.dropna().str.split(", ").explode().value_counts()
    print("\nEffect on flight (reports can list several):")
    print(effects.to_string())

    cost = doves.COST_REPAIRS_INFL_ADJ.dropna()
    other = doves.COST_OTHER_INFL_ADJ.dropna()
    print(f"\nInflation-adjusted repair cost reported for {len(cost):,} strikes")
    print(cost.describe().apply(lambda v: f"{v:,.0f}").to_string())
    print(f"Total repairs: ${cost.sum():,.0f}   Other costs: ${other.sum():,.0f}")
    print(f"\nInjuries: {doves.NR_INJURIES.sum():,}   Fatalities: {doves.NR_FATALITIES.sum():,}")


def by_month(doves: pd.DataFrame) -> None:
    section("Mourning dove strikes by month")
    last_year = doves.INCIDENT_YEAR.max()
    recent = doves[(doves.INCIDENT_YEAR >= 2009) & (doves.INCIDENT_YEAR < last_year)]
    n_years = recent.INCIDENT_YEAR.nunique()
    monthly = recent.groupby("INCIDENT_MONTH").size().reindex(range(1, 13), fill_value=0)
    monthly.index = pd.Index(MONTHS, name="month")
    table = pd.DataFrame(
        {
            "total": monthly,
            "avg_per_year": (monthly / n_years).round(1),
            "share_%": (monthly / monthly.sum() * 100).round(1),
        }
    )
    print(f"{last_year} omitted (partial year); 2009–{last_year - 1}, {n_years} years")
    print(table.to_string())

    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(MONTHS, (monthly / n_years).to_numpy(), color=BLUE, width=0.7)
    ax.grid(axis="x", visible=False)
    ax.set_title(f"Average mourning dove strikes per month, 2009–{last_year - 1}")
    ax.set_ylabel("Reports per month")
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.text(
        0,
        -0.14,
        "Compare with all-species seasonality in strikes_by_month.png.",
        transform=ax.transAxes,
        color=TEXT_MUTED,
        fontsize=8,
    )
    save(fig, "dove_strikes_by_month.png")


def main() -> None:
    FIG_DIR.mkdir(exist_ok=True)
    pd.set_option("display.width", 120)
    df = load()
    doves = df.loc[df.SPECIES == SPECIES]
    overview(df, doves)
    top_airports(df, doves)
    damage(doves)
    by_month(doves)


if __name__ == "__main__":
    main()
