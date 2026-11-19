"""Part 1: where strikes hurt aircraft, by part and by height.

Bird strikes 2009-2025 with a damage level recorded (as in Part 2: when
DAMAGE_LEVEL is blank no part is ever flagged damaged, so a 0 there means
"not assessed", not "no damage"). Main group: airplanes over 5,700 kg
(AC_MASS 3-5); small airplanes (AC_MASS 1-2) as a comparison.

Outcomes, per part struck (a strike can hit several parts):
  damaged   the part's DAM_ flag. Coded consistently 2009-2025.
  serious   part damaged AND the flight was affected (aborted take-off,
            precautionary landing or engine shutdown), as in Part 2.
  S/D       FAA damage level substantial/destroyed, 2009-2015 only (from
            2016 most damage is graded "M?"). Robustness check for height.

HEIGHT is feet above ground; 0 means the strike happened on the runway.

Prints tables and saves charts to figures/part1_*.png.
Run with: uv run part_damage.py
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import PercentFormatter, StrMethodFormatter

from eda import BLUE_RAMP, FIG_DIR, TEXT, TEXT_MUTED, load, save, section
from mass_vs_cert import END, GRADED_END, START, load_birds, rate_ci, transport

# Part label -> DAMAGE/STRIKE column suffixes. ENG1-ENG4 count as one engine part.
PARTS = {
    "Windshield": ["WINDSHLD"],
    "Nose": ["NOSE"],
    "Radome": ["RAD"],
    "Engine": ["ENG1", "ENG2", "ENG3", "ENG4"],
    "Propeller": ["PROP"],
    "Wing/rotor": ["WING_ROT"],
    "Fuselage": ["FUSE"],
    "Landing gear": ["LG"],
    "Tail": ["TAIL"],
    "Lights": ["LGHTS"],
    "Other": ["OTHER"],
}
HEIGHT_BINS = [-1, 0, 100, 500, 1000, 3000, 5000, 10000, np.inf]
HEIGHT_LABELS = ["Ground (0)", "1–100", "101–500", "501–1,000", "1,001–3,000", "3,001–5,000", "5,001–10,000", ">10,000"]
MISSING = "Not reported"
MIN_N = 30  # cells with fewer strikes are not shown
GROUP_NOTE = f"Airplanes over 5,700 kg, bird strikes {START}–{END}."


# ---------------------------------------------------------------- data


def all_birds() -> pd.DataFrame:
    """Same filter as load_birds, but keeping strikes with no damage level."""
    df = load()
    return df[df.INCIDENT_YEAR.between(START, END) & df.SPECIES_ID.str.match(r"^[A-Z]", na=False)]


def small(df: pd.DataFrame) -> pd.DataFrame:
    return df[(df.AC_CLASS == "A") & df.AC_MASS.between(1, 2)]


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Add strike-level flags and the height band."""
    band = pd.cut(df.HEIGHT.astype(float), HEIGHT_BINS, labels=HEIGHT_LABELS)
    band = band.cat.add_categories(MISSING).fillna(MISSING)
    damaged = df.filter(regex="^DAM_").fillna(0).eq(1).any(axis=1)
    return df.assign(band=band, damaged=damaged, serious=damaged & df.affected)


def parts_long(df: pd.DataFrame) -> pd.DataFrame:
    """One row per (strike, part struck). A part counts as struck if its
    STR_ or DAM_ flag is set."""
    keep = ["INDEX_NR", "INCIDENT_YEAR", "band", "PHASE_OF_FLIGHT", "affected", "severe"]
    frames = []
    for part, cols in PARTS.items():
        damaged = df[[f"DAM_{c}" for c in cols]].fillna(0).eq(1).any(axis=1)
        struck = df[[f"STR_{c}" for c in cols]].fillna(0).eq(1).any(axis=1) | damaged
        sub = df.loc[struck, keep]
        frames.append(sub.assign(part=part, damaged=damaged[struck], serious=damaged[struck] & sub.affected))
    out = pd.concat(frames, ignore_index=True)
    out["part"] = pd.Categorical(out.part, categories=list(PARTS))
    return out


