# Part 2 findings: bird mass vs. certification limits

Working notes for the final write-up. Numbers come from `uv run mass_vs_cert.py`.
Main group: airplanes over 5,700 kg (`AC_MASS` 3–5) as a stand-in for the
transport category, bird strikes 2009–2025 with a damage level recorded:
**128,449 strikes**, of which 46,970 are by identified birds with a known mass.

"Serious" = part damaged and flight affected (aborted take-off, precautionary
landing or engine shutdown). The standards require continued safe flight, not
"no damage", so this is the main outcome.

Limits used (14 CFR, checked in the eCFR):

| Part | Limit | Rule |
|---|---|---|
| Airframe (nose, radome, wing, fuselage) | 4 lb (1.81 kg), continued safe flight | 25.571(e) |
| Windshield | 4 lb (1.81 kg), no penetration | 25.775(b) |
| Tail | 8 lb (3.63 kg), continued safe flight | 25.631 |
| Turbine engine | 1.85 kg floor (larger engines: 2.75 or 3.65 kg) | 33.76(b) |

## Headline points

1. **Heavier birds do more damage, for every part.** The serious rate for
   engine strikes rises from 1.0% for birds under 0.1 kg to 12% at 0.5–1 kg, 20%
   at 1–1.8 kg and 40% above 3.6 kg. Airframe: 0.08% → 13%.
2. **Birds over the limit are rare but cause a large share of serious
   outcomes.** They are only 2–7% of strikes to each part, but cause 43% of
   serious airframe events, 26% of engine, 23% of windshield and 14% of tail.
3. **A strike above the limit is far more likely to be serious.** Serious
   rate over vs. under the limit: airframe 10.6% vs 0.58% (18×), windshield
   4.5% vs 0.32% (14×), engine 28.8% vs 5.9% (4.9×), tail 14.3% vs 3.1% (4.6×).
4. **Most serious engine events come from birds under the limit.** 74% of
   serious engine events (of 550) are birds under 1.85 kg, and 280 of those 406
   are birds of 0.5–1.8 kg. That is the range of the medium-flocking-bird
   standard, so engines meeting the rule can still need a shutdown or
   precautionary landing.
5. **Large-bird strikes are not getting more common.** The share of strikes by
   birds over 4 lb fell from about 9% in 2000 to 3–5% from 2009 onward and 2.9% in
   2025. Among damaging strikes it has stayed at roughly 20–28% every year.
   Canada goose fell from 4.8% of strikes (2000) to 0.85% (2025); bald eagle
   (0.3% → 0.7%) and black vulture (0.1% → 0.35%, peak 0.8% in 2018) rose.
   A falling share can also mean more small-bird strikes are being reported.
6. **Smaller aircraft are exposed to more birds over their limits.** For small
   airplanes measured against the transport limits, 15% of airframe strikes are
   by birds over 4 lb (vs 4% for large airplanes), and the serious rate is 9.6%
   even under the limit. For helicopters, 30% of strikes are by birds over the
   2.2-lb Part 29 limit, and 22% of strikes under it are serious.

Possible design/airport relevance (to develop in the write-up):
- Airframe and windshield: the 4-lb rule is doing its job for small birds, but
  birds over 4 lb account for ~40% of serious airframe events, so geese,
  vultures, eagles and herons are the airport wildlife-control priority.
- Engines: the problem extends well below the 1.85 kg limit, into flocking
  medium birds.
- Rising eagle and vulture strikes are worth watching. They are protected
  species, so control means habitat management rather than removal.

## Tables

### Damage rate by bird mass and part (identified birds)

| Part | Mass (kg) | Strikes | Damaged % | Serious % (95% CI) |
|---|---|---|---|---|
| Airframe | <0.1 | 17,229 | 1.7 | 0.08 (0.05–0.14) |
| | 0.1–0.5 | 5,482 | 4.2 | 0.33 (0.21–0.52) |
| | 0.5–1 | 2,304 | 19.0 | 2.0 (1.5–2.7) |
| | 1–1.8 | 1,825 | 27.1 | 4.2 (3.4–5.2) |
| | 1.8–3.6 | 898 | 46.7 | 10.0 (8.2–12.2) |
| | >3.6 | 195 | 51.8 | 13.3 (9.3–18.8) |
| Engine | <0.1 | 3,169 | 4.5 | 1.0 (0.7–1.4) |
| | 0.1–0.5 | 1,903 | 14.1 | 4.9 (4.1–6.0) |
| | 0.5–1 | 935 | 29.4 | 12.1 (10.2–14.3) |
| | 1–1.8 | 841 | 40.1 | 19.9 (17.3–22.7) |
| | 1.8–3.6 | 405 | 57.0 | 26.2 (22.1–30.7) |
| | >3.6 | 95 | 65.3 | 40.0 (30.7–50.1) |
| Windshield | <0.1 | 4,966 | 0.6 | 0.22 (0.12–0.40) |
| | 0.1–0.5 | 1,446 | 0.8 | 0.28 (0.11–0.71) |
| | 0.5–1 | 417 | 1.9 | 0.7 (0.2–2.1) |
| | 1–1.8 | 249 | 6.8 | 2.0 (0.9–4.6) |
| | 1.8–3.6 | 138 | 11.6 | 3.6 (1.6–8.2) |
| | >3.6 | 18 | 11.1 | too few strikes |
| Tail | <0.1 | 239 | 17.6 | 1.3 (0.4–3.6) |
| | 0.1–0.5 | 87 | 18.4 | 1.2 (0.2–6.2) |
| | 0.5–1 | 113 | 23.0 | 2.7 (0.9–7.5) |
| | 1–1.8 | 61 | 32.8 | 3.3 (0.9–11.2) |
| | 1.8–3.6 | 85 | 34.1 | 10.6 (5.7–18.9) |
| | >3.6 | 21 | 57.1 | too few strikes |

