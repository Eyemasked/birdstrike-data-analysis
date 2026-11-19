"""Part 2: do the birds that damage aircraft weigh more than the parts were
certified to withstand, and is that getting more common?

Bird mass comes from data/reference/species_mass.csv (AVONET) and the limits
from data/reference/cert_limits.csv (14 CFR, checked in the eCFR). The main
analysis covers airplanes over 5,700 kg (AC_MASS 3-5), a stand-in for the
transport category that Part 25 applies to.

Outcomes, per part struck:
  damaged   the part's DAM_ flag. Coded consistently 2009-2025.
  serious   part damaged AND the flight was affected (aborted take-off,
            precautionary landing or engine shutdown). The standards require
            continued safe flight, not "no damage", so this is the main
            measure of a strike the part did not shrug off.
  S/D       part damaged AND FAA damage level substantial/destroyed. Only
            usable for 2009-2015: from 2016 the FAA graded most damaging
            strikes "M?" (uncertain) instead of M/S, so S/D collapses. Used
            as a robustness check on the graded years.

Prints tables and saves charts to figures/.
Run with: uv run mass_vs_cert.py
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter
from statsmodels.stats.proportion import proportion_confint

from eda import BLUE_RAMP, FIG_DIR, ROOT, TEXT, TEXT_MUTED, load, save, section

REF = ROOT / "data" / "reference"
START, END = 2009, 2025
GRADED_END = 2015  # last year the FAA graded most damage as M/S/D
SEVERE = ["S", "D"]
FLIGHT_EFFECTS = ["Aborted Take-off", "Precautionary Landing", "Engine Shutdown"]
TURBINE = ["B", "C", "D"]  # turbojet, turboprop, turbofan (TYPE_ENG codes)
MAIN_PARTS = ["airframe", "windshield", "tail", "engine"]
MIN_N = 30  # bins with fewer strikes are not plotted

# Bin edges sit on the 4-lb (1.81 kg) and 8-lb (3.63 kg) limits. The engine
# floor is 1.85 kg; no species in the mass table falls between 1.81 and 1.85.
BINS = [0, 0.1, 0.5, 1.0, 1.81, 3.63, np.inf]
BIN_LABELS = ["<0.1", "0.1–0.5", "0.5–1", "1–1.8", "1.8–3.6", ">3.6"]
# Dark-mode categorical slots, validated on the black figure surface.
CATEGORICAL = ["#3987e5", "#d95926", "#199e70", "#c98500", "#d55181"]
SERIOUS_LABEL = "Part damaged and flight affected"


# ---------------------------------------------------------------- data


def load_limits(aircraft: tuple[str, ...] = ("transport airplane", "turbine engine")) -> pd.DataFrame:
    limits = pd.read_csv(REF / "cert_limits.csv")
    return limits[limits.aircraft.isin(aircraft)].reset_index(drop=True)


def load_birds(start: int = START, end: int = END) -> pd.DataFrame:
    """Bird strikes (identified or not) with a damage level recorded (M? included)."""
    df = load()
    df = df[df.INCIDENT_YEAR.between(start, end)]
    df = df[df.SPECIES_ID.str.match(r"^[A-Z]", na=False)]  # letters = birds
    df = df[df.DAMAGE_LEVEL.notna()]
    return df.assign(
        unknown=df.SPECIES_ID.str.startswith("U"),
        damaged_any=df.DAMAGE_LEVEL != "N",
        severe=df.DAMAGE_LEVEL.isin(SEVERE),
        affected=df.EFFECT.fillna("").str.contains("|".join(FLIGHT_EFFECTS)),
    )


def transport(df: pd.DataFrame) -> pd.DataFrame:
    return df[(df.AC_CLASS == "A") & df.AC_MASS.between(3, 5)]


def attach_mass(df: pd.DataFrame, column: str = "mass_kg", overrides: dict[str, float] | None = None) -> pd.DataFrame:
    """Add mass_kg from the species table (`column` picks mean, min or max)."""
    table = pd.read_csv(REF / "species_mass.csv").set_index("species")[column]
    mass = df.SPECIES.astype(object).map(table).astype(float)
    for species, kg in (overrides or {}).items():
        mass = mass.mask(df.SPECIES == species, kg)
    return df.assign(mass_kg=mass)


def parts_long(df: pd.DataFrame, limits: pd.DataFrame) -> pd.DataFrame:
    """One row per (strike, certified part struck). A strike that hits the
    nose and a wing counts once for "airframe"."""
    frames = []
    keep = ["INDEX_NR", "INCIDENT_YEAR", "SPECIES", "SIZE", "NUM_STRUCK", "unknown", "severe", "affected", "mass_kg"]
    for lim in limits.itertuples():
        cols = lim.strike_columns.split(";")
        struck = df[[f"STR_{c}" for c in cols]].fillna(0).max(axis=1) == 1
        damaged = df[[f"DAM_{c}" for c in cols]].fillna(0).max(axis=1) == 1
        if lim.part == "engine":
            struck &= df.TYPE_ENG.fillna("").isin(TURBINE)
        sub = df.loc[struck, keep]
        frames.append(
            sub.assign(
                part=lim.part,
                limit_kg=lim.limit_kg,
                damaged=damaged[struck],
                serious=damaged[struck] & sub.affected,
                severe_part=damaged[struck] & sub.severe,
            )
        )
    parts = pd.concat(frames, ignore_index=True)
    parts["over"] = parts.mass_kg > parts.limit_kg
    parts["mass_bin"] = pd.cut(parts.mass_kg, BINS, labels=BIN_LABELS)
    return parts


def label_ends(ax: plt.Axes, x: float, values: list[float], labels: list[str], colors: list[str]) -> None:
    """Direct labels right of the line ends, nudged apart so they don't overlap,
    each joined to its line by a connector in the line's color."""
    lo, hi = ax.get_ylim()
    gap = (hi - lo) * 0.05
    placed: list[float] = []
    for i in np.argsort(values):
        y = max(values[i], placed[-1] + gap) if placed else values[i]
        placed.append(y)
        ax.plot([x, x + 0.6, x + 1.0], [values[i], y, y], color=colors[i], linewidth=1, clip_on=False)
        ax.text(x + 1.2, y, labels[i], color=TEXT, va="center", fontsize=8)


