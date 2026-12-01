# Hexpaña

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24702253.svg)](https://doi.org/10.5281/zenodo.24702253)

**Spain, municipality by municipality, from public data.**
*España, municipio a municipio, con datos públicos.*

**[Open the map → hexpana.onrender.com](https://hexpana.onrender.com)** (in English: [/en](https://hexpana.onrender.com/en)) · Source: [github.com/Jossifresben/spainciv](https://github.com/Jossifresben/spainciv) · Licence: MIT

**Concept, direction and review:** Jose "Jossi" Fresco Benaim · ORCID [0009-0000-2026-0836](https://orcid.org/0009-0000-2026-0836)  
**Code:** Claude Opus 5.5 (Anthropic), in [Claude Code](https://claude.com/claude-code)  
**DOI:** [10.5281/zenodo.24702253](https://doi.org/10.5281/zenodo.24702253)

![Hexpaña: population density of Spain on a mosaic of equal-area hexagons](docs/img/spain-density.jpg)

Hexpaña is an interactive, bilingual (Spanish/English) map for exploring Spain: who lives where, how old they are, what they earn and from what, whether they have work and higher education, how unequal it is, what households and homes look like, how they voted in 2023 and 2026, and what the land is like. Every number is computed by a reproducible pipeline from recorded public sources, and the map shows where each one comes from.

It works at four levels of detail, and you move between them by zooming:

1. **Equal-area hexagons** for the whole country: 5,310 of them, 12.5 km across, each weighing the same on the map.
2. **The 8,132 municipalities**, with their official figures.
3. **Census districts** inside cities (Arganzuela, Chamberí, Gràcia, Triana…): 3,392 of them, with their official figures and their rank within the city.
4. **1 km² city hexagons** in every big city, with district borders and names drawn on top.

![Madrid: net income per person in 1 km² hexagons, with district borders and names](docs/img/madrid-income-districts.jpg)

![The 2026 general election: the winning party in each hexagon, paler where the result was close, with the party legend and Spain's population pyramid](docs/img/winner-2026.jpg)

> **Credit.** The idea of drawing a country as a hex mosaic built only from public data comes from Andrej Karpathy's [usaciv](https://karpathy.ai/usaciv/), which did it for the United States. Hexpaña is an **independent design and implementation**: it uses no code, graphics or data from usaciv, and its look, indicators and method are designed for Spain.

---

## What you can explore

| Group | Lenses | Source | Year | Finest level |
|---|---|---|---|---|
| People | Population density | INE municipal register (table 29005) + census-section boundaries | 2025 | municipality |
| People | Population change 2015–2025 | INE municipal register (29005) | 2015→2025 | municipality |
| People | Average age · Aged 65+ · Under 18 · Foreign nationals | INE Household Income Distribution Atlas, demographics (30832) | 2024 | census section |
| People | Born abroad · Women · Dependency ratio · Ageing index | INE Census 2021, indicators per census section | 2021 | census section |
| People | Men per 100 women aged 20–39 | INE Annual Population Census (68535) | 2026 | municipality |
| Economy | Net income per person | INE Income Atlas (30824) | 2024 | census section |
| Economy | Inequality (Gini) | INE Income Atlas (37677) | 2024 | census section |
| Economy | Low-income population (below 60% of Spain's median) | INE Income Atlas (30829) | 2024 | census section |
| Economy | Wages · Pensions · Unemployment benefits, each as a share of income | INE Income Atlas (30825, weighted with 30824) | 2024 | census section |
| Work and education | Unemployment rate · Employment rate · Higher education · Students · Retired | INE Census 2021, indicators per census section | 2021 | census section |
| Households | Household size · Single-person households | INE Income Atlas, demographics (30832) | 2024 | census section |
| Households | Households of 5 or more · Separated or divorced · Widowed | INE Census 2021, indicators per census section | 2021 | census section |
| Housing | Second and empty homes · Rented homes | INE Census 2021, indicators per census section | 2021 | census section |
| Election 2026 | Winner (shaded by margin) · Turnout · PP · PSOE · Vox · Frente Amplio | Interior Ministry, provisional results report (29 November 2026) | 2026 | municipality; district in Madrid, Barcelona, Sevilla, Bilbao |
| Election 2023 | Winner (shaded by margin) · Turnout · PP · PSOE · Vox · Sumar | Interior Ministry, final results per polling station (23 July 2023) | 2023 | census section |
| Change 2023–2026 | Where the winner changed · Turnout · PP · PSOE · Vox (points) | both of the above | 2023→2026 | municipality; district in those four cities |
| Land | Average elevation · Average slope | Copernicus DEM GLO-90 (90 m) | 2021 release | 90 m pixel |

In the app you can:
- **pick a lens** from the selector above the map;
- **read the legend on the map.** It is a histogram of places that marks Spain's average and the place you selected; hover a bar to highlight the places in that range. On the winner maps it is the list of parties with how many places each won; hover a party to highlight them;
- **click any place.** The panel shows its value, how it compares with Spain and its rank, then a profile of every indicator as a dot against Spain's tick. Click a row to switch lens. Municipalities (and Spain) also show their population pyramid;
- **search** for any municipality or census district: by name (Chamberí, Triana), by city and name, or by city and number for unnamed ones (Málaga distrito 3). Search ignores accents, so `caceres`, `coruna`, `alacant` and `chamberi` all work;
- **switch views:** *Auto* (all four levels), *Hexagons* (big and city hexagons) or *Municipalities* (municipalities and districts);
- **share the URL.** It carries the lens, place, view, language and map position;
- **turn the relief shading** on or off;
- **use it on a phone.** The map takes the screen and the panel becomes a sheet you pull up. On the first visit, a notice suggests a computer for the full experience.

## How it works

```
INE CSVs + census sections ───┐
Interior Ministry results ────┤
Copernicus elevation tiles ───┼─► fetch (sha256 manifest) ─► parse + check ─► equal-area grids ─► section × cell overlay
OpenStreetMap districts ──────┘   ─► allocate additive terms ─► shapes + per-group values (JSON) ─► static web app (MapLibre)
```

1. **Sources with provenance.** `pipeline/src/spainciv/sources.py` registers every input. Each download is cached outside the repository. Its URL, date, size and SHA-256 are recorded in `pipeline/manifest.json`, which the app's About page shows.
2. **Geometry.** Districts, municipalities, provinces and communities are all dissolved from INE's 36,554 census sections (1 January 2025), so codes match the statistics exactly and shared borders stay shared.
3. **Equal-area hexagons.** The hexagons are pointy-top, 12.5 km corner to corner (≈101.5 km²). They are drawn in two Lambert azimuthal equal-area projections, one centred on Spain and one on the Canary Islands, so neither is sheared. Vertices sit on an integer lattice, so neighbours share bit-identical edges.
4. **Allocation by census section, not by municipality.** Every section is intersected exactly with the hexagons. Section indicators (income, age, households) are spread by area. Municipal population is spread by where people actually live, using section populations, not a uniform smear. A hexagon is kept if ≥ 15% of it is land or ≥ 50 people live in it, and every section keeps at least one hexagon. Totals are conserved exactly.
5. **City hexagons.** Every big hexagon with ≥ 100,000 residents is split into 1.25 km hexagons: 83 big hexagons, 47% of the population, 8,207 cells. The cells are clipped to the city region, so it forms one seamless honeycomb. They are allocated from sections like the big ones and add up exactly to the hexagons they replace (`cities.py`).
6. **Districts.**
   - Values are INE's published district figures, with no imputation. Population and density spread the 2025 register by section. Population change does not exist per district, so that lens stays on municipalities.
   - INE numbers districts but doesn't name them, so `osm.py` takes names from OpenStreetMap level-9 boundaries. A name is used only where the two outlines are mutual best matches with an intersection-over-union of at least 0.6. That gives 133 names, including all of Madrid (21), Barcelona (10), Seville (11) and Bilbao (8). The rest show as "district 2".
7. **Relief.**
   - The shaded relief comes from Mapterhorn's open terrain tiles.
   - Elevation and slope are computed in the pipeline from 98 Copernicus GLO-90 tiles (`dem.py`). Each place's land pixels are averaged, weighted by their true area.
   - Ruggedness is measured as the average slope, not the spread of elevations. The spread grows with the size of the place, which would make Spain, municipalities and hexagons incomparable.
8. **Census 2021, from its own section map** (`census.py`).
   - INE publishes the census per section as fractions. The pipeline rebuilds the counts behind them (people aged 16+, active, unemployed, dwellings), so they add up like every other lens.
   - Those sections are the 36,333 of 1 January 2021, not the 2025 ones: 338 of them (274,092 people) no longer exist under the same code. So they get their own overlay onto the hexagons and city cells the 2025 pass kept. All 47,400,798 census residents are placed.
   - Municipalities add up their 2021 sections by code. Districts receive the 2021 sections by the area inside their 2025 outline, because 170 of 10,455 district codes cover a different territory four years later.
   - INE hides every indicator in sections under 100 residents (1,363 sections, 76,354 people). Nothing is imputed, so 1,357 small municipalities show no census data.
9. **General elections** (`elections.py`, `votes.py`).
   - 2026 is read from the Interior Ministry's provisional results report, a 1,898-page PDF that lists every municipality and the districts of seven big cities. Nothing is used until it adds up: in each municipality lists + blank + invalid = voters; the municipalities add up, list by list, to all 52 province pages; the provinces add up to Spain. Regional lists are grouped into national ones as the Ministry does, and the grouping reproduces all 48 national lines of the report exactly.
   - Names are matched to INE codes within each province by spelling; 10 need a rule (accents, articles) or an explicit alias, and the build logs each one. La Vansa i Fórnols (Lleida) was not counted and shows as no data.
   - City districts are paired with our census districts by name, and each pair's electorate must be within −20% / +25% of 2023's. Madrid (21), Barcelona (10), Sevilla (11) and Bilbao (8) pass; Málaga, València and Zaragoza stay at municipality level.
   - 2023 comes from the final results per polling station (fixed-width files), placed by 2023 census section like the 2021 census: 99.86% of the electorate is placed; 47 sections missing from INE's 2023 map count only in their municipality.
   - Shares are of valid votes (lists plus blank), as the Ministry computes them; neither count includes votes cast from abroad. UPN-PP counts with the PP in 2026, and in the change lenses UPN is added to 2023's PP.
   - The winner lenses colour each place by the party with most votes, paler the closer the result (full colour at 20+ points). The party colours were checked with a colour-blindness validator for every pair of parties that border each other on the map more than ten times.
10. **Ratios done right.** Every lens is a numerator over a denominator of quantities that add up (people, households, euros × people). A place's value is Σnum / Σden, never an average of averages. Income-source shares are weighted by euros of gross income, not by residents. Gini, the one non-additive measure, is shown for hexagons as the population-weighted mean of their sections, and the app says so.
11. **Missing is never zero.** INE's suppressed values stay missing. A section without its own Income Atlas value takes its municipality's (the About page counts these). If both are missing, the place is hatched as "no data".
12. **One colour scale on screen.** Each level has its own 2nd–98th-percentile scale. As finer levels fade in, every visible fill blends to the finest level's scale, so a single legend reads the whole screen. The ramps are one blue hue, or red–grey–blue for population change.
13. **Bilingual by construction.** Every visible string lives in `web/src/i18n.ts` and `about-text.ts`, and a test fails if Spanish and English ever differ in keys.

## Data sources and licences

| Data | Publisher | Used for | Licence |
|---|---|---|---|
| Municipal register, table 29005 | INE | population, density, change | Reuse with attribution ("Fuente: INE") |
| Household Income Distribution Atlas, tables 30824, 30825, 30829, 30832, 37677 | INE | income and its sources, low income, Gini, age, nationality, households (sections, districts, municipalities) | Reuse with attribution ("Fuente: INE") |
| Population and Housing Census 2021, indicators per census section | INE | unemployment, employment, education, place of birth, sex, age structure, marital status, households, housing | Reuse with attribution ("Fuente: INE") |
| Annual Population Census, table 68535 (sex, five-year age, nationality, per municipality) | INE | population pyramids, men per 100 women aged 20–39 | Reuse with attribution ("Fuente: INE") |
| Census-section boundaries, 1 Jan 2025 | INE | every boundary on the map | Reuse with attribution ("Fuente: INE") |
| Census-section boundaries, 1 Jan 2021 | INE | placing the Census 2021 sections on the map | Reuse with attribution ("Fuente: INE") |
| Census-section boundaries, 1 Jan 2023 | INE | placing the 2023 election sections on the map | Reuse with attribution ("Fuente: INE") |
| Provisional results report, general election of 29 Nov 2026 (PDF) | Interior Ministry | 2026 election lenses | Reuse with attribution ("Fuente: Ministerio del Interior") |
| Congress results per polling station, 23 Jul 2023 (`02202307_MESA.zip`) | Interior Ministry | 2023 election lenses | Reuse with attribution ("Fuente: Ministerio del Interior") |
| Copernicus DEM GLO-90 (2021 release, via AWS open data) | ESA / Copernicus | elevation and slope | © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA |
| Level-9 administrative boundaries (via Overpass) | OpenStreetMap | district names | ODbL 1.0, © OpenStreetMap contributors |
| Terrain tiles (in the browser) | Mapterhorn | relief shading | open sources, see [mapterhorn.com/attribution](https://mapterhorn.com/attribution) |
| Vector basemap (in the browser) | OpenFreeMap | land, water, place names | © OpenMapTiles, © OpenStreetMap contributors |

## Run it

Requirements: Node ≥ 20 and [uv](https://docs.astral.sh/uv/).

```bash
cd web && npm install && npm run dev        # http://localhost:5173
```

The built data is committed in `web/public/data/`, so the site runs without the pipeline. To rebuild the data, run the command below. The first time it downloads about 3 GB from INE and 330 MB of elevation tiles into `~/.cache/spainciv`; after that it takes about a minute and a half. The two Interior Ministry files must be downloaded once by hand, because the Ministry's sites block scripted downloads; the build says where to put them.

```bash
cd pipeline && uv run python -m spainciv.build
```

Tests:

```bash
cd pipeline && uv run --group dev pytest    # 79 tests, including checks on the built data
cd web && npm test                          # 40 tests
```

## Repository layout

```
pipeline/                    Python data pipeline (uv)
  src/spainciv/              sources, fetch, ine, hexgrid, geometry, allocate, cities, census, elections, votes, pyramid, osm, dem, lenses, export, build
  tests/                     unit tests + checks on the real built data (-m data)
  manifest.json              provenance of every input (URL, date, size, SHA-256)
  dem_tiles.json             the 98 elevation tiles and their hashes
web/                         static site (Vite + TypeScript + MapLibre GL, no UI framework)
  src/                       map, panel, legend, card, profile, search, framing, i18n, about…
  public/data/               built data (committed, so deploys need no pipeline): shapes per layer;
                             v/{group}-{layer}.json lens values, loaded only when a group is used;
                             pyramid/{province}.json population pyramids, loaded on selection
  tests/                     Vitest unit tests
docs/
  superpowers/specs/         design specs and the decisions taken in each round
  superpowers/plans/         implementation plans
  research/                  the original feasibility research
render.yaml                  Render static-site Blueprint (the live deployment)
```

## Deployment

The live site is a static site on [Render](https://render.com), defined in `render.yaml`. It redeploys on every push to `main`. `/` is the Spanish page and `/en` the English one (`en.html`, generated at build time by `web/scripts/postbuild.mjs`), each with its own link-preview metadata and 1200×630 share image (`web/public/og-es.png`, `og-en.png`, rendered by `npm run og` from `web/scripts/og/`). At build time each image gets a content fingerprint in its file name (`og-es-<hash>.png`), so a changed image always has a new URL and link-preview caches such as WhatsApp's fetch it afresh. The map data is served as compressed JSON, and each group of lenses loads only when it is used: the first view transfers about 2.2 MB, and opening every layer and lens about 4.8 MB. `netlify.toml` is kept as an alternative.

## How to cite

Every release is archived on Zenodo. The DOI [10.5281/zenodo.24702253](https://doi.org/10.5281/zenodo.24702253) always points to the latest version; version 1.0.0 has its own DOI, [10.5281/zenodo.24718393](https://doi.org/10.5281/zenodo.24718393) (0.3.0: [10.5281/zenodo.24713169](https://doi.org/10.5281/zenodo.24713169); 0.2.0: [10.5281/zenodo.24702254](https://doi.org/10.5281/zenodo.24702254)). The citation metadata is in [`CITATION.cff`](CITATION.cff), and GitHub's "Cite this repository" button uses it.

> Fresco Benaim, J. (2026). *Hexpaña: Spain as an equal-area hex map built from public data* (version 1.0.0) [software]. Zenodo. https://doi.org/10.5281/zenodo.24702253

## How it was built

Hexpaña was designed and built with [Claude Code](https://claude.com/claude-code) running **Claude Opus 5.5 Extra** (Anthropic), starting from a [feasibility handover](docs/research/2026-11-30-feasibility-handover.md) with no code. The design decisions are recorded in `docs/superpowers/specs/`.

The first version was built in a single session on 30 November 2026. The times below are Madrid time, taken from the session log and git commit timestamps. They are wall-clock times, so they include the time between messages spent reading and replying.

| Time | Milestone |
|---|---|
| 14:29:01 | Session starts; asked to read the handover and plan |
| 15:02:32 | Decision to drop usaciv's source and design our own |
| 15:05:52 | Private repository created (first commit) |
| 15:12:24 | Go-ahead: hexagons that hand over to municipalities; build everything |
| 15:33:02 | Data pipeline done: real INE data built, 61 tests passing (`5fd4cb4`) |
| 15:52:54 | **First ready version**: web app, About page, README, all tests passing, checked in the browser (`79edd9d`) |

| Span | Duration |
|---|---|
| Session start → first ready version | **1 h 23 min 53 s** |
| Go-ahead → first ready version | **40 min 30 s** |
| Claude's working time, session start → first ready version | **47 min 11 s** |

### Later releases

The later releases are timed from the same session log and from the release timestamps on GitHub and Zenodo, in Madrid time. There are two measures:
- **clock time** runs from the first message about a release to the last step of publishing it, when its Zenodo record was created and checked. It includes the time spent reviewing, testing and replying;
- **Claude's working time** adds up only the stretches when Claude was at work: from each message to the end of the reply, including the time commands, downloads and deploys took to run. Time spent waiting for an answer is left out.

A script adds these up from the log, so none of the figures is an estimate.

| Release | From → to | Clock time | Claude's working time | Model |
|---|---|---|---|---|
| 0.2.0 | 30 Nov 21:21 → 1 Dec 01:21 | 4 h 00 min 43 s | **1 h 24 min 52 s** | Claude Opus 5.5 |
| 0.3.0 | 1 Dec 09:57 → 10:55 | 58 min 00 s | **18 min 35 s** | Claude Fable 5.2 |
| 1.0.0 | 1 Dec 11:29 → 14:07 | 2 h 38 min 03 s | **1 h 11 min 12 s** | Claude Opus 5.5 |

- **0.2.0**, the same evening: the place-first layout, city hexagons, census districts, relief and the land lenses, Ceuta and Melilla on the main map, the phone layout, link previews, the deployment and the first Zenodo deposit.
- **0.3.0**, on 1 December: the Census 2021 lenses (work, education, housing, place of birth) and the income-source and low-income lenses.
- **1.0.0**, the same day, in four parts:

| Part of 1.0.0 | Claude's working time (to the minute) |
|---|---|
| The general elections of 2023 and 2026: winner maps, party shares, turnout and the change between them | 42 min |
| Lens values that load one group at a time, nine more demographic lenses, a population pyramid for every municipality, search across all 3,392 census districts | 21 min |
| A one-time notice on phones | 2 min |
| About page and README brought up to date, the release, and the Zenodo record with its image | 6 min |

The elections took 1 h 40 min on the clock, partly because the two Interior Ministry files had to be downloaded by hand: both sites block scripts.

From the first version to 1.0.0, Claude's working time adds up to **3 h 41 min 51 s**.

## Known limitations

- A hexagon's value is a computed allocation, which assumes people are spread evenly within each census section. It is not a measurement.
- Years differ: population is from 2025; income and demographics from 2024; work, education and housing from the Census at 1 January 2021, in the middle of the pandemic; pyramids and the young-men ratio from 2026; elections from 2023 and 2026. 15 municipalities created after 2015 have no population change.
- The census lenses have no data for 1,357 small municipalities: INE hides sections under 100 residents, and nothing is imputed.
- "Second and empty homes" cannot tell the two apart: the section file only separates main homes from the rest.
- Pensions and unemployment benefits as a share of income have no data for the Basque Country.
- "Low-income population" comes from tax records. It is not the official at-risk-of-poverty rate.
- "Foreign nationals" measures nationality (2024); "Born abroad" measures place of birth (2021).
- The 2026 election results are the provisional count; the official result is the one the electoral boards proclaim. They exist per municipality, and per district only in Madrid, Barcelona, Sevilla and Bilbao; elsewhere a city's hexagons all show the city's result.
- UPN-PP counts with the PP in 2026; compared with 2023, UPN is added to 2023's PP. Sumar (2023) and Frente Amplio (2026) are not compared.
- The Copernicus DEM is a surface model: in cities and forests it includes buildings and trees.
- District names cover 133 of 3,392 districts. The rest are numbered, as INE publishes them, and are found in the search by city and number.
- Men per 100 women aged 20–39 swings widely in villages with a handful of young people; read it alongside the population.
- The app is light mode only.

## En español

**España, municipio a municipio, con datos públicos.**

**[Abrir el mapa → hexpana.onrender.com](https://hexpana.onrender.com)** (en inglés: [/en](https://hexpana.onrender.com/en)) · Código: [github.com/Jossifresben/spainciv](https://github.com/Jossifresben/spainciv) · Licencia: MIT · DOI: [10.5281/zenodo.24702253](https://doi.org/10.5281/zenodo.24702253)

**Idea, dirección y revisión:** Jose «Jossi» Fresco Benaim · ORCID [0009-0000-2026-0836](https://orcid.org/0009-0000-2026-0836)  
**Código:** Claude Opus 5.5 (Anthropic), en [Claude Code](https://claude.com/claude-code)

Hexpaña es un mapa interactivo y bilingüe (castellano e inglés) para explorar España con datos públicos: quién vive dónde, qué edad tiene, cuánto gana y de qué, si tiene trabajo y estudios, cuánta desigualdad hay, cómo son sus hogares y sus viviendas, cómo votó en 2023 y 2026 y cómo es su territorio. Cada cifra la calcula código reproducible a partir de fuentes públicas registradas, y el mapa dice de dónde sale cada una.

Funciona a cuatro escalas, y se pasa de una a otra con el zoom:

1. **Hexágonos de igual superficie** para todo el país: 5.310, de 12,5 km de vértice a vértice. Todos pesan lo mismo en el mapa, así que un término municipal enorme y casi vacío no domina la imagen.
2. **Los 8.132 municipios**, con sus cifras oficiales.
3. **Los distritos censales** de las ciudades (Arganzuela, Chamberí, Gràcia, Triana…): 3.392, con sus cifras oficiales y su puesto dentro de la ciudad.
4. **Hexágonos de 1 km²** en todas las grandes ciudades, con los bordes y los nombres de los distritos encima.

> **De dónde viene la idea.** Dibujar un país como un mosaico de hexágonos hecho solo con datos públicos es idea de [usaciv](https://karpathy.ai/usaciv/), de Andrej Karpathy, que lo hizo con Estados Unidos. Hexpaña es un diseño y una implementación independientes: no usa código, gráficos ni datos de usaciv, y su aspecto, sus indicadores y su método están pensados para España.

### Qué se puede explorar

| Grupo | Indicadores | Fuente | Año | Nivel más fino |
|---|---|---|---|---|
| Población | Densidad de población | Padrón municipal del INE (tabla 29005) y cartografía de secciones censales | 2025 | municipio |
| Población | Cambio de población 2015–2025 | Padrón municipal (29005) | 2015→2025 | municipio |
| Población | Edad media · Mayores de 65 años · Menores de 18 · Población extranjera | Atlas de Distribución de Renta de los Hogares del INE, indicadores demográficos (30832) | 2024 | sección censal |
| Población | Nacidos en el extranjero · Mujeres · Tasa de dependencia · Índice de envejecimiento | Censo de Población y Viviendas 2021, indicadores por sección | 2021 | sección censal |
| Población | Hombres por cada 100 mujeres de 20 a 39 años | Censo anual de población (68535) | 2026 | municipio |
| Economía | Renta neta por persona | Atlas de Renta (30824) | 2024 | sección censal |
| Economía | Desigualdad (Gini) | Atlas de Renta (37677) | 2024 | sección censal |
| Economía | Población con renta baja (por debajo del 60 % de la mediana de España) | Atlas de Renta (30829) | 2024 | sección censal |
| Economía | Salarios · Pensiones · Prestaciones por desempleo, cada uno como parte de la renta | Atlas de Renta (30825, ponderado con 30824) | 2024 | sección censal |
| Trabajo y estudios | Tasa de paro · Tasa de empleo · Estudios superiores · Estudiantes · Jubilados | Censo 2021, indicadores por sección | 2021 | sección censal |
| Hogares | Tamaño del hogar · Hogares unipersonales | Atlas de Renta, indicadores demográficos (30832) | 2024 | sección censal |
| Hogares | Hogares de 5 o más personas · Separados o divorciados · Viudos y viudas | Censo 2021, indicadores por sección | 2021 | sección censal |
| Vivienda | Viviendas secundarias y vacías · Viviendas en alquiler | Censo 2021, indicadores por sección | 2021 | sección censal |
| Elecciones 2026 | Ganador (con un tono según la ventaja) · Participación · PP · PSOE · Vox · Frente Amplio | Ministerio del Interior, informe de resultados provisionales del 29 de noviembre de 2026 | 2026 | municipio; distrito en Madrid, Barcelona, Sevilla y Bilbao |
| Elecciones 2023 | Ganador (con un tono según la ventaja) · Participación · PP · PSOE · Vox · Sumar | Ministerio del Interior, resultados definitivos por mesa del 23 de julio de 2023 | 2023 | sección censal |
| Cambio 2023–2026 | Dónde cambió el ganador · Participación · PP · PSOE · Vox (en puntos) | las dos anteriores | 2023→2026 | municipio; distrito en esas cuatro ciudades |
| Territorio | Altitud media · Pendiente media | Copernicus DEM GLO-90 (píxeles de 90 m) | edición de 2021 | píxel de 90 m |

Cada municipio, y España entera, tiene además su **pirámide de población** a 1 de enero de 2026, del Censo anual de población del INE.

En la aplicación se puede:
- **elegir un indicador** en el selector que hay sobre el mapa;
- **leer la leyenda del mapa.** Es un histograma de los lugares que marca la media de España y el lugar elegido; al pasar el cursor por una barra se resaltan los lugares de ese tramo. En los mapas de ganadores, la leyenda es la lista de partidos con cuántos lugares gana cada uno, y al pasar el cursor por un partido se resaltan;
- **tocar cualquier lugar.** El panel muestra su valor, cómo queda frente a España y su puesto, y después su perfil: cada indicador como un punto frente a la marca de España. Al tocar una fila se cambia de indicador. Los municipios, y España, muestran también su pirámide de población;
- **buscar** cualquier municipio o distrito censal: por su nombre (Chamberí, Triana), por ciudad y nombre o, si no tiene nombre, por ciudad y número («Málaga distrito 3»). El buscador no distingue tildes: `caceres`, `coruna`, `alacant` y `chamberi` funcionan;
- **cambiar de vista:** *Auto* (las cuatro escalas), *Hexágonos* (los grandes y los urbanos) o *Municipios* (municipios y distritos);
- **compartir el enlace.** Lleva el indicador, el lugar, la vista, el idioma y la posición del mapa;
- **encender o apagar el sombreado del relieve**;
- **usarlo en el móvil.** El mapa ocupa la pantalla y el panel es una hoja que se desliza hacia arriba. En la primera visita, un aviso sugiere un ordenador para verlo con más comodidad.

### Cómo funciona

1. **Fuentes con procedencia.** `pipeline/src/spainciv/sources.py` registra cada entrada. Cada descarga se guarda fuera del repositorio, y su dirección, fecha, tamaño y huella SHA-256 quedan en `pipeline/manifest.json`, que la página «Acerca de» muestra.
2. **Geometría.** Distritos, municipios, provincias y comunidades se obtienen uniendo las 36.554 secciones censales del INE a 1 de enero de 2025, así que los códigos coinciden con las estadísticas y los bordes compartidos siguen siendo compartidos.
3. **Hexágonos de igual superficie.** Miden 12,5 km de vértice a vértice (unos 101,5 km²) y se trazan en dos proyecciones acimutales de Lambert de áreas iguales, una centrada en España y otra en Canarias, para que ninguno se deforme. Los vértices caen en una retícula entera, así que los vecinos comparten bordes idénticos.
4. **Reparto por sección censal, no por municipio.** Cada sección se cruza con los hexágonos. Los indicadores por sección (renta, edad, hogares) se reparten por superficie. La población municipal se reparte según dónde vive de verdad la gente, con la población de cada sección, y no de manera uniforme. Un hexágono se conserva si al menos el 15 % es tierra o viven en él 50 personas o más, y cada sección conserva al menos un hexágono. Los totales se conservan sin pérdida.
5. **Hexágonos urbanos.** Cada hexágono grande con 100.000 habitantes o más se divide en hexágonos de 1,25 km: 83 hexágonos grandes, el 47 % de la población, 8.207 celdas. Las celdas se recortan a la región urbana, que queda como un solo panal continuo, y suman lo mismo que el hexágono que sustituyen (`cities.py`).
6. **Distritos.** Sus valores son las cifras que publica el INE por distrito, sin imputar nada. La población y la densidad reparten el Padrón 2025 por secciones; el cambio de población no existe por distrito. El INE numera los distritos pero no los nombra, así que `osm.py` toma los nombres de los límites de nivel 9 de OpenStreetMap. Un nombre solo se usa cuando los dos contornos son el mejor par el uno del otro y coinciden al menos en un 60 % (intersección sobre unión). Salen 133 nombres, entre ellos todos los de Madrid (21), Barcelona (10), Sevilla (11) y Bilbao (8); el resto aparece como «distrito 2».
7. **Relieve.** El sombreado viene de las teselas abiertas de Mapterhorn. La altitud y la pendiente se calculan en el programa a partir de 98 teselas de Copernicus GLO-90 (`dem.py`): en cada lugar se promedian los píxeles de tierra, ponderados por su superficie real. Lo accidentado se mide con la pendiente media y no con la dispersión de altitudes, que crece con el tamaño del lugar y haría incomparables España, un municipio y un hexágono.
8. **Censo 2021, desde su propia cartografía** (`census.py`). El INE publica el Censo por sección en forma de proporciones; el programa reconstruye las cantidades que hay detrás (personas de 16 años o más, activos, parados, viviendas) para poder sumarlas como el resto. Esas secciones son las 36.333 del 1 de enero de 2021 y no las de 2025: 338 de ellas (274.092 personas) ya no existen con el mismo código, así que se superponen aparte sobre los mismos hexágonos y celdas. Se colocan los 47.400.798 residentes del Censo. Cada municipio suma sus secciones de 2021 por código, y cada distrito recibe las secciones de 2021 según la superficie que cae dentro de su contorno de 2025, porque 170 de los 10.455 códigos de distrito cubren otro territorio cuatro años después. El INE oculta todos los indicadores de las secciones con menos de 100 habitantes (1.363 secciones, 76.354 personas); no se imputa nada, así que 1.357 municipios pequeños aparecen sin datos del Censo.
9. **Elecciones generales** (`elections.py`, `votes.py`). El 29 de noviembre de 2026 se lee del informe de resultados provisionales del Ministerio del Interior, un PDF de 1.898 páginas con todos los municipios y los distritos de siete grandes ciudades. Nada se usa hasta que cuadra: en cada municipio, candidaturas + blancos + nulos = votantes; los municipios suman, lista a lista, las 52 páginas provinciales; y las provincias suman España. Las listas regionales se agrupan en nacionales como lo hace el Ministerio, y la agrupación reproduce las 48 líneas nacionales del informe. Los nombres se emparejan con los códigos del INE dentro de cada provincia; diez necesitan una regla (tildes, artículos) o un alias explícito, y el programa los anota todos. La Vansa i Fórnols (Lleida) no se escrutó y aparece sin datos. Los distritos de cada ciudad se emparejan por nombre con los distritos censales, y el censo electoral de cada par tiene que estar entre −20 % y +25 % del de 2023: pasan Madrid (21), Barcelona (10), Sevilla (11) y Bilbao (8); Málaga, València y Zaragoza se quedan por municipio. El 23 de julio de 2023 sale de los resultados definitivos por mesa, colocados por sección censal de 2023 como el Censo: se coloca el 99,86 % del censo electoral. Los porcentajes son sobre voto válido (candidaturas y blancos), como los calcula el Ministerio, y ninguno de los dos recuentos incluye el voto desde el extranjero. UPN-PP cuenta con el PP en 2026; al compararlo con 2023, UPN se suma al PP de 2023. Los mapas de ganadores colorean cada lugar por el partido más votado, más claro cuanto más ajustado el resultado y pleno a partir de 20 puntos de ventaja. Los colores de los partidos se comprobaron con un validador de daltonismo en cada par de partidos que se tocan más de diez veces en el mapa.
10. **Pirámides de población** (`pyramid.py`). Vienen del Censo anual de población del INE (tabla 68535) a 1 de enero de 2026: los 8.132 municipios por sexo, grupos de edad de cinco años y nacionalidad, sin ningún dato oculto. Se escribe un archivo por provincia, que la aplicación descarga al elegir un municipio de esa provincia.
11. **Cuentas correctas.** Cada indicador es el cociente de dos cantidades que se pueden sumar (personas, hogares, euros). El valor de un lugar es la suma de los numeradores entre la suma de los denominadores, nunca una media de medias. El peso de los salarios, las pensiones y las prestaciones en la renta se pondera por los euros de renta bruta, no por los habitantes. El Gini, la única medida que no se puede sumar, se muestra en los hexágonos como la media de sus secciones ponderada por población, y la aplicación lo dice.
12. **Lo que falta nunca es cero.** Los datos que oculta el INE siguen ausentes. Una sección sin valor propio del Atlas de Renta toma el de su municipio (la página «Acerca de» cuenta cuántas); si también falta, el lugar aparece rayado como «sin datos».
13. **Una sola escala de color en pantalla.** Cada nivel tiene su escala, del percentil 2 al 98. Cuando aparecen los niveles más finos, todo lo visible pasa a la escala del más fino, así que una sola leyenda sirve para toda la pantalla. Las rampas son de un solo azul, o rojo, gris y azul para los cambios.
14. **Se descarga lo que se usa.** Los valores de cada grupo de indicadores están en su propio archivo y se descargan la primera vez que se usan: la primera vista pesa unos 2,2 MB, y abrir todas las capas e indicadores, unos 4,8 MB.
15. **Bilingüe desde el principio.** Todo el texto visible está en `web/src/i18n.ts` y `about-text.ts`, y una prueba falla si el castellano y el inglés no tienen las mismas claves.

### Fuentes y licencias

| Datos | Quién los publica | Para qué | Licencia |
|---|---|---|---|
| Padrón municipal, tabla 29005 | INE | población, densidad, cambio | Reutilización citando «Fuente: INE» |
| Atlas de Distribución de Renta de los Hogares, tablas 30824, 30825, 30829, 30832 y 37677 | INE | renta y sus fuentes, renta baja, Gini, edad, nacionalidad, hogares | Reutilización citando «Fuente: INE» |
| Censo de Población y Viviendas 2021, indicadores por sección | INE | trabajo, estudios, lugar de nacimiento, sexo, estructura por edad, estado civil, hogares, vivienda | Reutilización citando «Fuente: INE» |
| Censo anual de población, tabla 68535 | INE | pirámides, hombres por cada 100 mujeres de 20 a 39 años | Reutilización citando «Fuente: INE» |
| Cartografía de secciones censales a 1 de enero de 2021, 2023 y 2025 | INE | todos los límites del mapa y la colocación del Censo y de 2023 | Reutilización citando «Fuente: INE» |
| Informe de resultados provisionales del 29 de noviembre de 2026 (PDF) | Ministerio del Interior | elecciones 2026 | Reutilización citando «Fuente: Ministerio del Interior» |
| Resultados al Congreso por mesa del 23 de julio de 2023 (`02202307_MESA.zip`) | Ministerio del Interior | elecciones 2023 | Reutilización citando «Fuente: Ministerio del Interior» |
| Copernicus DEM GLO-90 (edición de 2021) | ESA / Copernicus | altitud y pendiente | © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, proporcionado bajo COPERNICUS por la Unión Europea y la ESA |
| Límites administrativos de nivel 9 | OpenStreetMap | nombres de los distritos | ODbL 1.0, © colaboradores de OpenStreetMap |
| Teselas de relieve (en el navegador) | Mapterhorn | sombreado del relieve | fuentes abiertas, ver [mapterhorn.com/attribution](https://mapterhorn.com/attribution) |
| Mapa base (en el navegador) | OpenFreeMap | tierra, agua, topónimos | © OpenMapTiles, © colaboradores de OpenStreetMap |

### Cómo ejecutarlo

Hace falta Node 20 o posterior y [uv](https://docs.astral.sh/uv/).

```bash
cd web && npm install && npm run dev        # http://localhost:5173
```

Los datos ya construidos están en `web/public/data/`, así que la web funciona sin el programa de datos. Para volver a construirlos:

```bash
cd pipeline && uv run python -m spainciv.build
```

La primera vez descarga unos 3 GB del INE y 330 MB de teselas de altitud en `~/.cache/spainciv`; después tarda alrededor de minuto y medio. Los dos archivos del Ministerio del Interior hay que bajarlos una vez a mano, porque sus webs no admiten descargas automáticas; el programa dice dónde ponerlos.

### Cómo citar

Cada versión queda archivada en Zenodo. El DOI [10.5281/zenodo.24702253](https://doi.org/10.5281/zenodo.24702253) apunta siempre a la última; la versión 1.0.0 tiene el suyo, [10.5281/zenodo.24718393](https://doi.org/10.5281/zenodo.24718393).

> Fresco Benaim, J. (2026). *Hexpaña: España en un mapa hexagonal de igual superficie con datos públicos* (versión 1.0.0) [software]. Zenodo. https://doi.org/10.5281/zenodo.24702253

### Cómo se hizo

Hexpaña se diseñó y se construyó con [Claude Code](https://claude.com/claude-code) y **Claude Opus 5.5 Extra** (Anthropic), a partir de un [estudio de viabilidad](docs/research/2026-11-30-feasibility-handover.md) sin una línea de código. Las decisiones de diseño están en `docs/superpowers/specs/`.

La primera versión se hizo en una sola sesión el 30 de noviembre de 2026: **1 h 23 min 53 s** desde el inicio de la sesión hasta la primera versión lista (40 min 30 s desde la luz verde), de los que Claude trabajó 47 min 11 s.

Las versiones siguientes se miden con el mismo registro de la sesión y con las horas de publicación en GitHub y Zenodo, en hora de Madrid. Hay dos medidas:
- el **tiempo de reloj** va del primer mensaje sobre una versión hasta el último paso de su publicación, con el registro de Zenodo creado y comprobado. Incluye el tiempo de revisar, probar y responder;
- el **trabajo de Claude** suma solo los tramos en que Claude trabajaba: de cada mensaje al final de su respuesta, con lo que tardaron en correr los comandos, las descargas y los despliegues. La espera de una respuesta queda fuera.

Las sumas las hace un script a partir del registro, así que ninguna cifra es una estimación.

| Versión | Desde → hasta | Tiempo de reloj | Trabajo de Claude | Modelo |
|---|---|---|---|---|
| 0.2.0 | 30 nov 21:21 → 1 dic 01:21 | 4 h 00 min 43 s | **1 h 24 min 52 s** | Claude Opus 5.5 |
| 0.3.0 | 1 dic 09:57 → 10:55 | 58 min 00 s | **18 min 35 s** | Claude Fable 5.2 |
| 1.0.0 | 1 dic 11:29 → 14:07 | 2 h 38 min 03 s | **1 h 11 min 12 s** | Claude Opus 5.5 |

- **0.2.0**, esa misma noche: la ficha centrada en el lugar, los hexágonos urbanos, los distritos, el relieve y los indicadores del terreno, Ceuta y Melilla en el mapa principal, el diseño para móviles, las vistas previas de los enlaces, la publicación en la web y el primer depósito en Zenodo.
- **0.3.0**, el 1 de diciembre: los indicadores del Censo 2021 (trabajo, estudios, vivienda, lugar de nacimiento) y los de las fuentes de la renta y la renta baja.
- **1.0.0**, ese mismo día, en cuatro partes:

| Parte de la 1.0.0 | Trabajo de Claude (al minuto) |
|---|---|
| Las elecciones generales de 2023 y 2026: mapas de ganadores, voto por partido, participación y cambio | 42 min |
| La descarga de los valores por grupos, nueve indicadores demográficos más, una pirámide de población por municipio y la búsqueda en los 3.392 distritos censales | 21 min |
| El aviso para móviles | 2 min |
| La página «Acerca de» y el README al día, la publicación y el registro de Zenodo con su imagen | 6 min |

Las elecciones llevaron 1 h 40 min de reloj, en parte porque los dos archivos del Ministerio del Interior hubo que descargarlos a mano: los dos sitios bloquean los scripts.

De la primera versión a la 1.0.0, el trabajo de Claude suma **3 h 41 min 51 s**.

### Limitaciones

- El valor de un hexágono es un reparto calculado, no una medición: supone que la gente se reparte por igual dentro de cada sección censal.
- Los años no coinciden: la población es de 2025; la renta y la demografía, de 2024; el trabajo, los estudios y la vivienda, del Censo a 1 de enero de 2021, en plena pandemia; las pirámides y la proporción de hombres jóvenes, de 2026; las elecciones, de 2023 y 2026. Quince municipios creados después de 2015 no tienen cambio de población.
- Los indicadores del Censo no tienen datos en 1.357 municipios pequeños: el INE oculta las secciones de menos de 100 habitantes y no se imputa nada.
- «Viviendas secundarias y vacías» no distingue unas de otras: el archivo por sección solo separa las viviendas principales del resto.
- Las pensiones y las prestaciones por desempleo como parte de la renta no tienen datos en el País Vasco.
- La «población con renta baja» sale de datos tributarios; no equivale a la tasa oficial de riesgo de pobreza.
- «Población extranjera» mide la nacionalidad (2024); «Nacidos en el extranjero», el lugar de nacimiento (2021).
- Los resultados de 2026 son el recuento provisional; el oficial es el que proclaman las juntas electorales. Existen por municipio, y por distrito solo en Madrid, Barcelona, Sevilla y Bilbao; en el resto, todos los hexágonos de una ciudad muestran el resultado de la ciudad.
- UPN-PP cuenta con el PP en 2026; al compararlo con 2023, UPN se suma al PP de 2023. Sumar (2023) y el Frente Amplio (2026) no se comparan.
- Los hombres por cada 100 mujeres de 20 a 39 años oscilan mucho en pueblos con pocos jóvenes; conviene leerlo junto a la población.
- El modelo Copernicus es de superficie: en ciudades y bosques incluye edificios y árboles.
- Los nombres de distrito cubren 133 de los 3.392 distritos. El resto va numerado, como lo publica el INE, y se encuentra en el buscador por ciudad y número.
- La aplicación solo tiene modo claro.

## Licence

Code: MIT (see [`LICENSE`](LICENSE)). The data keeps the licences listed in [Data sources and licences](#data-sources-and-licences).
