# Hexpaña

**Spain, municipality by municipality, from public data.**
*España, municipio a municipio, con datos públicos.*

Hexpaña is an interactive, bilingual (ES/EN) map for exploring Spain: who lives where, how old they are, what they earn, how unequal it is, and what households look like. Zoomed out, the country is a mosaic of equal-area hexagons. Zoom in, and the map hands off to all 8,132 municipalities with their exact official figures; zoom into a city and its census districts appear (Arganzuela, Chamberí…) with their official figures; zoom further into a big city and it splits into 1 km² hexagons, with district borders and names drawn on top. Ceuta and Melilla are on the main map, with their own jump button. Every number traces back to a recorded INE source.

> **Credit.** The idea of drawing a country as a hex mosaic built only from public data comes from Andrej Karpathy's [usaciv](https://karpathy.ai/usaciv/), which did it for the United States. Hexpaña is an **independent design and implementation**: it uses no code, graphics or data from usaciv, and its look, indicators and method are designed for Spain.

---

## What you can see

| Group | Lens | Source (INE) | Year | Finest level |
|---|---|---|---|---|
| People | Population density | Padrón (table 29005) + section boundaries | 2025 | municipality |
| People | Population change 2015–2025 | Padrón (29005) | 2015→2025 | municipality |
| People | Average age · Aged 65+ · Under 18 · Foreign nationals | Income Atlas, demographics (30832) | 2024 | census section |
| Economy | Net income per person | Income Atlas (30824) | 2024 | census section |
| Economy | Inequality (Gini) | Income Atlas (37677) | 2024 | census section |
| Households | Household size · Single-person households | Income Atlas, demographics (30832) | 2024 | census section |
| Districts | Every section lens, plus density, for 3,392 census districts in 1,068 multi-district municipalities | Income Atlas district rows; names from OpenStreetMap | 2024 | census district |
| Land | Average elevation · Average slope | Copernicus DEM GLO-90 (90 m pixels), not INE | 2021 release | pixel (area-weighted per place) |

What you can do in the app:
- pick a lens from the selector above the map;
- read the legend on the map: a histogram of places that marks Spain's average and the selected place; hover it to highlight the places in that range;
- click any hexagon or municipality: the panel opens with its value, comparison with Spain and rank, then its profile, where every indicator is a dot against Spain's tick (click a row to switch lens);
- with nothing selected, the panel shows Spain's own figures and the highest and lowest towns;
- search a municipality (accent-insensitive: `caceres`, `coruna` and `alacant` all work);
- share the URL, which carries lens, place, view, language and map position.

## How it works (the solution)

```
INE CSV + census-section map ──► fetch (sha256 manifest) ──► parse ──► equal-area hex grid
        ──► section × hex overlay ──► allocate additive terms ──► GeoJSON/JSON ──► static web app
```

1. **Sources with provenance.** `pipeline/src/spainciv/sources.py` is the registry of everything read. `fetch.py` downloads each file into `~/.cache/spainciv` (outside the repo) and records its URL, date, bytes and SHA-256 in `pipeline/manifest.json`. The About page shows that manifest.
2. **Geometry.** Municipalities, provinces and communities are dissolved from INE's 36,554 census sections (1 Jan 2025), so codes match the statistics exactly. mapshaper simplifies them while keeping topology, so shared borders stay shared.
3. **Equal-area hexagons.** Pointy-top hexagons, 12.5 km corner to corner (≈101.5 km²), drawn in two Lambert azimuthal equal-area frames: one centred on Spain (mainland, Balearics, Ceuta, Melilla) and one on the Canary Islands, so neither is sheared. That gives ≈5,300 hexagons, roughly what usaciv uses for the whole US, so every hexagon is a readable mark. Vertices sit on an integer lattice, so neighbours share bit-identical edges.
4. **Allocation by census section, not by municipality.** Spain has 8,132 municipalities, and at this hex size a hexagon covers about 1.6 of them on average. Sampling a few points per hexagon would be the main source of error. Instead, every census section is intersected exactly with the hexagons:
   - Section-level indicators (income, age, households…) are spread by area share. That's why you can see the rich northwest and poorer south *inside* Madrid.
   - Municipality-only data (Padrón population) is spread by where people actually live: the section populations, not a uniform smear over huge municipalities like Cáceres.
   - A hexagon is kept if ≥15% of it is land or ≥50 people live in it. Every section also keeps its largest hexagon, so islets (Cabrera, La Graciosa) and exclaves (Llívia, Treviño) never disappear. Shares are renormalised, so totals are conserved exactly.