def rate_ci(k: pd.Series, n: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    lo, hi = proportion_confint(k.to_numpy(), n.clip(lower=1).to_numpy(), method="wilson")
    return np.asarray(lo), np.asarray(hi)


# ---------------------------------------------------------------- analysis


def damage_coding() -> None:
    section("Why S/D is not used as the main outcome: damage grading by year (transport airplanes, birds)")
    df = attach_mass(transport(load_birds()))
    table = pd.crosstab(df.INCIDENT_YEAR, df.DAMAGE_LEVEL).reindex(columns=["N", "M?", "M", "S", "D"], fill_value=0)
    parts = parts_long(df, load_limits())
    table["parts damaged"] = parts[parts.damaged].groupby("INCIDENT_YEAR").size()
    print(table.to_string())
    print(f"\nFrom 2016 most damaging strikes are graded M? rather than M/S, while part damage flags stay steady.")


def coverage(df: pd.DataFrame) -> None:
    section(f"Coverage: transport airplanes, bird strikes {START}–{END}")
    has_mass = df.mass_kg.notna()
    groups = pd.Series(
        np.select([df.unknown, has_mass], ["unidentified bird", "identified, mass known"], "identified, no mass"),
        index=df.index,
    )
    serious = df.damaged_any & df.affected
    table = pd.DataFrame(
        {
            "strikes": groups.value_counts(),
            "damaging": groups[df.damaged_any].value_counts(),
            "damaging + flight affected": groups[serious].value_counts(),
        }
    ).fillna(0).astype(int)
    for col in table.columns.copy():
        table[f"% {col}"] = (table[col] / table[col].sum() * 100).round(1)
    print(table.to_string())
    print(
        f"\nMass known for {has_mass[serious & ~df.unknown].mean():.1%} of damaging, flight-affecting strikes "
        "by identified birds. Unidentified birds are excluded from the main analysis (see robustness)."
    )

    section("Check: AVONET mass vs. the FAA's size class for the species (strikes, row %)")
    print("The FAA assigns SIZE from the species, so this checks the name matching, not the masses themselves.")
    known = df[has_mass & df.SIZE.notna()]
    bins = pd.cut(known.mass_kg, BINS, labels=BIN_LABELS)
    cross = pd.crosstab(bins, known.SIZE, normalize="index").reindex(columns=["Small", "Medium", "Large"])
    print((cross * 100).round(1).to_string())

    species = known.groupby("SPECIES", observed=True).agg(
        mass=("mass_kg", "first"), size=("SIZE", lambda s: s.mode().iloc[0]), n=("SIZE", "size")
    )
    fig, ax = plt.subplots(figsize=(7, 4.5))
    rng = np.random.default_rng(0)
    for x, size in enumerate(["Small", "Medium", "Large"]):
        sp = species[species["size"] == size]
        jitter = rng.uniform(-0.18, 0.18, len(sp))
        ax.scatter(x + jitter, sp.mass, s=np.clip(np.sqrt(sp.n) * 3, 10, 120), color=BLUE_RAMP[2],
                   edgecolor="#000000", linewidth=1, alpha=0.9)  # fmt: skip
    for kg, label in [(1.81, "4 lb"), (3.63, "8 lb")]:
        ax.axhline(kg, color=TEXT_MUTED, linestyle="--", linewidth=1)
        ax.text(2.45, kg, label, color=TEXT_MUTED, va="bottom", ha="right", fontsize=8)
    ax.set_yscale("log")
    ax.set_xticks(range(3), ["Small", "Medium", "Large"])
    ax.grid(axis="x", visible=False)
    ax.set_title("AVONET body mass by FAA size class")
    ax.set_xlabel("FAA size class for the species")
    ax.set_ylabel("Mean body mass, kg (log scale)")
    ax.text(0, -0.2, "One dot per species, sized by number of strikes. FAA size classes are assigned per species.",
            transform=ax.transAxes, color=TEXT_MUTED, fontsize=8)  # fmt: skip
    save(fig, "mass_size_check.png")


def damage_rate_by_part(parts: pd.DataFrame) -> None:
    section("Damage rate by bird mass and part (transport airplanes, identified birds)")
    known = parts.dropna(subset=["mass_kg"])
    g = known.groupby(["part", "mass_bin"], observed=False)
    table = g.agg(strikes=("damaged", "size"), damaged=("damaged", "sum"), serious=("serious", "sum"))
    table["damaged %"] = (table.damaged / table.strikes * 100).round(2)
    table["serious %"] = (table.serious / table.strikes * 100).round(2)
    lo, hi = rate_ci(table.serious, table.strikes)
    table["serious 95% CI"] = [f"{a * 100:.2f}–{b * 100:.2f}" for a, b in zip(lo, hi)]
    print(table.to_string())

    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5))
    x = np.arange(len(BIN_LABELS))
    width = 0.38
    for ax, part in zip(axes.flat, MAIN_PARTS):
        t = table.loc[part]
        ok = (t.strikes >= MIN_N).to_numpy()
        for offset, col, color, label in [
            (-width / 2, "damaged", BLUE_RAMP[1], "Part damaged"),
            (width / 2, "serious", BLUE_RAMP[4], SERIOUS_LABEL),
        ]:
            rate = np.where(ok, t[col] / t.strikes.clip(lower=1), np.nan)
            lo, hi = rate_ci(t[col], t.strikes)
            err = np.vstack([rate - np.where(ok, lo, np.nan), np.where(ok, hi, np.nan) - rate])
            ax.bar(x + offset, rate, width=width - 0.04, color=color, label=label)
            ax.errorbar(x + offset, rate, yerr=err, fmt="none", ecolor=TEXT_MUTED, elinewidth=1, capsize=2)
        heavy = parts.loc[parts.part == part, "limit_kg"].iloc[0] > 3
        edge = BINS.index(3.63 if heavy else 1.81) - 0.5
        ax.axvline(edge, color=TEXT, linestyle="--", linewidth=1)
        ax.text(edge + 0.08, 0.97, f"{'8' if heavy else '4'}-lb limit", transform=ax.get_xaxis_transform(),
                color=TEXT, fontsize=8, va="top")  # fmt: skip
        ticks = [f"{b}\nn={n:,}" if n >= MIN_N else f"{b}\nn={n} (hidden)" for b, n in zip(BIN_LABELS, t.strikes)]
        ax.set_xticks(x, ticks, fontsize=7)
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.grid(axis="x", visible=False)
        ax.set_title(part.capitalize(), fontsize=11)
    axes[0, 0].legend(frameon=False, labelcolor=TEXT, fontsize=8, loc="upper left", bbox_to_anchor=(0, 0.9))
    for ax in axes[1]:
        ax.set_xlabel("Bird mass, kg")
    for ax in axes[:, 0]:
        ax.set_ylabel("Share of strikes to the part")
    fig.suptitle("Damage rate rises with bird mass; certification limit marked", x=0.01, ha="left",
                 color=TEXT, fontsize=13, fontweight="bold")  # fmt: skip
    fig.text(0.01, -0.01, f"Transport-category stand-in (airplanes >5,700 kg), identified birds, {START}–{END}. "
             "Flight affected = aborted take-off, precautionary landing or engine shutdown. "
             "Whiskers: 95% Wilson interval. Each panel has its own y-scale.",
             color=TEXT_MUTED, fontsize=8)  # fmt: skip
    fig.tight_layout()
    save(fig, "mass_damage_rate_by_part.png")


