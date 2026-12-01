# Hexpaña v0.3: work, education, housing and income sources

Date: 2026-12-01. Status: approved by Jossi ("go with v0.3, census 2021 and income tables"); the calls below marked *Hermes* are mine.

## Why

The map shows who lives where and what they earn, but nothing about work, education or housing, and nothing about where income comes from. Two INE sources fill that at the grain the map already uses, the census section.

## Sources (verified 2026-12-01)

| id | What | Size | Notes |
|---|---|---|---|
| `ine_adrh_fuentes_30825` | Income atlas (ADRH), share of income by source | 326 MB | Same 6-column format as the tables in use. Five sources sum to 100. |
| `ine_adrh_umbrales_30829` | ADRH, share of people below/above relative income thresholds | ~330 MB | 7 columns: adds `Sexo`; only `Total` is read. |
| `ine_censo2021_secciones` | Census 2021, indicators per census section (`C2021_Indicadores.csv`) | 8 MB | 36,333 sections. Fractions with 4 decimals plus counts. |
| `ine_secciones_2021` | Section boundaries at 1 January 2021 | 64 MB | The census file matches this map exactly (36,333 = 36,333 codes). |

## Lenses added (10)

| id | Group | Definition (num / den) | Source |
|---|---|---|---|
| `poverty` | economy | people below 60% of the median income per consumption unit / people | ADRH 2024 |
| `wages` | economy | wage income / gross income | ADRH 2024 |
| `pensions` | economy | pension income / gross income | ADRH 2024 |
| `unempben` | economy | unemployment-benefit income / gross income | ADRH 2024 |
| `unemployment` | work (new) | unemployed / active population | Census 2021 |
| `employment` | work | employed / people aged 16+ | Census 2021 |
| `tertiary` | work | people with higher education / people aged 16+ | Census 2021 |
| `bornabroad` | people | born abroad / people | Census 2021 |
| `nonmain` | housing (new) | dwellings that are not a main home / all dwellings | Census 2021 |
| `renting` | housing | rented main homes / main homes with known tenure | Census 2021 |

Group order in the selector and the profile: people, economy, work, households, housing, land.

## Method

Unchanged rule: every value is `sum(num) / sum(den)` of additive quantities.

**ADRH lenses.** `poverty` is weighted by population, like the other percentages. The three income-source shares are weighted by gross income (population × gross income per person, table 30824), so a place shows the share of all its income that comes from wages, not the mean of its sections' shares. Missing section values are imputed from the municipality, as today. Municipalities and districts show INE's published values.

**Census lenses.** The file gives fractions; the pipeline rebuilds the counts they came from:

- people 16+ = people × (share 16–64 + share 65+)
- active = people 16+ × activity rate; unemployed = active × unemployment rate
- dwellings and households are already counts

Four published decimals keep the rebuilt counts within ±0.1 person for a 2,000-person section.

**A second overlay, from the 2021 map** (*Hermes*). The census sections are those of 2021; the map uses 2025. Matching by code would lose 338 sections (274,092 people) and misplace others, so the 2021 sections get their own geometric overlay:

- **Hexagons and city cells:** 2021 sections are intersected with the hexagons and cells already kept by the 2025 pass, with area shares renormalised per section. No hexagon is added or dropped.
- **Municipalities:** the sum of their 2021 sections, by code. The one municipality created since (48916 Usansolo) has no census data.
- **Districts:** 2021 sections are allocated to the 2025 districts of the same municipality by area, on unsimplified geometry; shares under 1% are treated as digitising noise and dropped. Summing by code would be wrong: 170 of 10,455 district codes cover a different territory in 2025 (43 of them share less than half).

**No imputation for the census.** INE hides every indicator in sections under 100 people: 1,363 sections, 76,354 people (0.16%). They carry no weight. 1,356 small municipalities therefore have no census value and show as no data, never zero.

## Non-goals

- No lazy loading of lens data yet; revisit past ~30 lenses.
- No municipal census tables to fill the small municipalities (a possible follow-up).
- Employment by sector ("yields") stays in the v2 spec, step 4.

## Caveats the UI must state

- Census reference date is 1 January 2021, mid-pandemic: unemployment is high.
- `nonmain` mixes second homes and empty homes; the section file does not separate them.
- `poverty` comes from tax records. It is not the official at-risk-of-poverty rate (living-conditions survey).
- `pensions` and `unempben` have no data in the three Basque provinces (found when the pipeline ran: 252 municipalities with a wage share and no pension share, all in Álava, Gipuzkoa and Bizkaia).
- Years differ by lens: Padrón 2025, ADRH 2024, Census 2021.

## Code layout

- `pipeline/src/spainciv/census.py` (new): read the file, build terms, run the 2021 overlay, return values per kind.
- `allocate.py`: `fixed_cell_shares(sections, cells)`.
- `ine.py`: `read_adrh` accepts tables with extra filter columns (kept only when `Total`).
- `lenses.py`: new `LensDef`s; weight `"gross"`; ADRH loops select lenses by `indicator`, not by level.
- Web: groups `work` and `housing`, strings in ES/EN, About text and table, README.

## As built (2026-12-01)

- Pipeline: 56 s; 96 tests pass. Census: 47,400,798 of 47,400,798 people placed.
- Districts: 3,252 of 3,390 shown districts equal the sum by code; 36 differ by more than one point (the redrawn ones).
- Coverage in municipalities: census lenses 6,775 of 8,132; `poverty` 6,513; `wages` 6,713; `pensions` and `unempben` 6,461.
- Download per full visit grows by about 0.7 MB compressed (the four map files: 3.25 MB to 3.94 MB at Brotli 9).

## Done when

- Pipeline tests pass, including: census population conserved over hexagons, national values equal the direct ratio from the file, a redrawn district gets its value by area and an unchanged one equals the sum by code.
- `meta.json` lists 22 lenses; every new lens has a value in Madrid's hexagons, cells and districts.
- Web build and tests pass; the new lenses render in both languages.
