# Part 1 findings: where strikes hurt aircraft, by part and by height

Working notes for the final write-up. Numbers come from `uv run part_damage.py`.
Main group: airplanes over 5,700 kg (`AC_MASS` 3–5), bird strikes 2009–2025
with a damage level recorded: **128,449 strikes**. Comparison group: small
airplanes (`AC_MASS` 1–2), 13,085 strikes.

"Damage %" = share of strikes to the part (or in the height band) that damaged
it. "Serious" = part damaged and flight affected (aborted take-off,
precautionary landing or engine shutdown).

## Headline points

1. **Engines are the main problem.** They cause the most damage (26% of all
   damaged parts) and most of the serious outcomes (742 serious engine-damage
   events; the next part, "Other", has 161). 13.4% of engine strikes damage the
   engine, the highest rate of any frequently struck part.
2. **Wings are the second problem.** 23% of all damage. Wing damage is rarely
   serious (0.7% of wing strikes) but rises steeply with height.
3. **Windshields hold up well.** They are struck almost as often as the nose but
   damaged in only 1.1% of strikes, the lowest rate of any part.
4. **Most strikes are low, but higher strikes do more damage.** 44% of strikes
   are at 500 ft or below, and a quarter are on the runway. The damage rate
   climbs from 3.7% on the runway to 9% at 1,000–5,000 ft and 21% above
   10,000 ft, likely because the aircraft is flying faster.
5. **Engines are the exception to the height pattern.** Their damage rate is
   14–24% at every height. Engine damage is a take-off and climb problem, not a
   high-altitude one.
6. **Small airplanes are far more vulnerable.** Damage rates are 2–9 times higher
   on most parts, e.g. windshield 9.7% vs 1.1%, wing 36% vs 7.5%, radome 28% vs
   4.9%. Engine, tail and lights are about the same; propellers are lower. Their
   damage rate peaks at 1,000–3,000 ft (45%).

Possible design/airport relevance (to develop in the write-up):
- Airport wildlife control matters most for the ground-to-500-ft zone, where
  most strikes and most engine damage happen. Take-off run and climb have the
  highest serious rates.
- Aircraft design: engine ingestion resistance is the biggest lever; wings,
  radome, nose and tail matter more for strikes at speed, higher up.
- Small-airplane windshields and wings have no transport-style requirements and
  show it.

## Tables

### By part, large airplanes

| Part | Strikes | % of strikes hitting part | Damaged | Damage % (95% CI) | Serious % (95% CI) | Share of all damage |
|---|---|---|---|---|---|---|
| Engine | 15,512 | 12.1 | 2,081 | 13.4 (12.9–14.0) | 4.8 (4.5–5.1) | 26.0% |
| Wing/rotor | 24,150 | 18.8 | 1,823 | 7.5 (7.2–7.9) | 0.7 (0.6–0.8) | 22.8% |
| Radome | 19,083 | 14.9 | 930 | 4.9 (4.6–5.2) | 0.6 (0.5–0.7) | 11.6% |
| Other | 18,610 | 14.5 | 807 | 4.3 (4.1–4.6) | 0.9 (0.7–1.0) | 10.1% |
| Nose | 24,301 | 18.9 | 701 | 2.9 (2.7–3.1) | 0.4 (0.4–0.5) | 8.8% |
| Fuselage | 17,063 | 13.3 | 421 | 2.5 (2.2–2.7) | 0.4 (0.3–0.5) | 5.3% |
| Lights | 695 | 0.5 | 391 | 56.3 (52.5–59.9) | 3.3 (2.2–4.9) | 4.9% |
| Tail | 1,385 | 1.1 | 299 | 21.6 (19.5–23.8) | 2.4 (1.7–3.3) | 3.7% |
| Landing gear | 7,147 | 5.6 | 281 | 3.9 (3.5–4.4) | 0.6 (0.5–0.8) | 3.5% |
| Windshield | 21,523 | 16.8 | 231 | 1.1 (0.9–1.2) | 0.35 (0.3–0.4) | 2.9% |
| Propeller | 496 | 0.4 | 37 | 7.5 (5.5–10.1) | 1.4 (0.7–2.9) | 0.5% |