def headline(parts: pd.DataFrame, outcome: str = "serious") -> pd.DataFrame:
    """Per part: how much of `outcome` comes from birds over the limit."""
    known = parts.dropna(subset=["mass_kg"])
    by_part = known.groupby("part")
    rate = known.groupby(["part", "over"])[outcome].mean().unstack().reindex(columns=[False, True])
    out = pd.DataFrame(
        {
            "strikes": by_part.size(),
            outcome: by_part[outcome].sum(),
            "% strikes over limit": by_part.over.mean() * 100,
            f"% {outcome} over limit": known[known[outcome]].groupby("part").over.mean() * 100,
            "rate under %": rate[False] * 100,
            "rate over %": rate[True] * 100,
        }
    )
    out["rate ratio"] = out["rate over %"] / out["rate under %"]
    return out.reindex([p for p in MAIN_PARTS + ["all"] if p in out.index]).round(2)


def over_limit_share(parts: pd.DataFrame) -> None:
    section("How much damage comes from birds above each part's limit")
    for outcome in ["damaged", "serious"]:
        print(f"\nOutcome: {outcome}")
        print(headline(parts, outcome).to_string())

    known = parts.dropna(subset=["mass_kg"])
    shares = pd.DataFrame(
        {
            "All strikes to the part": known.groupby("part").over.mean(),
            "Part damaged": known[known.damaged].groupby("part").over.mean(),
            SERIOUS_LABEL: known[known.serious].groupby("part").over.mean(),
        }
    ).reindex(MAIN_PARTS[::-1])
    fig, ax = plt.subplots(figsize=(8, 4.5))
    y = np.arange(len(shares))
    h = 0.26
    for i, (col, color) in enumerate(zip(shares.columns, [BLUE_RAMP[0], BLUE_RAMP[2], BLUE_RAMP[4]])):
        pos = y + (1 - i) * h
        ax.barh(pos, shares[col].fillna(0), height=h - 0.03, color=color, label=col)
        for p, v in zip(pos, shares[col]):
            ax.text((0 if pd.isna(v) else v) + 0.01, p, "n/a" if pd.isna(v) else f"{v:.0%}", va="center",
                    color=TEXT, fontsize=8)  # fmt: skip
    ax.set_yticks(y, [p.capitalize() for p in shares.index])
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set_xlim(0, 1)
    ax.grid(axis="y", visible=False)
    ax.set_title("Share caused by birds heavier than the part's certification limit")
    ax.set_xlabel(f"Share of strikes (identified birds, transport airplanes, {START}–{END})")
    ax.legend(frameon=False, labelcolor=TEXT, fontsize=8, loc="lower right")
    save(fig, "mass_over_limit_share.png")


