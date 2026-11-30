# Hexpaña v2: place-first layout, relief, land and work lenses

Date: 2026-11-30 · Status: approved in conversation (layout A; lenses plus relief shading)
Builds on: `2026-11-30-hexpana-design.md` (v1)

## Intent

v1 works but buries the answer. In the panel, the number you clicked for comes fourth: after the lens buttons, the lens description and the legend. On a laptop you have to scroll to see that Guadalajara has 295 people per km². v2 has two aims:

1. **Rearrange the screen around three questions.** What am I looking at? What is this place like? Where are the extremes?
2. **Add the land and the work behind usaciv's "terrain, relief and yields",** as lenses in the existing modern design rather than a game look:
   - relief shading as a permanent backdrop;
   - elevation, ruggedness and land-cover lenses;
   - job-based "yields".

The project is still for learning and showcase. A visitor should be able to explore Spain without reading instructions.

## Goals

- A place's headline value is visible without scrolling as soon as it is selected, on a laptop (≥ 700 px tall) and on a phone.
- The lens selector scales to about 20 lenses without growing the panel.
- The legend sits on the map and marks both Spain and the selected place.
- Each step ships as its own local commit that Jossi can check at localhost before the next.

## Non-goals and anti-goals

- No Civilization look: no terrain tiles, yield icons or game fonts. (Anti-goal: it reads as a game skin.)
- **No modelled GDP ("Gold").** INE has no GDP below the province, and a modelled municipal figure would break the rule that every number is an official figure or a disclosed computation from one.
- No numbers typed by hand or produced by a model. Every value comes from the pipeline.
- No dark mode in this round.

## Approaches considered

**Layout**
- **A. Map-first (chosen).**
  - The lens dropdown sits above the map; the legend card sits on the map, bottom-left.
  - The panel is about the place: its headline, then a profile of every lens.
  - With nothing selected, the panel shows Spain's profile and the extremes, so it always has the same shape.
- B. Keep the column, but replace the buttons with a dropdown and move the card above the legend. Less work, but the legend stays away from the map. Rejected.

**Terrain, relief and yields**
- **Lenses plus relief shading (chosen).** Relief is a hillshade backdrop under the fills. Terrain and work become lens groups.
- A usaciv-style "Land" view: hexes coloured by land cover, with yield symbols. Rejected as the Civilization look set aside in v1.

## Step 1: layout (this round)

**Map chrome (desktop)**
- Top-left of the map area: a lens selector. It is a native `<select>` with one `<optgroup>` per lens group: accessible, keyboard-ready, and the phone's own picker on mobile. It is styled as a pill with a chevron.
- Top-right: the Auto / Hexagons / Municipalities toggle and the two navigation chips, as now.
- Bottom-left of the map area: the **legend card**.
  - Header: lens name, then source and year.
  - The lens description, 1–2 lines.
  - The histogram, as in v1: hover highlights, Spain marker below.
  - **New:** a marker for the selected place above the histogram, labelled with its name and value.
  - A caption line.
- The Canary Islands inset stacks above the legend card. That column covers Portugal and the Atlantic, which hold no data.
- Fitting the map pads the top and bottom so the peninsula sits clear of the selector and the legend.

**Panel**, top to bottom:
1. Brand, About and language; then search. Unchanged.
2. **Headline.**
   - For a place:
     - The kicker is the province and community, or "Hexagon of 101 km²".
     - Then the name, population, and a big value for the current lens with its colour swatch.
     - Then "Spain: X" and the rank among municipalities.
     - Hexagons also show land area and the municipalities their people live in.
     - A × returns to Spain.
   - With nothing selected: "Spain", total population, the national value of the current lens, and a hint to tap or search.
3. **Extremes** (highest and lowest towns of 10,000+), only when nothing is selected.
4. **Profile:** every lens, grouped under the same headings as the selector.
   - Each row has the label, the value, and a 72 px strip: a dot for the place in the lens's colour, and a tick for Spain.
   - Spain's own profile shows values without strips.
   - The current lens's row is emphasised, and clicking a row switches the map to that lens.