### By part, small airplanes

| Part | Strikes | Damaged | Damage % (95% CI) | Serious % (95% CI) | Share of all damage |
|---|---|---|---|---|---|
| Wing/rotor | 4,453 | 1,597 | 35.9 (34.5–37.3) | 10.4 (9.6–11.4) | 50.0% |
| Other | 2,924 | 276 | 9.4 (8.4–10.6) | 3.5 (2.9–4.2) | 8.7% |
| Nose | 1,610 | 243 | 15.1 (13.4–16.9) | 5.7 (4.6–6.9) | 7.6% |
| Windshield | 2,093 | 202 | 9.7 (8.5–11.0) | 4.5 (3.7–5.5) | 6.3% |
| Tail | 648 | 184 | 28.4 (25.1–32.0) | 10.2 (8.1–12.8) | 5.8% |
| Engine | 1,099 | 161 | 14.7 (12.7–16.9) | 7.1 (5.7–8.8) | 5.0% |
| Fuselage | 1,072 | 125 | 11.7 (9.9–13.7) | 5.1 (4.0–6.6) | 3.9% |
| Lights | 175 | 117 | 66.9 (59.6–73.4) | 13.7 (9.4–19.6) | 3.7% |
| Propeller | 2,241 | 101 | 4.5 (3.7–5.4) | 1.8 (1.3–2.4) | 3.2% |
| Landing gear | 1,041 | 98 | 9.4 (7.8–11.3) | 4.0 (3.0–5.4) | 3.1% |
| Radome | 317 | 88 | 27.8 (23.1–32.9) | 6.6 (4.4–9.9) | 2.8% |

### By height, large airplanes

Damage % here is per strike (any part damaged).

| Height (ft) | Strikes | % of strikes | Damage % (95% CI) | Serious % (95% CI) | S/D %, 2009–2015 |
|---|---|---|---|---|---|
| 0 (runway) | 33,308 | 25.9 | 3.7 (3.5–3.9) | 1.2 (1.1–1.3) | 1.4 |
| 1–100 | 12,616 | 9.8 | 4.9 (4.5–5.3) | 1.0 (0.9–1.2) | 1.2 |
| 101–500 | 11,052 | 8.6 | 5.6 (5.2–6.1) | 1.2 (1.0–1.4) | 1.7 |
| 501–1,000 | 6,198 | 4.8 | 7.4 (6.7–8.0) | 2.0 (1.7–2.4) | 2.6 |
| 1,001–3,000 | 11,896 | 9.3 | 9.1 (8.6–9.7) | 1.7 (1.4–1.9) | 2.4 |
| 3,001–5,000 | 4,827 | 3.8 | 9.0 (8.2–9.8) | 1.4 (1.1–1.8) | 2.4 |
| 5,001–10,000 | 3,192 | 2.5 | 10.6 (9.6–11.7) | 1.7 (1.3–2.2) | 1.9 |
| >10,000 | 569 | 0.4 | 21.3 (18.1–24.8) | 4.4 (3.0–6.4) | 4.2 |
| Not reported | 44,791 | 34.9 | 5.0 (4.8–5.2) | 0.3 (0.3–0.4) | 1.4 |

### By height, small airplanes

| Height (ft) | Strikes | Damage % (95% CI) | Serious % (95% CI) |
|---|---|---|---|
| 0 (runway) | 3,573 | 8.8 (7.9–9.7) | 3.7 (3.1–4.4) |
| 1–100 | 1,993 | 16.0 (14.5–17.7) | 3.4 (2.7–4.3) |
| 101–500 | 1,347 | 26.9 (24.6–29.3) | 9.0 (7.6–10.6) |
| 501–1,000 | 1,066 | 42.9 (39.9–45.9) | 17.4 (15.2–19.7) |
| 1,001–3,000 | 1,343 | 45.4 (42.7–48.0) | 15.3 (13.5–17.4) |
| 3,001–5,000 | 368 | 38.9 (34.0–43.9) | 12.2 (9.3–16.0) |
| 5,001–10,000 | 194 | 33.0 (26.8–39.9) | 7.7 (4.7–12.4) |
| >10,000 | 19 | too few strikes | |
| Not reported | 3,182 | 14.3 (13.1–15.5) | 3.1 (2.5–3.7) |

