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
- Each step ships as its own local commit that Hermes can check at localhost before the next.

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

## Step 2: relief

- **Backdrop.** A MapLibre `hillshade` layer from a `raster-dem` source, drawn under the data fills with the fills kept semi-opaque so the relief reads through. Lit from the north-west as usual. There is a toggle in the map chrome, on by default.
- **Elevation and ruggedness lenses** (group "Land").
  - Computed in the pipeline from a DEM, not from the tiles:
    - elevation = mean elevation (m) over the land of each hexagon or municipality;
    - ruggedness = standard deviation of elevation (m) over the same area, as usaciv does.
  - Area-weighted, never population-weighted. There is no INE source for these, so each records its own source and licence in the manifest.
- **Left to the builder.**
  - The DEM: Copernicus GLO-90 (open on AWS, no login) or IGN MDT200 (CC BY 4.0). Prefer the IGN product if it can be fetched without a login.
  - The terrain-tile provider for the backdrop: open, no API key, with attribution in the map and on About.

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