5. **More detail in cities.** Every big hexagon with ≥ 100,000 residents (83 of them, 47% of the population) is split into 1.25 km hexagons (~1 km², 8,207 in all), clipped to the union of the split hexagons so a city is one seamless honeycomb. Sections are allocated to them exactly as to big hexagons, then scaled by each section's share inside the split region, so the cells add up exactly to the hexagons they replace (`pipeline/src/spainciv/cities.py`). They fade in between zoom 10.0 and 10.8 (after the districts); while they show, every fill switches to their colour scale, so a single legend reads everything on screen.
6. **Districts.** INE census districts (CUMUN + CDIS) of municipalities with several are dissolved from the sections, and municipalities are dissolved from them, so borders match. Values are INE's published district figures (no imputation); population and density spread the 2025 register by section; population change has no district data, so that lens keeps municipalities. INE does not name districts: `pipeline/src/spainciv/osm.py` takes names from OpenStreetMap admin_level 9 boundaries (two cached Overpass queries, hashed in the manifest, ODbL) only where an OSM shape and an INE district are mutual best matches with IoU ≥ 0.6: 133 districts, including all of Madrid (21), Barcelona (10), Seville (11) and Bilbao (8). Zoom order in Auto: hexagons → municipalities (7.4–8.2) → districts (8.8–9.4) → city hexagons (10–10.8), with district borders and names kept on top.
7. **Relief.** Shaded relief from Mapterhorn's open terrain tiles sits over the fills (a mountain button turns it off). The Land lenses are computed in the pipeline from 98 Copernicus GLO-90 tiles (hashes in `pipeline/dem_tiles.json`): each place's land pixels are averaged, weighted by cos(latitude), so values are area-weighted means (`pipeline/src/spainciv/dem.py`). Ruggedness is the average slope, not the standard deviation of elevation, because the latter grows with the size of the place and would make Spain, municipalities and hexagons incomparable.
8. **Ratios done right.** Every lens is numerator/denominator of additive quantities (people, households, euros × people). A place's value is Σnum / Σden, never an average of averages. Household lenses weight by households (= population / household size), not people. Gini is the one non-additive measure: hexagons show the population-weighted mean of section Ginis, and the UI says so.
9. **Missing data is never zero.** INE's `.`/`..` markers stay missing. A section without its own value takes its municipality's value; these are counted and disclosed. If both are missing, the place is hatched as "no data".
10. **The map.** MapLibre GL over a quiet OpenFreeMap basemap. Hexagons cross-fade into municipalities between zoom 7.4 and 8.2. Colours follow a one-hue sequential ramp (blue, light → dark), or red–grey–blue for population change, over the 2nd–98th percentile of the places shown. The legend is a histogram of places.
11. **Bilingual by construction.** Every visible string lives in `web/src/i18n.ts` and `about-text.ts`, and a test fails if ES and EN ever differ in keys.

## Repository layout

```
pipeline/                 Python data pipeline (uv)
  src/spainciv/           sources, fetch, ine, names, hexgrid, geometry, allocate, lenses, export, build
  tests/                  unit tests + checks on the real built data (-m data)
  manifest.json           provenance of every input file
web/                      static site (Vite + TypeScript + MapLibre, no UI framework)
  src/                    map, panel, legend, card, search, i18n, about…
  public/data/            built data (committed, so deploys need no pipeline)
  tests/                  Vitest unit tests
docs/superpowers/         design spec and implementation plan
```

## Run it

Requirements: Node ≥ 20, and [uv](https://docs.astral.sh/uv/) for the pipeline.

```bash
cd web && npm install && npm run dev      # http://localhost:5173
```

Rebuild the data (downloads ~1 GB from INE and ~330 MB of Copernicus elevation tiles into `~/.cache/spainciv` the first time, then takes ~25 s):

```bash
cd pipeline && uv run python -m spainciv.build
```

Tests:

```bash
cd pipeline && uv run --group dev pytest   # 79 tests, including checks on the built data
cd web && npm test                         # 37 tests
```

## Deploy

It's a static site: `web/dist` after `npm run build`. Both hosts are preconfigured; nothing is deployed yet.
- **Netlify:** `netlify.toml` (base `web`, publish `dist`).
- **Render:** `render.yaml` (static site, root `web`).

## How long it took

v1 was built in a single Claude Code session (Claude Opus 5.5) on 30 November 2026, from a feasibility handover with no code. Times are Madrid time (CET), taken from the session log and git commit timestamps. They are wall-clock times and include the time between messages spent reading and replying.

| Time | Milestone |
|---|---|
| 14:29:01 | Session starts; asked to read the handover and plan |
| 15:02:32 | Decision to drop usaciv's source and design our own |
| 15:05:52 | Private repo created (first commit) |
| 15:12:24 | Go-ahead: option 2 (hexagons → municipalities), build everything |
| 15:33:02 | Data pipeline done: real INE data built, 61 tests passing (commit `5fd4cb4`) |
| 15:52:54 | **First ready version**: web app, About page, README, all tests passing, checked in the browser (commit `79edd9d`) |

| Span | Duration |
|---|---|
| Session start → first ready version | **1 h 23 min 53 s** |
| Go-ahead → first ready version | **40 min 30 s** |
| ↳ go-ahead → pipeline | 20 min 38 s |
| ↳ pipeline → web app, docs and verification | 19 min 52 s |
| Handover → plan, before the redesign | 33 min 21 s |
| Design conversation (redesign → go-ahead) | 9 min 52 s |

## Known limitations

- A hexagon's value is a computed allocation (people assumed evenly spread within each census section), not a measurement.
- Years differ: population is from 2025; income and demographics from 2024. 15 municipalities created after 2015 have no population change.
- Foreign nationals measures nationality, not place of birth.
- The Copernicus DEM is a surface model: in cities and forests it includes buildings and trees.
- Light mode only for now.

## En español

Hexpaña es un mapa interactivo y bilingüe para explorar España con datos del INE. Con poco zoom se ve un mosaico de hexágonos de igual superficie; al acercarse, los 8.132 municipios con sus cifras oficiales. Los valores de los hexágonos se calculan desde las 36.554 secciones censales, así que se ven los contrastes dentro de las ciudades, y cada cifra enlaza con su fuente. La idea se inspira en *usaciv* de Andrej Karpathy; el diseño y el código son propios. La explicación completa está en la página «Acerca de» de la aplicación.

## Licence

Code: MIT (see `LICENSE`). Data: © INE, reuse permitted with attribution ("Fuente: INE"). Elevation: Copernicus DEM GLO-90, © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA. Relief tiles: Mapterhorn (see mapterhorn.com/attribution). District names: © OpenStreetMap contributors (ODbL). Basemap: © OpenMapTiles, © OpenStreetMap contributors, via OpenFreeMap.
