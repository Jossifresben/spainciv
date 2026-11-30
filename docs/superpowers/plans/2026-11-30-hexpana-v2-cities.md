# Hexpaña v2, step 1b: city hexagons. Implementation plan

> Implemented natively (superpowers:executing-plans). Spec: `docs/superpowers/specs/2026-11-30-hexpana-v2-design.md`, "Step 1b".

**Goal:** 1 km² hexagons inside every big hexagon with ≥ 100,000 residents. Values are allocated from census sections and totals conserved. They appear on the map from zoom 9.

## Global constraints

- The model never computes numbers. Every value comes from `spainciv.build`.
- Small cells sum to their big hexagons, for population and for every additive term.
- ES/EN for every new string. Missing values are hatched, never 0.

## Review focus

1. A section straddling the edge of the split region: its shares outside and inside still sum to 1.
2. A municipality partly inside a city region: its density and change weights sum to 1 over all its units.
3. Coastal cells (Barcelona, Valencia, Málaga, Las Palmas) that are mostly sea are dropped unless ≥ 50 people live there.
4. The Canaries frame (C) gets city cells too (Las Palmas, Santa Cruz).
5. At zoom ≥ 9.8, every visible fill uses the city domain. The legend's histogram matches what is on screen.

### Task 1: generalise allocation to arbitrary cells
- `section_hex_shares(..., cells: GeoDataFrame | None = None)`. When `cells` is given, use them instead of the full grid, and compute each cell's area from its geometry for the land-share rule and the land cap.
- Test: clipped cells give the same shares-sum-to-1 guarantee, and land ≤ cell area.

### Task 2: `pipeline/src/spainciv/cities.py`
- `CITY_MIN_POP = 100_000`, `CITY_DIV = 10`.
- `city_cells(parents: GeoDataFrame, frame: str, R: float) -> GeoDataFrame[hex, frame, geometry]`: fine hexagons clipped to the union of `parents`.
- `mixed_pieces(coarse: DataFrame, fine: DataFrame, split: set[str]) -> DataFrame`:
  - coarse pieces outside `split`;
  - plus fine pieces scaled by each section's share mass inside `split`.
- Tests:
  - no seams between two adjacent parents;
  - total cell area equals the union's area;
  - ids are unique;
  - mixed shares sum to 1 per section;
  - fine terms sum to the coarse terms of the split parents.

### Task 3: build + export
- `build.py`:
  - after the coarse pass, select parents by allocated population;
  - run the fine pass per frame;
  - aggregate section terms and municipal terms with mixed weights;
  - write `web/public/data/cities.geojson` (props `h, f, land, pop, m`, plus lens values).
- `meta.json`:
  - `city: {count, sizeKm, areaKm2, minPop, parents}`;
  - `lenses[].domain.city` and `coverage.city`.
- Data tests:
  - city population equals the split parents' population, to within rounding;
  - land ≤ cell area;
  - a count of between 5,000 and 12,000 cells.

### Task 4: web
- Types: `Kind = "hex" | "mun" | "city"`, and `Lens.domain.city`.
- `map.ts`:
  - city source and layers (fill, nodata, gap, hover, selection);
  - opacity ramp from z 9.0 to 9.8 in Auto and Hexagons views;
  - hex and municipal fill colours zoom-blend to the city domain;
  - `active()` returns "city" at z ≥ 9.4 when loaded and not in Municipalities view; clicks and hovers fall back to the layer underneath outside the cities.
- `main.ts`:
  - `ensureCities()` loads lazily the first time zoom ≥ 8.5, or when the URL names a city cell;
  - the legend uses the city values when active.
- `card.ts`: subject for `kind: "city"`.
- i18n: `legend.city`, `card.cityTitle`.
- Tests:
  - `profileRows` with the city domain;
  - `scale` zoom blend expression shape.

### Task 5: verify and commit
- pytest (unit and data), vitest, `tsc` and build are all green.
- Browser: Madrid at z 10 shows the income gradient in cells, and the legend says "city hexagons". Clicking a cell shows its headline. Barcelona's coast has no sea cells. Phone layout is OK.
- README, About (ES/EN) and memory updated. Commit locally.