def rates(g) -> pd.DataFrame:
    """Damage and serious counts/rates with 95% Wilson intervals for a groupby
    of rows that each have `damaged` and `serious` booleans."""
    t = g.agg(strikes=("damaged", "size"), damaged=("damaged", "sum"), serious=("serious", "sum"))
    for col in ["damaged", "serious"]:
        lo, hi = rate_ci(t[col], t.strikes)
        t[f"{col} %"] = t[col] / t.strikes.clip(lower=1) * 100
        t[f"{col} 95% CI"] = [f"{a * 100:.1f}–{b * 100:.1f}" for a, b in zip(lo, hi)]
    t["% of all damaged"] = t.damaged / t.damaged.sum() * 100
    return t


def fmt(t: pd.DataFrame) -> str:
    return t.round(2).to_string()


# ---------------------------------------------------------------- analysis


def data_checks(df: pd.DataFrame, raw: pd.DataFrame) -> None:
    section(f"Data checks: airplanes >5,700 kg, bird strikes {START}–{END}")
    print(f"Bird strikes: {len(raw):,}; with a damage level recorded: {len(df):,} "
          f"({len(df) / len(raw):.1%}). The rest are dropped.")  # fmt: skip
    damaged = df.damaged
    table = pd.DataFrame(
        {
            "% missing, all": df[["HEIGHT", "PHASE_OF_FLIGHT", "EFFECT"]].isna().mean() * 100,
            "% missing, part damaged": df.loc[damaged, ["HEIGHT", "PHASE_OF_FLIGHT", "EFFECT"]].isna().mean() * 100,
        }
    )
    print(table.round(1).to_string())
    print("EFFECT missing is treated as 'flight not affected' (as in Part 2).")

    print("\nHeight missing by year (%):")
    print((df.HEIGHT.isna().groupby(df.INCIDENT_YEAR).mean() * 100).round(1).to_string())

    print("\nHeight missing by phase of flight (%), and phase blank vs. height blank:")
    phase = df.PHASE_OF_FLIGHT.fillna(MISSING)
    t = pd.DataFrame({"strikes": phase.value_counts(), "% height missing": df.HEIGHT.isna().groupby(phase).mean() * 100})
    print(t.round(1).to_string())
    both = (df.HEIGHT.isna() & df.PHASE_OF_FLIGHT.isna()).mean()
    print(f"Both height and phase blank: {both:.1%} of strikes.")
    on_ground = df.PHASE_OF_FLIGHT.isin(["Take-off Run", "Landing Roll", "Taxi", "Parked"])
    print(f"Ground phases with height > 0: {(on_ground & df.HEIGHT.gt(0).fillna(False)).sum()}")


def by_part(parts: pd.DataFrame, n_strikes: int, title: str) -> pd.DataFrame:
    section(title)
    t = rates(parts.groupby("part", observed=False))
    t.insert(1, "% of strikes hitting part", t.strikes / n_strikes * 100)
    t = t.sort_values("damaged", ascending=False)
    print(fmt(t))
    print(f"\n{n_strikes:,} strikes; one strike can hit and damage several parts.")
    return t


def plot_parts(large: pd.DataFrame, small_t: pd.DataFrame) -> None:
    t = large.sort_values("damaged")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 5), sharey=True, gridspec_kw={"width_ratios": [1, 1.2]})
    y = np.arange(len(t))
    a1.barh(y, t.strikes, height=0.7, color=BLUE_RAMP[0], label="Struck")
    a1.barh(y, t.damaged, height=0.7, color=BLUE_RAMP[3], label="Damaged")
    for yi, d in zip(y, t.damaged):
        a1.text(t.strikes.max() * 0.01 + d, yi, f"{d:,}", va="center", color=TEXT, fontsize=8)
    a1.set_yticks(y, t.index)
    a1.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    a1.set_xlabel("Strikes to the part")
    a1.legend(frameon=False, labelcolor=TEXT, fontsize=8, loc="lower right")
    a1.set_title("How often each part is struck and damaged", fontsize=11)

    h = 0.38
    for offset, table, color, label in [(h / 2, t, BLUE_RAMP[3], "Large airplanes (>5,700 kg)"),
                                        (-h / 2, small_t.reindex(t.index), BLUE_RAMP[1], "Small airplanes (≤5,700 kg)")]:  # fmt: skip
        ok = table.strikes >= MIN_N
        rate = (table.damaged / table.strikes).where(ok)
        lo, hi = rate_ci(table.damaged, table.strikes)
        err = np.vstack([rate - np.where(ok, lo, np.nan), np.where(ok, hi, np.nan) - rate])
        a2.barh(y + offset, rate, height=h - 0.04, color=color, label=label)
        a2.errorbar(rate, y + offset, xerr=err, fmt="none", ecolor=TEXT_MUTED, elinewidth=1, capsize=2)
    a2.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    a2.set_xlabel("Share of strikes to the part that damaged it")
    a2.legend(frameon=False, labelcolor=TEXT, fontsize=8, loc="lower right")
    a2.set_title("Damage rate per strike to the part", fontsize=11)
    for ax in (a1, a2):
        ax.grid(axis="y", visible=False)
    fig.suptitle("Engines and wings take most of the bird-strike damage", x=0.01, ha="left",
                 color=TEXT, fontsize=13, fontweight="bold")  # fmt: skip
    fig.text(0.01, -0.02, f"Bird strikes {START}–{END}. Left: airplanes over 5,700 kg. Engine = any of engines 1–4. Whiskers: 95% Wilson interval. "
             f"Small-airplane bars hidden below {MIN_N} strikes.", color=TEXT_MUTED, fontsize=8)  # fmt: skip
    fig.tight_layout()
    save(fig, "part1_parts.png")


