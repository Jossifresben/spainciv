# Hexpaña: design

**Status:** approved by direction ("option 2, you're on your own"), 2026-11-30. Supersedes `docs/superpowers/plans/2026-11-30-spainciv.md`.

## 1. Intent

An interactive, bilingual (ES/EN) way to explore Spain: who lives where, how old they are, what they earn, how households are made up, and which places are emptying. It is a learning project and something to show others. It has to be engaging enough that people use it to find things out about Spain.

The idea comes from Andrej Karpathy's *usaciv* (the US drawn as a hex map from public data). We credit him for it. The design and code are our own: no usaciv code, look or vocabulary is used.

## 2. Goals, non-goals, anti-goals

**Goals (v1)**
- A modern, full-screen map of Spain as an equal-area hex mosaic. When you zoom in it hands off to real municipal boundaries with exact figures (approach 2).
- About ten themes ("lenses") in three groups: People, Economy, Households.
- Find your municipality by search, see its figures, its rank among all municipalities, and how it compares to Spain.
- Every number traces to a recorded source (URL, retrieval date, bytes, sha256).
- Shareable state: every view has its own URL.
- Static site, deployable to Netlify or Render. No server, no database.

**Non-goals (v1):** terrain or land cover, power plants and mines, metro areas, GDP, time animation, 3D, guided tours, and any data that isn't from INE.

**Anti-goals:** a number not computed by pipeline code from a recorded source; a game or Civilization look; any usaciv code; a figure without its source; a modelled or imputed value presented as measured.

## 3. Approaches considered

1. **Hex atlas only.** Simplest and fastest, but your own town gets blended into a hex, which feels vague.
2. **Hex atlas that zooms into municipalities.** *Chosen.* The country reads at a glance in hexes, and "how does my town compare?" is answered exactly at municipality scale. Costs a second geometry layer and an honest display of missing values.
3. **3D, story-led showcase.** The most striking demo, but heavier on phones and harder to read exact values. Deferred: 3D extrusion and tours can be added later on top of approach 2.

## 4. Data (all INE, reuse permitted with attribution "Fuente: INE")

| id | What | Table / file | Level | Year used |
|---|---|---|---|---|
| `ine_padron_29005` | Official municipal population (Padrón), 1996– | INE table 29005 (CSV) | municipality | 2025, 2015 |
| `ine_adrh_renta_30824` | Atlas de Distribución de Renta: income indicators | INE table 30824 | municipality, district, census section | 2024 |
| `ine_adrh_demo_30832` | ADRH: demographic indicators | INE table 30832 | municipality, district, section | 2024 |
| `ine_adrh_gini_37677` | ADRH: Gini index | INE table 37677 | municipality, district, section | 2024 |
| `ine_secciones_2025` | Census-section boundaries at 1 Jan 2025 | `seccionado_2025.zip`, EPSG:25830 | 36,554 sections, 8,132 municipalities | 2025 |

Verified on 2026-11-30:
- All 36,554 sections in the 2025 boundaries appear in ADRH 2024, so ADRH 2024 uses the 2025 delineation.
- All 8,132 municipalities appear in both ADRH and the Padrón.
- The Padrón lists 6 extra codes of merged-away municipalities; these must carry no 2025 population.
- 19 municipalities have no 2015 population because they were created later.

INE CSV conventions: `;`-separated, thousands `.`, decimal `,`, and `.`, `..` or empty mean suppressed or not available.

## 5. Lenses (v1)

Every lens is a **ratio of two additive quantities** (numerator / denominator) at the finest level available. Hex and municipality values are always Σnum / Σden over their parts, never an average of averages. The one exception is Gini, which is flagged below.

| id | Group | Lens | Numerator | Denominator | Level | Scale |
|---|---|---|---|---|---|---|
| `density` | People | Population density, people/km² | Padrón 2025 population | land km² | municipality | log |
| `change` | People | Population change 2015→2025, % | pop2025 − pop2015 | pop2015 | municipality | diverging at 0 |
| `age` | People | Mean age, years | mean age × pop | pop | section | linear |
| `over65` | People | Share aged 65+, % | % × pop | pop | section | linear |
| `under18` | People | Share under 18, % | % × pop | pop | section | linear |
| `foreign` | People | Foreign nationality, % | (100 − % Spanish) × pop | pop | section | linear |
| `income` | Economy | Net income per person, € | income × pop | pop | section | linear |
| `gini` | Economy | Gini index | Gini × pop | pop | section | linear |
| `hhsize` | Households | Mean household size, people | pop | households = pop / size | section | linear |
| `single` | Households | Single-person households, % | % × households | households | section | linear |

Gini is not additive. The hex value is the population-weighted mean of section Ginis, and the UI says so.

**Missing values.** A suppressed section value is replaced by its municipality's value (imputed, counted, and disclosed in About). If the municipality value is also missing, the section drops out of both numerator and denominator for that lens. A place with no contributing data shows as "no data" (hatched), never as 0.

## 6. Method

**Geometry.** Municipalities, provinces and autonomous communities are dissolved from the 2025 census sections, so codes match the statistics exactly.