def trend(df: pd.DataFrame) -> None:
    """df: transport airplanes, identified birds with mass, any year range."""
    section("Trend: strikes by birds above the 4-lb and 8-lb limits")
    by_year = df.groupby("INCIDENT_YEAR")
    damaging = df[df.damaged_any].groupby("INCIDENT_YEAR")
    table = pd.DataFrame(
        {
            "strikes": by_year.size(),
            "% over 4 lb": by_year.mass_kg.apply(lambda m: (m > 1.81).mean() * 100),
            "% over 8 lb": by_year.mass_kg.apply(lambda m: (m > 3.63).mean() * 100),
            "damaging": damaging.size(),
            "% damaging over 4 lb": damaging.mass_kg.apply(lambda m: (m > 1.81).mean() * 100),
        }
    ).fillna(0)
    print(table.round(2).to_string())

    fig, ax = plt.subplots(figsize=(9, 4.5))
    series = {"% over 4 lb": "Strikes over 4 lb", "% over 8 lb": "Strikes over 8 lb"}
    for col, color in zip(series, CATEGORICAL):
        ax.plot(table.index, table[col], color=color, linewidth=2)
    ax.axvline(2009, color=TEXT_MUTED, linestyle=":", linewidth=1)
    ax.text(2009.2, 0.97, "Database made public (2009)", transform=ax.get_xaxis_transform(), color=TEXT_MUTED,
            fontsize=8, va="top")  # fmt: skip
    ax.set_xlim(table.index[0], table.index[-1] + 4.5)
    ax.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    ax.set_ylim(0, None)
    label_ends(ax, table.index[-1], [table[c].iloc[-1] for c in series], list(series.values()), CATEGORICAL)
    ax.grid(axis="x", visible=False)
    ax.set_title("Share of strikes by birds above the 4-lb and 8-lb limits")
    ax.set_ylabel("% of identified-bird strikes")
    ax.text(0, -0.14, "Transport airplanes (>5,700 kg). A falling share can reflect more reporting of small-bird "
            "strikes, not fewer large-bird strikes.", transform=ax.transAxes, color=TEXT_MUTED, fontsize=8)  # fmt: skip
    save(fig, "mass_over_limit_trend.png")

    section("Over-4-lb species: share of identified-bird strikes per year")
    heavy = df[df.mass_kg > 1.81]
    top = heavy[heavy.INCIDENT_YEAR >= START].SPECIES.value_counts().head(5).index
    share = (
        heavy[heavy.SPECIES.isin(top)].groupby(["INCIDENT_YEAR", "SPECIES"]).size().unstack(fill_value=0)
        .reindex(table.index, fill_value=0).div(table.strikes, axis=0).mul(100)[list(top)]
    )  # fmt: skip
    print(share.round(2).to_string())

    fig, ax = plt.subplots(figsize=(9, 4.5))
    for sp, color in zip(top, CATEGORICAL):
        ax.plot(share.index, share[sp], color=color, linewidth=2)
    ax.axvline(2009, color=TEXT_MUTED, linestyle=":", linewidth=1)
    ax.set_xlim(share.index[0], share.index[-1] + 7.5)
    ax.yaxis.set_major_formatter(PercentFormatter(100, decimals=1))
    ax.set_ylim(0, None)
    names = [f"{sp} (species not identified)" if sp == "Geese" else str(sp) for sp in top]
    label_ends(ax, share.index[-1], [share[sp].iloc[-1] for sp in top], names, CATEGORICAL)
    ax.grid(axis="x", visible=False)
    ax.set_title("The five most-struck birds above 4 lb, share of strikes per year")
    ax.set_ylabel("% of identified-bird strikes")
    ax.text(0, -0.14, "Transport airplanes (>5,700 kg). Labels are nudged apart where lines end close together.",
            transform=ax.transAxes, color=TEXT_MUTED, fontsize=8)  # fmt: skip
    save(fig, "mass_trend_species.png")