def by_height(df: pd.DataFrame, title: str, graded: bool = True) -> pd.DataFrame:
    section(title)
    t = rates(df.groupby("band", observed=False))
    t.insert(1, "% of strikes", t.strikes / t.strikes.sum() * 100)
    if graded:
        g = df[df.INCIDENT_YEAR <= GRADED_END]
        t[f"S/D % ({START}–{GRADED_END})"] = g.groupby("band", observed=False).severe.mean() * 100
    print(fmt(t))
    return t


def plot_height(t: pd.DataFrame, small_t: pd.DataFrame) -> None:
    t = t.drop(MISSING)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True)
    y = np.arange(len(t))[::-1]
    a1.barh(y, t.strikes, height=0.7, color=BLUE_RAMP[0], label="All strikes")
    a1.barh(y, t.damaged, height=0.7, color=BLUE_RAMP[3], label="Damaged a part")
    a1.set_yticks(y, t.index)
    a1.set_ylabel("Height above ground, feet")
    a1.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    a1.set_xlabel("Strikes")
    a1.legend(frameon=False, labelcolor=TEXT, fontsize=8, loc="lower right")
    a1.set_title("Most strikes happen low", fontsize=11)

    h = 0.38
    for offset, table, color, label in [(h / 2, t, BLUE_RAMP[3], "Large airplanes (>5,700 kg)"),
                                        (-h / 2, small_t.drop(MISSING), BLUE_RAMP[1], "Small airplanes (≤5,700 kg)")]:  # fmt: skip
        ok = table.strikes >= MIN_N
        rate = (table.damaged / table.strikes).where(ok)
        lo, hi = rate_ci(table.damaged, table.strikes)
        err = np.vstack([rate - np.where(ok, lo, np.nan), np.where(ok, hi, np.nan) - rate])
        a2.barh(y + offset, rate, height=h - 0.04, color=color, label=label)
        a2.errorbar(rate, y + offset, xerr=err, fmt="none", ecolor=TEXT_MUTED, elinewidth=1, capsize=2)
    a2.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    a2.set_xlabel("Share of strikes that damaged the aircraft")
    a2.legend(frameon=False, labelcolor=TEXT, fontsize=8, loc="lower right")
    a2.set_title("…but a strike higher up is more likely to do damage", fontsize=11)
    for ax in (a1, a2):
        ax.grid(axis="y", visible=False)
    fig.suptitle("Bird strikes and damage by height", x=0.01, ha="left", color=TEXT, fontsize=13,
                 fontweight="bold")  # fmt: skip
    fig.text(0.01, -0.03, f"Bird strikes {START}–{END}. Left: airplanes over 5,700 kg. Strikes without a reported height are left out. "
             f"Whiskers: 95% Wilson interval. Bars hidden below {MIN_N} strikes.", color=TEXT_MUTED,
             fontsize=8)  # fmt: skip
    fig.tight_layout()
    save(fig, "part1_height.png")


