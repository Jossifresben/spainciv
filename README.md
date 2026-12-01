# Hexpaña

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24702253.svg)](https://doi.org/10.5281/zenodo.24702253)

**Spain, municipality by municipality, from public data.**
*España, municipio a municipio, con datos públicos.*

**[Open the map → hexpana.onrender.com](https://hexpana.onrender.com)** (in English: [/en](https://hexpana.onrender.com/en)) · Source: [github.com/Jossifresben/spainciv](https://github.com/Jossifresben/spainciv) · Licence: MIT

**Concept, direction and review:** Jose "Jossi" Fresco Benaim · ORCID [0009-0000-2026-0836](https://orcid.org/0009-0000-2026-0836)  
**Code:** Claude Opus 5.5 (Anthropic), in [Claude Code](https://claude.com/claude-code)  
**DOI:** [10.5281/zenodo.24702253](https://doi.org/10.5281/zenodo.24702253)

![Hexpaña: population density of Spain on a mosaic of equal-area hexagons](docs/img/spain-density.jpg)

Hexpaña is an interactive, bilingual (Spanish/English) map for exploring Spain: who lives where, how old they are, what they earn, how unequal it is, what households look like, and what the land is like. Every number is computed by a reproducible pipeline from recorded public sources, and the map shows where each one comes from.

It works at four levels of detail, and you move between them by zooming:

1. **Equal-area hexagons** for the whole country: 5,310 of them, 12.5 km across, each weighing the same on the map.
2. **The 8,132 municipalities**, with their official figures.
3. **Census districts** inside cities (Arganzuela, Chamberí, Gràcia, Triana…): 3,392 of them, with their official figures and their rank within the city.
4. **1 km² city hexagons** in every big city, with district borders and names drawn on top.

![Madrid: net income per person in 1 km² hexagons, with district borders and names](docs/img/madrid-income-districts.jpg)

> **Credit.** The idea of drawing a country as a hex mosaic built only from public data comes from Andrej Karpathy's [usaciv](https://karpathy.ai/usaciv/), which did it for the United States. Hexpaña is an **independent design and implementation**: it uses no code, graphics or data from usaciv, and its look, indicators and method are designed for Spain.

---

## What you can explore

| Group | Lenses | Source | Year | Finest level |
|---|---|---|---|---|
| People | Population density | INE municipal register (table 29005) + census-section boundaries | 2025 | municipality |
| People | Population change 2015–2025 | INE municipal register (29005) | 2015→2025 | municipality |
| People | Average age · Aged 65+ · Under 18 · Foreign nationals | INE Household Income Distribution Atlas, demographics (30832) | 2024 | census section |
| Economy | Net income per person | INE Income Atlas (30824) | 2024 | census section |
| Economy | Inequality (Gini) | INE Income Atlas (37677) | 2024 | census section |
| Households | Household size · Single-person households | INE Income Atlas, demographics (30832) | 2024 | census section |
| Land | Average elevation · Average slope | Copernicus DEM GLO-90 (90 m) | 2021 release | 90 m pixel |

In the app you can:
- **pick a lens** from the selector above the map;
- **read the legend on the map.** It is a histogram of places that marks Spain's average and the place you selected. Hover a bar to highlight the places in that range;
- **click any place.** The panel shows its value, how it compares with Spain and its rank, then a profile of every indicator as a dot against Spain's tick. Click a row to switch lens;
- **switch views:** *Auto* (all four levels), *Hexagons* (big and city hexagons) or *Municipalities* (municipalities and districts);
- **search** municipalities and named districts. Search ignores accents, so `caceres`, `coruna`, `alacant` and `chamberi` all work;
- **share the URL.** It carries the lens, place, view, language and map position;
- **turn the relief shading** on or off.

## How it works

```
INE CSVs + census sections ─┐
Copernicus elevation tiles ─┼─► fetch (sha256 manifest) ─► parse ─► equal-area grids ─► section × cell overlay
OpenStreetMap districts ────┘        ─► allocate additive terms ─► GeoJSON/JSON ─► static web app (MapLibre)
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
8. **Ratios done right.** Every lens is a numerator over a denominator of quantities that add up (people, households, euros × people). A place's value is Σnum / Σden, never an average of averages. Gini, the one non-additive measure, is shown for hexagons as the population-weighted mean of their sections, and the app says so.
9. **Missing is never zero.** INE's suppressed values stay missing. A section without its own value takes its municipality's (the About page counts these). If both are missing, the place is hatched as "no data".
10. **One colour scale on screen.** Each level has its own 2nd–98th-percentile scale. As finer levels fade in, every visible fill blends to the finest level's scale, so a single legend reads the whole screen. The ramps are one blue hue, or red–grey–blue for population change.
11. **Bilingual by construction.** Every visible string lives in `web/src/i18n.ts` and `about-text.ts`, and a test fails if Spanish and English ever differ in keys.

## Data sources and licences

| Data | Publisher | Used for | Licence |
|---|---|---|---|
| Municipal register, table 29005 | INE | population, density, change | Reuse with attribution ("Fuente: INE") |
| Household Income Distribution Atlas, tables 30824, 30832, 37677 | INE | income, Gini, age, nationality, households (sections, districts, municipalities) | Reuse with attribution ("Fuente: INE") |
| Census-section boundaries, 1 Jan 2025 | INE | every boundary on the map | Reuse with attribution ("Fuente: INE") |
| Copernicus DEM GLO-90 (2021 release, via AWS open data) | ESA / Copernicus | elevation and slope | © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA |
| Level-9 administrative boundaries (via Overpass) | OpenStreetMap | district names | ODbL 1.0, © OpenStreetMap contributors |
| Terrain tiles (in the browser) | Mapterhorn | relief shading | open sources, see [mapterhorn.com/attribution](https://mapterhorn.com/attribution) |
| Vector basemap (in the browser) | OpenFreeMap | land, water, place names | © OpenMapTiles, © OpenStreetMap contributors |

## Run it

Requirements: Node ≥ 20 and [uv](https://docs.astral.sh/uv/).

```bash
cd web && npm install && npm run dev        # http://localhost:5173
```

The built data is committed in `web/public/data/`, so the site runs without the pipeline. To rebuild the data, run the command below. The first time it downloads about 1 GB from INE and 330 MB of elevation tiles into `~/.cache/spainciv`; after that it takes about 30 s.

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
  src/spainciv/              sources, fetch, ine, hexgrid, geometry, allocate, cities, osm, dem, lenses, export, build
  tests/                     unit tests + checks on the real built data (-m data)
  manifest.json              provenance of every input (URL, date, size, SHA-256)
  dem_tiles.json             the 98 elevation tiles and their hashes
web/                         static site (Vite + TypeScript + MapLibre GL, no UI framework)
  src/                       map, panel, legend, card, profile, search, framing, i18n, about…
  public/data/               built data (committed, so deploys need no pipeline)
  tests/                     Vitest unit tests
docs/
  superpowers/specs/         design specs (v1, v2)
  superpowers/plans/         implementation plans
  research/                  the original feasibility research
render.yaml                  Render static-site Blueprint (the live deployment)
```

## Deployment

The live site is a static site on [Render](https://render.com), defined in `render.yaml`. It redeploys on every push to `main`. `/` is the Spanish page and `/en` the English one (`en.html`, generated at build time by `web/scripts/postbuild.mjs`), each with its own link-preview metadata and 1200×630 share image (`web/public/og-es.png`, `og-en.png`, rendered by `npm run og` from `web/scripts/og/`). At build time each image gets a content fingerprint in its file name (`og-es-<hash>.png`), so a changed image always has a new URL and link-preview caches such as WhatsApp's fetch it afresh. The map data is served as compressed JSON: a full visit transfers about 4.4 MB. `netlify.toml` is kept as an alternative.

## How to cite

Every release is archived on Zenodo. The DOI [10.5281/zenodo.24702253](https://doi.org/10.5281/zenodo.24702253) always points to the latest version; version 0.2.0 has its own DOI, [10.5281/zenodo.24702254](https://doi.org/10.5281/zenodo.24702254). The citation metadata is in [`CITATION.cff`](CITATION.cff), and GitHub's "Cite this repository" button uses it.

> Fresco Benaim, J. (2026). *Hexpaña: Spain as an equal-area hex map built from public data* (version 0.2.0) [software]. Zenodo. https://doi.org/10.5281/zenodo.24702253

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

## Known limitations

- A hexagon's value is a computed allocation, which assumes people are spread evenly within each census section. It is not a measurement.
- Years differ: population is from 2025; income and demographics from 2024. 15 municipalities created after 2015 have no population change.
- "Foreign nationals" measures nationality, not place of birth.
- The Copernicus DEM is a surface model: in cities and forests it includes buildings and trees.
- District names cover 133 of 3,392 districts. The rest are numbered, as INE publishes them.
- The app is light mode only.

## En español

Hexpaña es un mapa interactivo y bilingüe para explorar España con datos públicos: quién vive dónde, qué edad tiene, cuánto gana, cuánta desigualdad hay, cómo son sus hogares y cómo es su territorio. Funciona en cuatro niveles que se recorren con el zoom:
- hexágonos de igual superficie para todo el país;
- los 8.132 municipios, con sus cifras oficiales;
- los distritos censales de las ciudades (Arganzuela, Chamberí, Gràcia, Triana…), con sus cifras oficiales y su puesto en la ciudad;
- hexágonos de 1 km² en las grandes ciudades.

Todos los valores se calculan con código reproducible desde las 36.554 secciones censales del INE. Además:
- cada fuente queda registrada con su huella SHA-256;
- un dato que falta se muestra como «sin datos», nunca como cero;
- los nombres de los distritos vienen de OpenStreetMap y solo se usan cuando sus límites coinciden con los del INE.

La idea se inspira en *usaciv* de Andrej Karpathy; el diseño y el código son propios. **Autor:** Jose «Jossi» Fresco Benaim (ORCID [0009-0000-2026-0836](https://orcid.org/0009-0000-2026-0836)). **Mapa:** [hexpana.onrender.com](https://hexpana.onrender.com). La explicación completa está en la página «Acerca de» de la aplicación.

## Licence

Code: MIT (see [`LICENSE`](LICENSE)). The data keeps the licences listed in [Data sources and licences](#data-sources-and-licences).