### Part × height damage rate, large airplanes (%)

"–" = fewer than 30 strikes. See `figures/part1_part_height_heatmap.png`.

| Part | 0 | 1–100 | 101–500 | 501–1k | 1k–3k | 3k–5k | 5k–10k | >10k |
|---|---|---|---|---|---|---|---|---|
| Windshield | 0.5 | 0.4 | 0.6 | 1.4 | 1.4 | 1.6 | 3.1 | 9.8 |
| Nose | 1.4 | 2.1 | 2.5 | 3.1 | 5.2 | 7.3 | 7.7 | 17.1 |
| Radome | 2.1 | 2.7 | 4.1 | 4.2 | 7.3 | 9.0 | 13.5 | 23.7 |
| Engine | 16.6 | 14.2 | 17.2 | 22.1 | 24.3 | 19.3 | 15.2 | 21.4 |
| Propeller | 8.3 | 5.7 | 5.1 | – | – | – | – | – |
| Wing/rotor | 4.0 | 6.2 | 10.7 | 13.8 | 23.0 | 28.1 | 31.1 | 48.1 |
| Fuselage | 0.6 | 1.3 | 2.0 | 2.6 | 5.4 | 6.0 | 6.3 | 18.0 |
| Landing gear | 3.8 | 4.5 | 7.5 | 5.3 | 7.8 | 9.1 | – | – |
| Tail | 7.6 | 10.0 | 8.9 | 23.9 | 35.7 | 39.7 | 54.1 | – |
| Lights | 51.9 | 48.4 | 54.9 | 66.7 | 72.7 | – | – | – |
| Other | 2.2 | 7.7 | 6.6 | 9.1 | 13.7 | 15.2 | 12.0 | 27.5 |

Engine damage counts by height: 579 on the runway, 207 / 177 / 148 / 232 in the
next four bands, then 59, 35, 9. So 67% of engine damage with a known height
(963 of 1,446) happens at 500 ft or below.

### Phase of flight, large airplanes

| Phase | Strikes | Damage % (95% CI) | Serious % (95% CI) |
|---|---|---|---|
| Approach | 50,233 | 5.5 (5.3–5.7) | 0.1 (0.1–0.2) |
| Not reported | 25,991 | 4.8 (4.5–5.0) | 0.02 |
| Landing Roll | 19,805 | 2.4 (2.2–2.6) | 0.04 |
| Climb | 13,844 | 11.0 (10.5–11.5) | 5.5 (5.1–5.9) |
| Take-off Run | 13,248 | 5.8 (5.4–6.2) | 3.0 (2.7–3.3) |
| Departure | 1,971 | 4.3 (3.5–5.3) | 1.5 (1.0–2.1) |
| Descent | 1,812 | 10.7 (9.4–12.2) | 0.2 (0.1–0.6) |
| En Route | 233 | 23.2 (18.2–29.0) | 5.6 (3.3–9.3) |

## Caveats

- **Lights and tail rates are probably inflated.** Strikes there are mostly
  noticed when something breaks, so undamaged strikes go unreported.
- **"Serious" depends on phase of flight.** A take-off can be aborted but a
  landing roll can't, so serious outcomes cluster in take-off and climb. Approach
  has the most damaging strikes (2,756) but almost no serious ones.
- **Height is missing for 35% of strikes, and the gap is growing** (17% in 2009,
  46% in 2025). Missing-height strikes have a lower damage rate (5.0%) and almost
  no serious outcomes (0.3%); they are mostly reports with no phase or flight
  effect either, e.g. a carcass found on the runway. Within each phase, their
  damage rate is a bit below the phase's overall rate (e.g. climb 8.3% vs 11.0%), so dropping
  them is unlikely to change the height pattern, but this can't be checked
  directly.
- **EFFECT is blank for 32% of strikes** and is treated as "flight not
  affected", so serious rates are lower bounds.
- **Few strikes above 10,000 ft** (569), so that band's rates have wide intervals.
- Reporting is voluntary throughout.