5. Notes (hexagon method), sources for the current lens, and the credit.

**Phone (≤ 760 px)**
- The lens selector and the view toggle are in the top bar.
- The legend becomes a compact strip pinned just above the bottom sheet: no description, a shorter histogram, and both markers.
- The collapsed sheet shows search and the headline. Dragging it up shows the profile.
- The inset stays hidden.

**Code shape**
- New `web/src/profile.ts` holds pure helpers: lens grouping, and profile rows for a place or for Spain. It has unit tests.
- `card.ts` renders the headline and profile.
- `legend.ts` gains the header and the place marker.
- `panel.ts` swaps the button picker for the selector.
- `main.ts` wiring. No new dependencies.

## Step 1b: city hexagons (approved 2026-11-30, built before relief)

**Why:** a big city is one flat block at municipality level. Madrid is one polygon of 604 km² holding 3.4 M people. Census sections are small enough in cities to fill much smaller hexagons with real data.

**Which hexagons are split.** A rule, not a hand-picked list: every big hexagon with **≥ 100,000 residents**. On the 2025 data that is 83 hexagons, about 60 cities and 47% of the population.

**Grid.**
- Small hexagons are 1/10 of the big ones: circumradius 625 m, 1.25 km corner to corner, about 1.01 km².
- They use the same equal-area frames and lattice construction, so their edges are bit-identical too.
- They are clipped to the **union** of the split big hexagons. Inside a city the honeycomb is seamless, and only the outer edge of the city region has partial cells.
- Ids: `{frame}c{q}_{r}`.

**Allocation.**
- Mixed pieces: section shares in non-split big hexagons stay as they are.
- A section's share inside the split region (the sum of its shares in the split hexagons) is spread over the small cells in proportion to land. The same keep rule applies: land ≥ 15% of the cell or ≥ 50 people, and every section keeps its largest cell.
- Totals are therefore conserved: the small cells of a region add up to its big hexagons.
- Municipal-level lenses (density, change) are spread with municipal weights computed over the mixed pieces, so a municipality's weight still sums to 1 across all its units.

**Display.**
- Small cells load lazily (`cities.geojson`) and fade in between zoom 9.0 and 9.8, in Auto and Hexagons views (not in Municipalities view), on top of the municipalities or big hexagons.
- They have their own colour domain (2nd–98th percentile of small cells): at municipal scale, city densities would all clamp to the darkest blue.
- To keep one colour scale on screen, the other fills switch to the city domain across the same zoom range (a zoom-interpolated colour). The legend shows the small cells' histogram.
- Selecting a small cell shows "Hexagon of 1 km²", its main municipality and its profile. Its id goes in the URL like any place.

## Step 1c: districts (approved 2026-11-30: "full district layer")

**Why:** inside a city you want to know where you are (Arganzuela, Chamberí) and to compare its official figures.