### Birds over vs. under each part's limit (serious outcome)

| Part | Strikes | Serious | % strikes over limit | % serious over limit | Serious % under | Serious % over | Ratio |
|---|---|---|---|---|---|---|---|
| Airframe | 27,933 | 272 | 3.9 | 42.6 | 0.58 | 10.6 | 18.3 |
| Windshield | 7,234 | 30 | 2.2 | 23.3 | 0.32 | 4.5 | 13.8 |
| Tail | 606 | 21 | 3.5 | 14.3 | 3.1 | 14.3 | 4.6 |
| Engine | 7,348 | 550 | 6.8 | 26.2 | 5.9 | 28.8 | 4.9 |

Same table with "part damaged" (any) as the outcome: % of damage from birds
over the limit is airframe 26%, windshield 22%, tail 8%, engine 22%; rate
ratios 8.8, 12.6, 2.5, 3.9.

### Trend: share of identified-bird strikes over the limits

| Year | Strikes | % over 4 lb | % over 8 lb | % of damaging strikes over 4 lb |
|---|---|---|---|---|
| 2000 | 962 | 9.0 | 1.3 | 24.0 |
| 2005 | 1,089 | 6.9 | 1.2 | 19.4 |
| 2009 | 1,693 | 4.6 | 0.9 | 21.8 |
| 2013 | 2,344 | 5.1 | 0.9 | 22.5 |
| 2017 | 2,674 | 4.4 | 0.6 | 22.7 |
| 2021 | 2,776 | 4.2 | 1.0 | 25.1 |
| 2025 | 4,332 | 2.9 | 0.8 | 20.1 |

Full yearly table in the script output; see `figures/mass_over_limit_trend.png`
and `figures/mass_trend_species.png`.

### Robustness: % of serious events from birds over the limit

| Variant | Airframe | Windshield | Tail | Engine |
|---|---|---|---|---|
| Base | 42.6 | 23.3 | 14.3 | 26.2 |
| 2016–2025 only | 43.3 | 11.1 | 33.3 | 28.1 |
| Group masses at minimum | 40.4 | 23.3 | 14.3 | 25.3 |
| Group masses at maximum | 46.3 | 26.7 | 14.3 | 27.4 |
| Single-bird strikes only | 37.3 | 14.3 | 25.0 | 24.5 |
| Canada goose at 4 kg | 42.6 | 23.3 | 33.3 | 26.2 |
| Outcome: part damaged | 26.3 | 21.7 | 8.3 | 22.3 |
| Outcome: S/D, 2009–2015 | 43.0 | 66.7 | 4.0 | 27.2 |
| Unidentified "Large" birds as 2 kg | 47.6 | 28.1 | 13.6 | 28.6 |

Airframe (37–48%) and engine (24–29%) are stable across every variant.
Windshield and tail swing widely because they rest on 30 and 21 serious events.

## Caveats

- **Half of strikes are by unidentified birds** (50% of strikes, 36% of
  damaging strikes) and are left out of the main analysis. Assigning unidentified
  "Large" birds 2 kg raises the airframe share slightly (43% → 48%).
- **Mass is a species average**, not the weight of the bird that was hit.
- **Mass coverage:** mass is known for 90% of serious strikes by identified birds.
- **`AC_MASS` only approximates the certification category**, and there is no
  aircraft build year, so planes certified before a rule took effect are included.
- **The engine limit is a floor.** Larger engines must meet 2.75 or 3.65 kg, and
  the data has no inlet size, so "over the limit" is overstated for big engines.
- **Damage grading changed in 2016** (most damage graded "M?"), which is why
  substantial/destroyed is only used for 2009–2015.
- **Windshield and tail results rest on small counts** (30 and 21 serious events).
- Reporting is voluntary throughout.
