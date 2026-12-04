# Part 3 findings: which airports have the most damaging strikes, and are deer kept off runways?

Working notes for the final write-up. Numbers come from `uv run airport_rates.py`.

Rates use take-offs and landings from the FAA ATADS report, which only covers
towered airports. Airports are compared on **damaging** strikes (`M?`, `M`,
`S`, `D`), because total strike counts depend heavily on how hard each airport
looks for and reports carcasses. Methods are kept plain: rates, ratios to the
national rate, and before/after comparisons.

## Headline points

1. **Sacramento (SMF) stands far apart.** 10.6 damaging strikes per 100,000
   operations in 2016–2025, 12× the national rate of 0.88. It is driven by
   waterfowl from the surrounding rice fields and wetlands (northern pintail,
   greater white-fronted goose). It was just as high in 2009–2015 (11.9).
2. **A handful of airports run at 3–4.5× the national rate.** Of 107 large
   towered airports with enough damaging strikes to rank, 7 are at 3× or more
   (SMF, SLC, MCI, SDF, OMA, RSW, MCO) and 29 at 2× or more. The species
   behind them differ: ducks at Salt Lake City, vultures at Fort Myers and
   Orlando, gulls at JFK, geese at Sioux Falls and Columbus.
3. **High damaging rates are not just a reporting artifact.** Airports that
   report many strikes overall also tend to have high damaging rates (rank
   correlation 0.70), so the high-rate airports really do see more wildlife.
   Louisville (SDF) is the exception to watch: 86% of its damaging strikes are
   unidentified birds.
4. **The national damaging rate is creeping up.** It was steady at about 0.75
   per 100,000 operations from 2009 to 2016 and reached 1.02 in 2025. Of 103
   airports compared before (2009–2015) and after (2016–2025), only 29%
   improved. All reported strikes rose faster (0.98 → 1.86 per 10,000), which is
   mostly more reporting.
5. **Deer are the ground-strike problem.** They cause 85% of damaging
   land-mammal strikes (451 of 528, 2009–2025). 85% of white-tailed deer
   strikes damage the aircraft, against 12% for coyotes. Most happen on the
   landing roll at night.
6. **Deer strikes fell much further at airline airports.** Relative to all
   reported strikes, deer strikes fell 96% at airports with scheduled airline
   service from 1995–99 to 2020–24, against 73% at airports without it. In raw
   counts, airline airports went from 104 to 11 per five years, while other
   airports stayed around 100. Per operation (towered airports, 2009–2025),
   airline airports have 0.6 deer strikes per 10 million operations, against
   2.7 at others.

Caution on point 6: much of the drop at airline airports came before 2004
(halved by 2000–04), so it can't all be credited to the 2004 Part 139
wildlife rule and deer-fencing guidance. Airports were also classified by
whether they have scheduled service *today*.

Possible airport relevance (to develop in the write-up):
- Wildlife control is local: each high-rate airport has its own problem
  species, so habitat management has to be targeted (wetlands and agriculture
  near SMF and SLC, vulture roosts in Florida).
- Fencing and wildlife programs seem to work for deer, and the gap points to
  general-aviation airports, which have no such requirement.

## Tables

### Highest damaging-strike rates, 2016–2025

Towered airports with ≥500,000 operations and ≥10 damaging strikes.

| Airport | State | Operations (M) | Damaging strikes | Per 100k ops | × national | Main species |
|---|---|---|---|---|---|---|
| SMF Sacramento | CA | 1.26 | 133 | 10.58 | 12.0 | Northern pintail, greater white-fronted goose |
| SLC Salt Lake City | UT | 3.25 | 128 | 3.94 | 4.5 | Mallard, northern pintail |
| MCI Kansas City | MO | 1.12 | 43 | 3.85 | 4.4 | Red-tailed hawk, mallard |
| SDF Louisville | KY | 1.71 | 57 | 3.34 | 3.8 | (86% unidentified) |
| OMA Omaha | NE | 0.97 | 32 | 3.29 | 3.7 | (53% unidentified) |
| RSW Fort Myers | FL | 0.88 | 28 | 3.18 | 3.6 | Black vulture, turkey vulture |
| MCO Orlando | FL | 3.54 | 106 | 2.99 | 3.4 | Turkey vulture, black vulture |
| PDX Portland | OR | 2.03 | 53 | 2.62 | 3.0 | Northern pintail, cackling goose |
| FSD Sioux Falls | SD | 0.70 | 18 | 2.57 | 2.9 | Canada goose |
| CMH Columbus | OH | 1.19 | 30 | 2.51 | 2.9 | Canada goose, mourning dove |
| AUS Austin | TX | 2.22 | 54 | 2.44 | 2.8 | Black vulture |
| JFK New York | NY | 4.22 | 102 | 2.42 | 2.8 | Gulls |

### Deer strikes by airport type

| Period | Deer, airline airports | Deer, other airports | Deer per 10k strikes, airline | Deer per 10k strikes, other |
|---|---|---|---|---|
| 1995–1999 | 104 | 135 | 91.8 | 1,055.5 |
| 2000–2004 | 74 | 127 | 43.5 | 747.5 |
| 2005–2009 | 33 | 101 | 16.1 | 601.2 |
| 2010–2014 | 17 | 108 | 6.6 | 500.9 |
| 2015–2019 | 17 | 97 | 5.5 | 327.6 |
| 2020–2024 | 11 | 103 | 3.4 | 288.4 |

## Coverage

Of wildlife strikes 2009–2025 with a damage level: 72% are at towered
airports (a rate can be calculated), 6% at untowered airports and 22% have no
airport recorded. Untowered airports hold 15% of damaging strikes, so the
rankings leave out the airports where strikes are most likely to cause damage.