**Units.** INE census districts: CUMUN + CDIS, 7 digits. Madrid has 21 (the same as the city council's), Barcelona 10, Valencia 19. Only municipalities with ≥ 2 districts get district polygons (1,068 municipalities). Elsewhere district = municipality.

**Geometry.** Sections are dissolved into districts and simplified. Municipalities are then dissolved *from the districts*, so shared borders are identical.

**Values.**
- Official ADRH 2024 district rows for every section-based lens (no imputation: a missing value stays missing).
- Population and density: the Padrón 2025 municipal population spread by section population, as for hexagons, over district land. Disclosed in the card.
- Terrain: zonal over the district polygons.
- Population change: **none.** For that lens the district layer is switched off and municipalities stay on.
- Colour domain over all 10,457 districts; single-district ones take their municipality's values.

**Names.** From OpenStreetMap admin_level 9 boundaries, via the Overpass API.
- The pipeline caches two files with hashes and adds a manifest entry (ODbL, © OpenStreetMap contributors):
  - names and centres of all level-9 relations in Spain;
  - shapes of those without `ref:ine` whose centre lies in a multi-district municipality.
- An INE district gets an OSM name only when the two are **mutual best matches with IoU ≥ 0.6**. On the 2026-11-30 data that names 137 districts in 28 cities: Madrid 21/21, Barcelona 10/10, Seville 11/11, Bilbao 8/8, Valencia 16/19.
- Others show as "Madrid, distrito 02". Names are never typed by hand.

**Zoom levels (Auto).**

| Zoom | What shows |
|---|---|
| < 7.4 | big hexagons |
| 7.4 → 8.2 | fade to municipalities |
| 8.8 → 9.4 | districts fade in over multi-district municipalities |
| 10.0 → 10.8 | 1 km city hexagons fade in (moved later to make room for districts) |

- Municipalities view: municipalities plus districts.
- Hexagons view: big hexagons plus city hexagons.
- Colours: visible fills blend to the topmost layer's domain over the same zoom ranges, so one legend reads the screen.

**On the map.** District borders (thin dark line) and district name chips stay visible over the city hexagons, so you can tell where Arganzuela ends.

**Cards.**
- District: kicker "Distrito 02 · Madrid", official figures, and its rank among the municipality's districts.
- A city hexagon names its district (the one it overlaps most).
- A municipality lists its districts as links.

**Search** finds named districts ("arganzuela" → Arganzuela · Madrid). URLs accept 7-digit district codes.

## Step 2: relief (built 2026-11-30)

- **Backdrop.** A MapLibre `hillshade` layer over the data fills, under the borders and labels. It uses Mapterhorn's open terrain tiles: terrarium encoding, CORS, no key, commercial use allowed, attribution requested. AWS terrain tiles were rejected because they send no CORS header. Lit from the north-west. A mountain button under the zoom buttons turns it off, and the choice is remembered.
- **Lenses** (group "Land"):
  - **average elevation** (m);
  - **average slope** (%).

  Both come from the Copernicus DEM GLO-90 (2021 release, 98 tiles on AWS open data, hashes in `pipeline/dem_tiles.json`). Each place's land pixels (within the municipalities' union) are averaged with cos(latitude) weights, giving area-weighted Σw·x / Σw. They are computed directly per hexagon, city hexagon and municipality, not via sections, because rural sections can be larger than a hexagon.
- **Change from the first draft:** ruggedness is the **mean slope**, not the standard deviation of elevation. The standard deviation grows with the size of the area, so Spain, municipalities and hexagons would not be comparable, and Spain's own figure would be meaningless.
- Places smaller than a pixel take the elevation at their representative point. Their slope stays "no data".
- Also in this round: community borders get a light casing under a darker line, so they read over every fill.

## Step 3: land cover

- Lenses (group "Land"):
  - % forest, % cropland and % built-up land;
  - **dominant land cover**, the app's first categorical lens. It needs a categorical palette validated with the dataviz validator, a legend of classes instead of a histogram, and a profile row that shows the class name.
- Source: CORINE Land Cover 2018 via IGN/CNIG (CC BY 4.0) if it downloads without a login; otherwise ESA WorldCover 2021 (CC BY 4.0, open on AWS). The source used goes on the About page.

## Step 4: work ("yields")

- Lenses (group "Work"): residents employed in
  - farming (CNAE A);
  - industry and construction (B–F);
  - knowledge, meaning information and communication plus professional, scientific and technical services (J + M);
  - culture and leisure (R).

  Each is shown as a share of employed residents.
- **Gate:** first confirm a national, municipality-level table of employed residents by activity section (the INE Census 2021 or the annual census). If none exists nationally, stop and report. Do not fall back to province figures dressed as municipal ones.

## Verification for every step

- The pipeline and web tests pass, `tsc` is clean, and the production build works.
- Checked in the browser on a desktop and on a phone-sized viewport.
- README and About updated in both languages.
- Committed locally, never pushed.