def robustness(df: pd.DataFrame, limits: pd.DataFrame) -> None:
    """df: transport airplanes, bird strikes (identified or not), no mass yet."""
    section("Robustness: share of serious strikes from birds over the limit / rate ratio over vs. under")
    base = attach_mass(df)
    graded = attach_mass(df[df.INCIDENT_YEAR <= GRADED_END])
    variants = {
        "base": (base, "serious"),
        f"2016–{END} only": (attach_mass(df[df.INCIDENT_YEAR >= 2016]), "serious"),
        "groups at min mass": (attach_mass(df, "mass_min_kg"), "serious"),
        "groups at max mass": (attach_mass(df, "mass_max_kg"), "serious"),
        "single-bird strikes only": (attach_mass(df[df.NUM_STRUCK.eq("1").fillna(False)]), "serious"),
        "Canada goose at 4 kg (giant ssp.)": (attach_mass(df, overrides={"Canada goose": 4.0}), "serious"),
        "outcome: part damaged (any)": (base, "damaged"),
        f"outcome: S/D, {START}–{GRADED_END} (graded years)": (graded, "severe_part"),
    }
    with_unknown = base.copy()
    large_unknown = with_unknown.unknown & with_unknown.SIZE.eq("Large").fillna(False)
    with_unknown.loc[large_unknown, "mass_kg"] = 2.0  # assume just over 4 lb
    variants["unidentified 'Large' birds as 2 kg"] = (with_unknown, "serious")

    shares, ratios, counts = {}, {}, {}
    for name, (data, outcome) in variants.items():
        h = headline(parts_long(data, limits), outcome)
        shares[name] = h[f"% {outcome} over limit"]
        ratios[name] = h["rate ratio"]
        counts[name] = h[outcome]
    print("% of outcome strikes caused by birds over the part's limit")
    print(pd.DataFrame(shares).T.round(1).to_string())
    print("\nOutcome rate, birds over the limit ÷ birds under it")
    print(pd.DataFrame(ratios).T.round(1).to_string())
    print("\nNumber of outcome strikes (small counts = unstable percentages)")
    print(pd.DataFrame(counts).T.astype(int).to_string())