def part_by_height(parts: pd.DataFrame) -> None:
    section("Damage rate (%) by part and height band (large airplanes; cells under 30 strikes blank)")
    known = parts[parts.band != MISSING]
    g = known.groupby(["part", "band"], observed=False)
    n = g.size().unstack().drop(columns=MISSING)
    rate = (g.damaged.mean().unstack().drop(columns=MISSING) * 100).where(n >= MIN_N)
    print(rate.round(1).to_string())
    print("\nStrikes per cell:")
    print(n.to_string())
    print("\nDamaged parts per cell:")
    print(g.damaged.sum().unstack().drop(columns=MISSING).to_string())

    order = rate.max(axis=1).sort_values(ascending=False).index
    rate, n = rate.loc[order], n.loc[order]
    cmap = LinearSegmentedColormap.from_list("blue", ["#0b1f3a"] + BLUE_RAMP)
    cmap.set_bad("#000000")
    fig, ax = plt.subplots(figsize=(10, 5.5))
    vmax = np.nanmax(rate.to_numpy())
    im = ax.imshow(rate.to_numpy(dtype=float), cmap=cmap, vmin=0, vmax=vmax, aspect="auto")
    for i in range(rate.shape[0]):
        for j in range(rate.shape[1]):
            v = rate.iat[i, j]
            if pd.isna(v):
                ax.text(j, i, "–", ha="center", va="center", color=TEXT_MUTED, fontsize=8)
            else:
                ink = "#000000" if v > vmax * 0.6 else TEXT
                ax.text(j, i, f"{v:.0f}%", ha="center", va="center", color=ink, fontsize=8)
    ax.set_xticks(range(rate.shape[1]), rate.columns, fontsize=8)
    ax.set_yticks(range(rate.shape[0]), rate.index)
    ax.set_xlabel("Height above ground, feet")
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02, format=PercentFormatter(100, decimals=0))
    cb.ax.tick_params(colors=TEXT_MUTED)
    cb.outline.set_visible(False)
    ax.set_title("Share of strikes to each part that damaged it, by height")
    ax.text(0, -0.16, f"{GROUP_NOTE} '–' = fewer than {MIN_N} strikes to that part at that height. "
            "Strikes without a reported height left out.", transform=ax.transAxes, color=TEXT_MUTED,
            fontsize=8)  # fmt: skip
    save(fig, "part1_part_height_heatmap.png")


def by_phase(df: pd.DataFrame) -> None:
    section("Check: damage by phase of flight (large airplanes)")
    phase = df.PHASE_OF_FLIGHT.fillna(MISSING)
    t = rates(df.assign(phase=phase).groupby("phase"))
    t["median height"] = df.HEIGHT.groupby(phase).median()
    t = t[t.strikes >= MIN_N].sort_values("strikes", ascending=False)
    print(fmt(t.drop(columns="% of all damaged")))

    print("\nDamage rate (%) for strikes with height not reported, by phase (do the gaps hide a different mix?):")
    miss = df[df.band == MISSING]
    t2 = rates(miss.assign(phase=miss.PHASE_OF_FLIGHT.fillna(MISSING)).groupby("phase"))
    print(fmt(t2.loc[t2.strikes >= MIN_N, ["strikes", "damaged", "damaged %", "damaged 95% CI"]]))


def main() -> None:
    FIG_DIR.mkdir(exist_ok=True)
    pd.set_option("display.width", 220)
    pd.set_option("display.max_columns", 30)
    birds = load_birds()  # 2009-2025, birds, damage level recorded

    raw = all_birds()
    large = prepare(transport(birds))
    little = prepare(small(birds))
    data_checks(large, transport(raw))

    large_parts, small_parts = parts_long(large), parts_long(little)
    t_large = by_part(large_parts, len(large), "Strikes, damage and damage rate by part: large airplanes (AC_MASS 3–5)")
    t_small = by_part(small_parts, len(little), "Strikes, damage and damage rate by part: small airplanes (AC_MASS 1–2)")
    plot_parts(t_large, t_small)

    h_large = by_height(large, "Strikes and damage by height band: large airplanes")
    h_small = by_height(little, "Strikes and damage by height band: small airplanes", graded=False)
    plot_height(h_large, h_small)

    part_by_height(large_parts)
    by_phase(large)


if __name__ == "__main__":
    main()
