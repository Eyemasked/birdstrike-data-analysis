"""Part 3: which airports have more wildlife strikes than their traffic explains,
and do airport wildlife programs (fencing) keep deer off runways?

Rates use take-offs + landings from the FAA ATADS report
(data/reference/airport_ops.csv, built by scripts/build_airport_ops.py), so they
cover towered airports only. Airports are compared on DAMAGING strikes: total
strike counts mostly measure how hard an airport looks for carcasses, while
damage gets reported whoever finds it. Methods are kept plain: rates, ratios to
the national rate, and before/after comparisons.

Ground strikes: deer strikes are too few per airport (at most ~17 in 30 years)
to test fences airport by airport. Instead deer strikes are compared between
airports with scheduled airline service, which fall under 14 CFR Part 139
(wildlife hazard management, revised 2004; FAA deer-fencing CertAlert 04-16,
2004, now 16-03), and airports without it, which have no such requirement.

Prints tables, saves each as a CSV in findings/part3/, and saves charts to figures/.
Run with: uv run airport_rates.py
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import StrMethodFormatter
from statsmodels.stats.proportion import proportion_confint

from eda import BLUE, FIG_DIR, ROOT, TEXT, TEXT_MUTED, load, save, section

REF = ROOT / "data" / "reference"
TABLE_DIR = ROOT / "findings" / "part3"
OURAIRPORTS = ROOT / "data" / "external" / "ourairports" / "airports.csv"
START, END = 2009, 2025
RECENT = 2016  # rankings use 2016-2025
DAMAGING = ["M?", "M", "S", "D"]
SEVERE = ["S", "D"]
MIN_OPS = 500_000  # airports with fewer operations in the window are not ranked
MIN_DAMAGING = 10  # ...nor airports with fewer damaging strikes (too few to rank reliably)
TOP = 15
PER = 100_000  # damaging strikes per 100,000 operations
US = ["US", "PR", "VI", "GU", "AS", "MP"]
# Dark-mode categorical slots, validated on the black figure surface (same as Part 2).
CATEGORICAL = ["#3987e5", "#d95926", "#199e70", "#c98500", "#d55181"]
HIGHLIGHT = CATEGORICAL[1]


# ---------------------------------------------------------------- data


def save_table(t: pd.DataFrame, name: str, index: bool = False) -> None:
    path = TABLE_DIR / f"{name}.csv"
    t.to_csv(path, index=index, float_format="%.3f")
    print(f"  saved {path.relative_to(ROOT)}")


def load_strikes() -> pd.DataFrame:
    """All wildlife strikes with a damage level recorded, plus group flags."""
    df = load()
    df = df[df.DAMAGE_LEVEL.notna()]
    code = df.SPECIES_ID.fillna("")
    group = np.select(
        [code.str.match(r"^[A-Z]"), code.str.startswith("1C"), code.str.match(r"^[19]")],
        ["bird", "bat", "land mammal"],
        "other",
    )
    return df.assign(
        group=group,
        damaging=df.DAMAGE_LEVEL.isin(DAMAGING),
        severe=df.DAMAGE_LEVEL.isin(SEVERE),
        deer=code.str.startswith("1G"),
    )


def load_ops() -> pd.DataFrame:
    return pd.read_csv(REF / "airport_ops.csv")


def scheduled_service() -> pd.Series:
    """ICAO code -> True if the airport has scheduled airline service (OurAirports)."""
    ap = pd.read_csv(OURAIRPORTS, keep_default_na=False, na_values=[""], low_memory=False)
    ap = ap[ap.iso_country.isin(US)]
    ids = ap.icao_code.fillna(ap.gps_code).fillna(ap.ident)
    return pd.Series((ap.scheduled_service == "yes").to_numpy(), index=ids).groupby(level=0).max()


def airport_years(df: pd.DataFrame, ops: pd.DataFrame) -> pd.DataFrame:
    """One row per towered airport-year: operations plus strike counts."""
    counts = (
        df.groupby(["AIRPORT_ID", "INCIDENT_YEAR"])
        .agg(strikes=("damaging", "size"), damaging=("damaging", "sum"), severe=("severe", "sum"))
        .rename_axis(["airport_id", "year"])
    )
    out = ops.join(counts, on=["airport_id", "year"])
    for col in ["strikes", "damaging", "severe"]:
        out[col] = out[col].fillna(0).astype(int)
    return out


# ---------------------------------------------------------------- analysis


def coverage(df: pd.DataFrame, ops: pd.DataFrame) -> None:
    section(f"Coverage: strikes {START}–{END} at airports with FAA operations counts (towered)")
    d = df[df.INCIDENT_YEAR.between(START, END)]
    towered = set(zip(ops.airport_id, ops.year))
    where = np.where(
        d.AIRPORT_ID == "ZZZZ",
        "airport unknown",
        np.where([k in towered for k in zip(d.AIRPORT_ID, d.INCIDENT_YEAR)], "towered (rate available)", "untowered"),
    )
    t = d.groupby(where).agg(strikes=("damaging", "size"), damaging=("damaging", "sum"))
    t = t.assign(**{"pct_strikes": 100 * t.strikes / t.strikes.sum(), "pct_damaging": 100 * t.damaging / t.damaging.sum()})
    print(t.round(1))
    save_table(t.rename_axis("airport_type").reset_index(), "coverage")


def ranking(ay: pd.DataFrame) -> pd.DataFrame:
    """Damaging strikes per 100k operations, RECENT-END, and the ratio to the national rate."""
    r = (
        ay[ay.year.between(RECENT, END)]
        .groupby(["faa_id", "name", "state"], dropna=False)
        .agg(ops=("total_ops", "sum"), commercial_ops=("commercial_ops", "sum"),
             strikes=("strikes", "sum"), damaging=("damaging", "sum"))  # fmt: skip
        .reset_index()
    )
    r = r[r.ops >= MIN_OPS].copy()
    national = r.damaging.sum() / r.ops.sum()
    r["rate"] = PER * r.damaging / r.ops
    r["ratio"] = r.rate / (PER * national)
    r["strike_rate_10k"] = 1e4 * r.strikes / r.ops
    r["commercial_share"] = 100 * r.commercial_ops / r.ops
    r["ranked"] = r.damaging >= MIN_DAMAGING
    r.attrs["national"] = national
    return r.sort_values("rate", ascending=False)


def print_ranking(r: pd.DataFrame) -> None:
    national = r.attrs["national"]
    ranked = r[r.ranked]
    section(f"Damaging strikes per 100,000 operations, {RECENT}–{END} "
            f"(towered airports, ≥{MIN_OPS:,} operations and ≥{MIN_DAMAGING} damaging strikes)")  # fmt: skip
    print(f"{len(r)} airports with ≥{MIN_OPS:,} operations; national rate {PER * national:.2f} per 100k operations. "
          f"{len(ranked)} have enough damaging strikes to rank.")  # fmt: skip
    cols = ["faa_id", "name", "state", "ops", "commercial_share", "damaging", "rate", "ratio", "strike_rate_10k"]
    show = ranked[cols].head(20).copy()
    show["ops"] = (show.ops / 1e6).round(2)
    show = show.rename(columns={"ops": "ops (M)", "commercial_share": "% airline+taxi", "ratio": "× national",
                                "strike_rate_10k": "all strikes /10k ops"})  # fmt: skip
    print(show.round(2).to_string(index=False))
    show.insert(0, "rank", range(1, len(show) + 1))
    md = show.apply(lambda c: c.map("{:.2f}".format) if c.dtype.kind == "f" else c.astype(str))
    md["name"] = md.name.str.replace("|", "\\|")
    rows = ["| " + " | ".join(md.columns) + " |", "|" + "|".join("---" if c in ("faa_id", "name", "state") else "--:" for c in md.columns) + "|"]
    rows += ["| " + " | ".join(r) + " |" for r in md.itertuples(index=False)]
    txt = TABLE_DIR / "airport_top20.md"
    txt.write_text(
        f"# Top 20 towered airports by damaging-strike rate, {RECENT}–{END}\n\n"
        f"Damaging wildlife strikes (damage level `M?`, `M`, `S` or `D`) per 100,000 take-offs and landings. "
        f"Ranked: airports with ≥{MIN_OPS:,} operations and ≥{MIN_DAMAGING} damaging strikes ({len(ranked)} airports). "
        f"National rate: {PER * national:.2f} per 100k operations. Made by `airport_rates.py`; "
        "all 107 airports are in `airport_ranking.csv`.\n\n"
        + "\n".join(rows) + "\n"
    )
    print(f"  saved {txt.relative_to(ROOT)}")
    out = ranked[cols].rename(columns={"ops": "total_ops", "commercial_share": "pct_airline_taxi_ops",
                                       "damaging": "damaging_strikes", "rate": "damaging_per_100k_ops",
                                       "ratio": "times_national_rate", "strike_rate_10k": "all_strikes_per_10k_ops"})  # fmt: skip
    out.insert(0, "rank", range(1, len(out) + 1))
    save_table(out, "airport_ranking")
    for k in [2, 3]:
        n = (ranked.ratio >= k).sum()
        print(f"{n} airports have at least {k}× the national rate.")

    # Does the all-strikes ranking agree with the damaging ranking? If it does,
    # high-damage airports really do see more wildlife, not just report more.
    rho = ranked[["rate", "strike_rate_10k"]].corr(method="spearman").iloc[0, 1]
    print(f"Rank correlation, damaging rate vs. all-strikes rate: {rho:.2f}")


def top_airports_chart(r: pd.DataFrame) -> None:
    national = PER * r.attrs["national"]
    top = r[r.ranked].head(TOP).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5.5))
    colors = [HIGHLIGHT if x >= 3 else BLUE for x in top.ratio]
    ax.barh(top.faa_id + "  " + top.state.fillna(""), top.rate, color=colors, height=0.7)
    for i, row in enumerate(top.itertuples()):
        ax.text(row.rate, i, f"  {row.ratio:.1f}×  ({row.damaging})", va="center", color=TEXT_MUTED, fontsize=9)
    ax.axvline(national, color=TEXT_MUTED, lw=1, ls="--")
    ax.text(national, len(top) - 0.4, f" national {national:.2f}", color=TEXT_MUTED, fontsize=9, va="bottom")
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, top.rate.max() * 1.25)
    ax.set_xlabel("Damaging strikes per 100,000 take-offs and landings")
    ax.set_title(f"Towered airports with the highest damaging-strike rates, {RECENT}–{END}")
    ax.text(0.99, 0.02, "Label: × national rate (damaging strikes)\nOrange: 3× national or more",
            transform=ax.transAxes, ha="right", va="bottom", color=TEXT_MUTED, fontsize=9)  # fmt: skip
    save(fig, "airport_top_rates.png")


def top_airport_species(df: pd.DataFrame, r: pd.DataFrame) -> None:
    section("What drives the highest-rate airports: top species in damaging strikes")
    ids = r[r.ranked].head(12)
    lookup = load_ops().drop_duplicates("faa_id").set_index("faa_id").airport_id
    d = df[df.INCIDENT_YEAR.between(RECENT, END) & df.damaging]
    rows = []
    for row in ids.itertuples():
        a = d[d.AIRPORT_ID == lookup[row.faa_id]]
        top = a.SPECIES.value_counts().head(3)
        share = a.group.value_counts(normalize=True)
        rows.append({
            "airport": row.faa_id, "damaging": len(a), "× national": round(row.ratio, 1),
            "top species (damaging strikes)": "; ".join(f"{s} {n}" for s, n in top.items()),
            "% unknown bird": round(100 * a.SPECIES_ID.str.startswith("U").mean()),
            "% mammal": round(100 * share.get("land mammal", 0)),
        })  # fmt: skip
    t = pd.DataFrame(rows)
    print(t.to_string(index=False))
    save_table(t.rename(columns={"damaging": "damaging_strikes", "× national": "times_national_rate",
                                 "top species (damaging strikes)": "top_species",
                                 "% unknown bird": "pct_unknown_bird", "% mammal": "pct_mammal"}),
               "top_airport_species")  # fmt: skip


def national_trend(ay: pd.DataFrame) -> None:
    section("National trend at towered airports (same airports' operations each year)")
    t = ay.groupby("year")[["total_ops", "strikes", "damaging", "severe"]].sum()
    t["strikes per 10k ops"] = 1e4 * t.strikes / t.total_ops
    t["damaging per 100k ops"] = PER * t.damaging / t.total_ops
    print(t.round(2).to_string())
    save_table(t.rename(columns={"strikes per 10k ops": "strikes_per_10k_ops", "damaging per 100k ops": "damaging_per_100k_ops"}),
               "national_trend", index=True)  # fmt: skip
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, col, title in [
        (axes[0], "strikes per 10k ops", "All reported strikes per 10,000 operations"),
        (axes[1], "damaging per 100k ops", "Damaging strikes per 100,000 operations"),
    ]:
        ax.plot(t.index, t[col], color=BLUE, lw=2, marker="o", ms=4)
        ax.set_ylim(0, t[col].max() * 1.15)
        ax.set_title(title, fontsize=11)
    axes[0].text(0.02, 0.04, "Reporting effort grows", transform=axes[0].transAxes, color=TEXT_MUTED, fontsize=9)
    fig.suptitle(f"Towered US airports, {START}–{END}", color=TEXT, x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    save(fig, "airport_rate_trend.png")


def airport_change(ay: pd.DataFrame) -> None:
    section(f"Change in damaging rate, {START}–2015 vs. {RECENT}–{END} "
            f"(≥{MIN_OPS:,} ops in each period, ≥{MIN_DAMAGING} damaging strikes in one)")  # fmt: skip
    p = ay.assign(period=np.where(ay.year < RECENT, "early", "late"))
    g = p.groupby(["faa_id", "period"])[["total_ops", "damaging"]].sum().unstack()
    g = g[(g.total_ops >= MIN_OPS).all(axis=1) & (g.damaging.max(axis=1) >= MIN_DAMAGING)]
    early = PER * g.damaging.early / g.total_ops.early
    late = PER * g.damaging.late / g.total_ops.late
    ch = pd.DataFrame({"early": early, "late": late, "change": late - early, "damaging early": g.damaging.early, "damaging late": g.damaging.late})
    print(f"{len(ch)} airports; median change {ch.change.median():+.2f} per 100k ops; "
          f"{(ch.change < 0).mean():.0%} improved")  # fmt: skip
    print("\nLargest increases:")
    print(ch.nlargest(8, "change").round(2).to_string())
    print("\nLargest decreases:")
    print(ch.nsmallest(8, "change").round(2).to_string())
    names = ay.drop_duplicates("faa_id").set_index("faa_id")[["name", "state"]]
    out = names.join(ch, how="inner").sort_values("change", ascending=False)
    out = out.rename(columns={"early": "rate_2009_2015", "late": "rate_2016_2025", "change": "change_per_100k_ops",
                              "damaging early": "damaging_2009_2015", "damaging late": "damaging_2016_2025"})  # fmt: skip
    out[["damaging_2009_2015", "damaging_2016_2025"]] = out[["damaging_2009_2015", "damaging_2016_2025"]].astype(int)
    save_table(out.rename_axis("faa_id").reset_index(), "airport_change")


# ---------------------------------------------------------------- ground strikes


def ground_species(df: pd.DataFrame) -> None:
    section(f"Land mammals struck {START}–{END}: how often each species causes damage")
    m = df[(df.group == "land mammal") & df.INCIDENT_YEAR.between(START, END)]
    t = m.groupby("SPECIES").agg(strikes=("damaging", "size"), damaging=("damaging", "sum"), severe=("severe", "sum"))
    t = t[t.strikes >= 20].sort_values("damaging", ascending=False)
    t["% damaging"] = (100 * t.damaging / t.strikes).round(1)
    print(t.head(15).to_string())
    save_table(t.rename(columns={"% damaging": "pct_damaging"}), "land_mammal_species", index=True)
    total = m.damaging.sum()
    deer = m[m.deer].damaging.sum()
    print(f"\nDeer cause {deer} of {total} damaging land-mammal strikes ({deer / total:.0%}).")
    print("\nWhen deer are struck (phase of flight × time of day, top rows):")
    print(m[m.deer].groupby(["PHASE_OF_FLIGHT", "TIME_OF_DAY"]).size().sort_values(ascending=False).head(6).to_string())

    top = t.head(10)["damaging"]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    top = top.iloc[::-1]
    colors = [HIGHLIGHT if "deer" in s.lower() else BLUE for s in top.index]
    ax.barh(top.index, top.to_numpy(), color=colors, height=0.7)
    for i, (s, v) in enumerate(top.items()):
        ax.text(v, i, f"  {v}  ({t.loc[s, '% damaging']:.0f}% of strikes)", va="center", color=TEXT_MUTED, fontsize=9)
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, top.max() * 1.45)
    ax.set_xlabel("Damaging strikes")
    ax.set_title(f"Damaging land-mammal strikes by species, {START}–{END}")
    save(fig, "ground_species.png")


def deer_by_airport_type(df: pd.DataFrame, sched: pd.Series) -> None:
    section("Deer strikes at airports with vs. without scheduled airline service (Part 139), 1995–2025")
    d = df[df.INCIDENT_YEAR.between(1995, END) & (df.AIRPORT_ID != "ZZZZ")].copy()
    d["kind"] = d.AIRPORT_ID.map(sched).map({True: "Scheduled airline service", False: "No scheduled service"})
    d = d[d.kind.notna()]
    d["period"] = (d.INCIDENT_YEAR // 5) * 5
    g = d.groupby(["period", "kind"]).agg(deer=("deer", "sum"), strikes=("deer", "size"), deer_damaging=("damaging", lambda s: (s & d.loc[s.index, "deer"]).sum()))
    g["deer per 10k strikes"] = 1e4 * g.deer / g.strikes
    table = g.unstack("kind")
    table.index = [f"{p}–{min(p + 4, END)}" for p in table.index]
    print(table[["deer", "strikes", "deer per 10k strikes"]].round(1).to_string())
    print("(2025 is a one-year period. Deer per 10k strikes adjusts for each airport group's reporting effort.)")
    tidy = g[["deer", "strikes", "deer per 10k strikes"]].reset_index()
    tidy["period"] = [f"{p}–{min(p + 4, END)}" for p in tidy.period]
    save_table(tidy.rename(columns={"kind": "airport_type", "deer": "deer_strikes", "strikes": "all_strikes",
                                    "deer per 10k strikes": "deer_per_10k_strikes"}), "deer_by_airport_type")  # fmt: skip

    # Towered airports only: deer per 10M operations, 2009-2025.
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))
    colors = {"Scheduled airline service": CATEGORICAL[0], "No scheduled service": CATEGORICAL[1]}
    full = table.loc[[i for i in table.index if not i.startswith("2025")]]
    xs = np.arange(len(full))
    for kind, color in colors.items():
        axes[0].plot(xs, full[("deer", kind)], color=color, lw=2, marker="o", ms=5, label=kind)
        rate = full[("deer per 10k strikes", kind)]
        axes[1].plot(xs, 100 * rate / rate.iloc[0], color=color, lw=2, marker="o", ms=5, label=kind)
        axes[1].annotate(f"{100 * rate.iloc[-1] / rate.iloc[0] - 100:+.0f}%", (xs[-1], 100 * rate.iloc[-1] / rate.iloc[0]),
                         xytext=(6, 0), textcoords="offset points", va="center", color=color, fontsize=9)  # fmt: skip
    titles = ["Deer strikes per 5 years", f"Deer per 10,000 reported strikes, % of {full.index[0]} level"]
    for ax, title in zip(axes, titles):
        ax.set_xticks(xs, full.index, rotation=0, fontsize=8)
        ax.set_ylim(0, None)
        ax.set_title(title, fontsize=11)
        ax.axvline(1.8, color=TEXT_MUTED, lw=1, ls=":")  # 2004
    axes[0].text(1.85, axes[0].get_ylim()[1] * 0.95, " 2004: Part 139 wildlife\n rule; deer-fence CertAlert", color=TEXT_MUTED, fontsize=8, va="top")
    axes[1].legend(frameon=False, labelcolor=TEXT, fontsize=9)
    fig.suptitle("Deer strikes fell at both kinds of airport, much further at airline airports", color=TEXT, x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    save(fig, "deer_by_airport_type.png")


def deer_rate_towered(df: pd.DataFrame, ops: pd.DataFrame, sched: pd.Series) -> None:
    section(f"Deer strikes per 10 million operations, towered airports {START}–{END}")
    o = ops.assign(kind=ops.airport_id.map(sched).fillna(False).map({True: "scheduled", False: "no scheduled"}))
    d = df[df.deer & df.INCIDENT_YEAR.between(START, END)]
    key = pd.MultiIndex.from_arrays([o.airport_id, o.year])
    towered = d[pd.MultiIndex.from_arrays([d.AIRPORT_ID, d.INCIDENT_YEAR]).isin(key)]
    kind = towered.AIRPORT_ID.map(o.drop_duplicates("airport_id").set_index("airport_id").kind)
    t = pd.DataFrame({"deer": towered.groupby(kind).size(), "ops": o.groupby("kind").total_ops.sum()})
    t["per 10M ops"] = 1e7 * t.deer / t.ops
    lo, hi = proportion_confint(t.deer, t.ops, method="wilson")
    t["95% CI"] = [f"{1e7 * a:.1f}–{1e7 * b:.1f}" for a, b in zip(lo, hi)]
    t["airports"] = o.groupby("kind").airport_id.nunique()
    print(t.round(1).to_string())
    t[["ci_low", "ci_high"]] = np.column_stack([1e7 * lo, 1e7 * hi])
    save_table(t.drop(columns="95% CI").rename(columns={"deer": "deer_strikes", "ops": "total_ops", "per 10M ops": "deer_per_10m_ops"})
               .rename_axis("airport_type").reset_index(), "deer_per_operations")  # fmt: skip


def main() -> None:
    FIG_DIR.mkdir(exist_ok=True)
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    df = load_strikes()
    ops = load_ops()
    sched = scheduled_service()
    ay = airport_years(df, ops)

    coverage(df, ops)
    r = ranking(ay)
    print_ranking(r)
    top_airports_chart(r)
    top_airport_species(df, r)
    national_trend(ay)
    airport_change(ay)
    ground_species(df)
    deer_by_airport_type(df, sched)
    deer_rate_towered(df, ops, sched)


if __name__ == "__main__":
    main()