def secondary(birds: pd.DataFrame) -> None:
    section("Secondary: small airplanes (AC_MASS 1–2) measured against the transport limits")
    small = attach_mass(birds[(birds.AC_CLASS == "A") & birds.AC_MASS.between(1, 2)])
    print("These airplanes are NOT certified to Part 25; this shows how they fare against the same masses.")
    print(headline(parts_long(small, load_limits())).to_string())

    section("Secondary: helicopters vs. the 2.2-lb (1.0 kg) Part 29 limit")
    heli = attach_mass(birds[birds.AC_CLASS == "B"])
    limits = load_limits(("transport rotorcraft",)).assign(part="all")
    print("Part 29 covers transport-category rotorcraft only; smaller helicopters have no bird-strike requirement.")
    print(headline(parts_long(heli, limits)).to_string())


def main() -> None:
    FIG_DIR.mkdir(exist_ok=True)
    pd.set_option("display.width", 200)
    limits = load_limits()
    birds = load_birds()
    planes = transport(birds)
    with_mass = attach_mass(planes)
    parts = parts_long(with_mass[~with_mass.unknown], limits)

    damage_coding()
    coverage(with_mass)
    damage_rate_by_part(parts)
    over_limit_share(parts)
    long = attach_mass(transport(load_birds(start=2000)))
    trend(long[~long.unknown & long.mass_kg.notna()])
    robustness(planes, limits)
    secondary(birds)


if __name__ == "__main__":
    main()
