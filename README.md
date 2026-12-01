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

The second version was built the same evening:
- the place-first layout;
- city hexagons;
- census districts;
- relief and the land lenses;
- Ceuta and Melilla on the main map;
- the deployment.

The third round, on 1 December 2026, added the Census 2021 lenses (work, education, housing, place of birth) and the income-source and low-income lenses. It was built with Claude Fable 5.2. The same day, with Claude Opus 5.5:
- the general elections of 2023 and 2026, the winner maps and the change between them;
- lens values that load one group at a time;
- nine more demographic lenses and a population pyramid for every municipality;
- search across all 3,392 census districts;
- a one-time notice on phones.

That became version 1.0.0.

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

Hexpaña es un mapa interactivo y bilingüe para explorar España con datos públicos: quién vive dónde, qué edad tiene, cuánto gana y de qué, si tiene trabajo y estudios, cuánta desigualdad hay, cómo son sus hogares y sus viviendas, cómo votó en 2023 y 2026 y cómo es su territorio. Funciona en cuatro niveles que se recorren con el zoom:
- hexágonos de igual superficie para todo el país;
- los 8.132 municipios, con sus cifras oficiales;
- los distritos censales de las ciudades (Arganzuela, Chamberí, Gràcia, Triana…), con sus cifras oficiales y su puesto en la ciudad;
- hexágonos de 1 km² en las grandes ciudades.

Al elegir un municipio aparece su pirámide de población (1 de enero de 2026). Los mapas electorales colorean cada lugar por el partido más votado, más claro cuanto más ajustado el resultado, y el buscador encuentra cualquier municipio o distrito.

Todos los valores se calculan con código reproducible desde las 36.554 secciones censales del INE. Además:
- cada fuente queda registrada con su huella SHA-256;
- un dato que falta se muestra como «sin datos», nunca como cero;
- los nombres de los distritos vienen de OpenStreetMap y solo se usan cuando sus límites coinciden con los del INE.

La idea se inspira en *usaciv* de Andrej Karpathy; el diseño y el código son propios. **Autor:** Jose «Jossi» Fresco Benaim (ORCID [0009-0000-2026-0836](https://orcid.org/0009-0000-2026-0836)). **Mapa:** [hexpana.onrender.com](https://hexpana.onrender.com). La explicación completa está en la página «Acerca de» de la aplicación.

## Licence

Code: MIT (see [`LICENSE`](LICENSE)). The data keeps the licences listed in [Data sources and licences](#data-sources-and-licences).