**Hex grid.** Pointy-top hexes 12.5 km corner to corner (circumradius 6.25 km, ≈101.5 km² each), in two equal-area frames:
- `P` (peninsula, Balearics, Ceuta, Melilla) in a Spain-centred LAEA (`+proj=laea +lat_0=40 +lon_0=-3.5 +ellps=GRS80`). *Changed during build:* EPSG:3035 is centred on 52°N 10°E and visibly rotated and sheared Spain's hexagons; areas stay exact either way.
- `C` (Canary Islands) in a local LAEA (`+proj=laea +lat_0=28.3 +lon_0=-15.6 +ellps=GRS80`), so the islands' hexes aren't sheared.

Hex ids are `"{frame}{q}_{r}"` in axial coordinates.

**Allocation.** Sections are intersected with hexes in the frame's projection, giving each piece's area share `a(s,h)`. Hexes are kept when land share ≥ 0.15 or allocated population ≥ 50. On top of that, every section keeps the hex holding most of its area, so islets and small exclaves are never lost. Shares are renormalised over the kept hexes per section.
- Section-level lenses: `num(h) = Σ_s num_s · a(s,h)`, and the same for the denominator.
- Municipality-level lenses (`density`, `change`): municipality m is spread over hexes by its sections' population, `w(m,h) = Σ_{s∈m} pop_s · a(s,h) / Σ_{s∈m} pop_s`, falling back to area shares when the municipality has no section population.
- Conservation is exact by construction and tested: Σ hex population equals Σ municipal population.

**Colour.** Each lens's domain is the 2nd–98th percentile of its hex values (municipality view: of municipal values); values beyond it are clamped. Density uses a log scale. The legend is a histogram of places, and hovering a bar highlights those places.

## 7. Interface

- **Map:** MapLibre GL over a quiet custom basemap (OpenFreeMap vector tiles, no API key; if tiles fail, the hexes still render on a plain background). Hexes show up to zoom ≈7.6 and cross-fade to municipalities by ≈8.2. A view switch offers Auto / Hexes / Municipalities.
- **Canary Islands:** an inset mini-map (bottom left) using the same lens. Clicking it flies the main map there. Ceuta and Melilla are reachable by search.
- **Panel** (left on desktop, bottom sheet on phone):
  - lens picker by group;
  - lens description, year and source;
  - histogram legend;
  - selected-place card: value, vs Spain, rank among municipalities, every lens for that place, and source links. For a hex, the card adds the municipalities it covers.
- **Search:** accent-insensitive municipality search ("caceres" → Cáceres, "coruna" → A Coruña). INE's "Coruña, A" becomes "A Coruña".
- **URL:** `?lang=es&lens=income&place=28079&view=auto#zoom/lat/lng`.
- **Language:** ES/EN toggle. The default comes from the browser, and the choice is remembered.
- **About page** (`about.html`, bilingual): what it is, the Karpathy credit, how it works, every source with provenance, limitations and imputation counts, and licences.

## 8. Architecture and data contract

```
pipeline/   Python (uv): fetch → parse → geometry → grid → allocate → export
  src/spainciv/{config,sources,fetch,ine,names,geometry,hexgrid,allocate,lenses,export,build}.py
web/        Vite + TypeScript + maplibre-gl, no UI framework
  public/data/  built outputs (committed, so deploys need no pipeline)
docs/       spec, plan
```

`web/public/data/`:
- `meta.json`: `{generated, hex:{size_km, area_km2, count}, totals:{population, municipalities}, lenses:[{id, group, unit, scale, decimals, year, sources[], national, domain:{hex:[lo,hi], mun:[lo,hi]}, coverage:{mun, imputed_sections}}], sources:[{id, url, retrieved, bytes, sha256, license, publisher}]}`
- `hexes.geojson`: Polygon features with numeric `id`; properties `h`, `f`, `land`, `pop`, one property per lens id (number or null), and `m` = `"code:share,…"` (the top 5 municipalities by population share).
- `municipalities.geojson`: simplified polygons with numeric `id` = int(code); properties `c` (code), `n` (display name), `p` (province code), and the lens values.
- `boundaries.geojson`: province and community borders as lines, property `l` ∈ {`prov`, `ca`}.
- `places.json`: `{provinces:{code:name}, places:[[code, name, prov, lon, lat, minx, miny, maxx, maxy]]}`.

## 9. Testing

- **Pipeline (pytest):**
  - INE number and code parsing;
  - name reordering;
  - hex geometry (area, tiling without gaps, unique ids);
  - allocation on synthetic fixtures: conservation, weights sum to 1, islet kept, multipolygon municipality, suppressed values, and code mismatches reported;
  - integration tests on the real build (`-m data`): population conserved to 1 person, every municipality present, domains ordered, every lens has a source.
- **Front end (Vitest):**
  - ES/EN string tables complete;
  - number formatting per locale;
  - search normalisation and ranking;
  - colour-scale clamping and log scale;
  - URL state round-trip.
- **In the browser:** the map loads with no console errors, lens switching, search → fly → card, hex→municipality handoff, language switch, About page.

## 10. Calls I made (check these)

- Name **Hexpaña** (hex + España, works in both languages); the repo stays `spainciv`.
- 12.5 km hexes; the Canary Islands in their own equal-area frame with an inset.
- INE only for v1; unemployment, broadband, empty homes, tourism, etc. are next.
- Hex values come from census sections (≈36k), so cities show internal contrast.
- Gini shown as a population-weighted mean of section values, and labelled as such.
- Built data is committed to the repo so deploys are just a static build.
- MIT licence for code. Data stays INE's, with attribution.
