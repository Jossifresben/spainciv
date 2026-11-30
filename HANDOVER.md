# spainciv — handover for a code session

**Goal:** build a Spanish version of Andrej Karpathy's *usaciv* (https://karpathy.ai/usaciv/): the real country drawn as a Civilization-style hex map, where every tile, city, yield and number comes from public data.

**Status:** feasibility research only. No code written yet. Verdict: about 80% of usaciv can be reproduced with Spanish public data. Spain is better on a few layers (income, broadband), has two real gaps (sub-provincial GDP, small-area health), and a few US layers have to be swapped out.

Research date: 2026-11-30. Items marked **[UNVERIFIED]** were not checked live during the research and must be confirmed before you build on them.

---

## 1. Start here: get Karpathy's source

- usaciv is MIT-licensed. The in-app help panel (`?`) links `usaciv-source.zip` and says to "run it with uv, see its README". Most likely URL: `https://karpathy.ai/usaciv/usaciv-source.zip` **[UNVERIFIED exact path: open the `?` panel and copy the link if it 404s]**.
- Front end: `css/style.css`, `js/main.js`, `js/world.js` (seen loading on the page). Python data pipeline run with `uv`.
- **First task:** download, unzip into `./usaciv-src/`, read the README and the pipeline, and map which modules are geography-generic (hex grid, sampling, rendering) and which are US-specific (data fetchers, FIPS codes, CBSA logic). The plan is to **keep the engine and replace the data layer**.

## 2. How usaciv works (from its Almanac)

### Grid and geography
- Lower 48 states, Albers equal-area projection, cut into **117×90 hexes, each 50 km corner to corner**.
- Each hex belongs to the state and county under its centre.
- **Terrain:** each hex averages ETOPO1 elevation samples inside it. Relief = mean elevation + roughness (std dev of samples). Hillshade from elevation differences with neighbours, lit from the NW.
- **Land cover:** base colour = dominant NLCD land-cover group among land samples in the hex (deciduous / conifer / mixed forest, scrub & desert, grassland, farmland, wetland, built-up…). Small symbols scale with each group's share (trees ∝ forest share, etc.).

### Cities
- Metropolitan + micropolitan areas from ACS 1-year estimates (≈65k+ people), placed at their principal city. Figures cover the whole metro area, not the city proper. Delineation: OMB CBSA July 2023.

### Yields (Civ resources → real measures)
Job-based yields count **residents** employed in an industry (where they live), ACS table C24030:

| Yield | Measure |
|---|---|
| Food | Workers in agriculture, forestry, fishing & hunting |
| Production | Workers in manufacturing, construction, mining |
| Gold | **GDP** (BEA CAGDP2, all industries), counted where the work is done; metro GDP = sum of its counties |
| Science | Workers in professional/scientific/technical services + information |
| Culture | Workers in arts, entertainment & recreation |

Also: unemployment = unemployed / civilian labour force (B23025); rent-to-income = median gross rent × 12 / median household income.

Top bar shows national totals: population 342M, Food 1.7M, Production 27.9M, Gold $29.3T, Science 17.3M, Culture 3.8M, unemployment 4.9%.

### Lenses (county data, ACS 2024 5-year unless noted)
**Method, worth copying exactly:**
- Each hex is sampled at **7 points**. A county covering k of them is assumed to cover k/7 of the hex.
- Small dense counties that no sample hits (Manhattan, Virginia independent cities) are added to the hex containing their centroid.
- Population is spread over hexes in proportion to coverage. Income and home value are population-weighted means over the counties in a hex.
- Colour scale spans the 2nd–98th percentile of hexes (log scale for density); values beyond that are clamped. The legend is a histogram of hexes and is hover/drag-filterable.

| Group | Lens | US source |
|---|---|---|
| People | Population density | ACS B01003 |
| | Median age | ACS B01002 |
| | Born abroad | ACS |
| | Veterans | ACS |
| Prosperity | Income | ACS |
| | Home value | ACS |
| | Poverty | ACS |
| Knowledge | Degrees | ACS |
| | Broadband | ACS |
| Daily life | Commute | ACS |
| | Homeowners | ACS |
| | Uninsured | ACS |
| | Wellbeing | CDC PLACES |
| Faith | Faith, Largest tradition | 2020 U.S. Religion Census (RCMSCY20) |
| Hazards | Disasters | OpenFEMA Disaster Declarations v2 |
| Land | Forest, Farmland, Built-up | NLCD 2021 |

### Resources layer (toggle `R`)
- **Energy:** nuclear, hydro, coal, gas, geothermal, pumped storage, wind, solar, battery storage, oil (shale play), gas (shale play).
- **Minerals:** coal, gold, copper, iron, silver, platinum-group, molybdenum, lead-zinc, rare-earth, uranium.

### Full US source list (Almanac → Sources)
ACS 1-year; ACS 5-year (counties); BEA GDP by county & industry (CAGDP2); BLS QCEW annual averages by county; CBSA delineation files (Jul 2023); CDC PLACES; Census cartographic boundary files 1:20M; Census Gazetteer; DoD military & civilian personnel by state; EIA-860M generator inventory; EIA mine-level coal production; EIA tight oil & shale gas plays; ETOPO1; FAA passenger boardings + NASR airports; Freight Analysis Framework FAF5.7.1; OpenFEMA disasters v2; NSF HERD survey; IPEDS institutions & enrollment; MIRTA military installations FY2025; USGS mines dataset; Natural Earth 1:50m (countries, lakes, rivers) and 1:10m (roads, rail); National Historic Landmarks (NRHP GIS); NLCD 2021; NOAA Billion-Dollar Disasters 1980–2024; NPS unit boundaries; NPS visitor stats; Defense spending by state; Census population estimates (PEP); Principal Ports (tonnage); 2020 U.S. Religion Census.

Each source in the Almanac lists exact download URLs, retrieval date and file size. **Replicate that provenance discipline for Spain.**

---

## 3. Spanish equivalents

### Verified as available

| usaciv layer | Spanish source | Granularity | Notes / URL |
|---|---|---|---|
| Population, age, born abroad, nationality | INE Padrón continuo + annual **Censo de Población** | Municipality (some census section) | Annual census is register-based since 2021. Includes place of birth, education and employment variables. Methodology: https://www.ine.es/metodologia/t20/meto_censo_poblacion_anual.pdf |
| Jobs by industry (Food / Production / Science / Culture) | Annual Census labour variables (economic activity, occupation, place of work) | Municipality of residence | Direct analogue of ACS C24030 |
| Jobs by workplace | Seguridad Social affiliation by municipality × CNAE | Municipality | Mostly via regional stats institutes (Comunidad de Madrid on datos.gob.es, Idescat, IGE, IEEX). Since 2021 all figures except the total are rounded to the nearest 5. National municipality × sector coverage is patchier **[check TGSS / Ministerio de Inclusión open data]** |
| Income | **INE Atlas de Distribución de Renta de los Hogares (ADRH)** | Municipality, district, **census section** | Tax-based (AEAT + Haciendas Forales). Latest edition: year 2024, published 2026-10-19 (https://ine.es/dyngs/Prensa/ADRH2024.htm). **Better than the US county data.** Also has Gini and income-source breakdowns |
| Education (degrees) | Census 2021 / annual census, CNED-A levels | Municipality | https://www.ine.es/dyngs/Prensa/CENSO2022.htm |
| Homeowners, household type | Census 2021: households by tenure | Municipality | — |
| Empty / second homes | Census 2021: **dwellings by intensity of use from electricity consumption** | Municipality | Good Spain-specific lens |
| Broadband | Ministerio para la Transformación Digital, Informe de Cobertura de Banda Ancha | Municipality (maps down to cadastral parcel) | Reusable download from 2013 onward. 2025 report published May 2026. https://digital.gob.es/telecomunicaciones-infraestructuras-digitales/areas-interes/banda-ancha/informacion-cobertura.html |
| GDP (Gold) | INE Contabilidad Regional de España (RE-2024) | **Province (NUTS3) only** | See gap #1 below. https://www.ine.es/dyngs/Prensa/es/CRE2024.htm |
| Land cover | CORINE Land Cover 2018 (44 classes, 1:100k) or **SIOSE / SIOSE-AR** (1:25k) | Polygons | CNIG download centre: https://centrodedescargas.cnig.es/CentroDescargas/corine-land-cover and …/siose and …/siose-ar. IGN data is CC BY 4.0 |
| Elevation | ETOPO1 is global, reuse as-is. Or CNIG MDT (finer) | Raster | — |
| Rivers, lakes, roads, rail | Natural Earth is global, reuse as-is. Or IGN BTN / CNIG | Vector | — |
| Power plants | MITECO / RAIPEE registry (Registro Administrativo de Instalaciones de Producción de Energía Eléctrica); Ministerio de Industria "Registro de productores" XLSX | Install-level, located by **municipality** | XLSX: https://energia.serviciosmin.gob.es/Electra/descargarExcelProduccion.aspx. MITECO interactive map by CCAA/municipality: https://www.miteco.gob.es/es/energia/infraestructuras-integracion/division-de-proyectos.html. **Coordinates probably missing → geocode to municipality centroid, or cross-reference REE / OSM [UNVERIFIED]** |
| Mines | IGME (now IGME-CSIC): active mines viewer from Estadística Minera; BDMIN database (industrial rocks & minerals) | Point | WMS: http://mapas.igme.es/gis/services/BasesDatos/IGME_BDMIN_Explotaciones/MapServer/WmsServer. Viewer: http://info.igme.es/visorweb/default.aspx?configuracion=ESTMINERA. Mining stats 1994–2024: https://www.miteco.gob.es/gl/energia/mineria-explosivos/estadistica/consulta.html. Messier than USGS: expect a WFS/WMS scrape or manual extraction |
| Faith (proxy) | **Observatorio del Pluralismo Religioso — Directorio de lugares de culto** | Point / municipality | Spain has **no religion census**. Directory as of Oct 2024: 31,350 places of worship, 8,428 non-Catholic. https://www.observatorioreligion.es/directorio-lugares-culto. Download format **[UNVERIFIED: may need scraping]**. Catholic parishes come from Conferencia Episcopal totals |
| Metro areas | Ministerio de Transportes **Atlas Estadístico de las Áreas Urbanas** (Grandes Áreas Urbanas, normally with a core municipality ≥50k) **or** Eurostat **Functional Urban Areas (FUA)** | Municipality lists | No official CBSA equivalent. Recommendation: use FUA for EU comparability, with GAU as fallback. Pick one and document it |

### Known to exist but NOT checked in this research **[UNVERIFIED]**
- **Airports:** AENA monthly/annual passenger & cargo stats per airport.
- **Ports:** Puertos del Estado annual traffic by port authority.
- **Universities:** Ministerio de Ciencia, Innovación y Universidades (SIIU / "Datos y cifras del sistema universitario"), with enrollment by university and campus.
- **R&D:** INE Estadística sobre actividades de I+D (regional).
- **Heritage ("wonders"):** Ministerio de Cultura register of Bienes de Interés Cultural (BIC); UNESCO World Heritage list (global, has coordinates).
- **National parks:** Red de Parques Nacionales / OAPN visitor statistics; protected-area boundaries from MITECO Banco de Datos de la Naturaleza.
- **Military bases:** Ministerio de Defensa, probably only partial lists. Low priority.
- **Hazards:** no clean OpenFEMA equivalent. Candidates: Consorcio de Compensación de Seguros claims by province; BOE declarations of "zona afectada gravemente por una emergencia de protección civil"; Copernicus EMS activations (global, has polygons).
- **Tourism:** INE Encuesta de Ocupación Hotelera by "punto turístico"; INE experimental tourist-housing statistics.
- **Freight:** Ministerio de Transportes, Encuesta Permanente de Transporte de Mercancías por Carretera (regional O-D).
- **Boundaries:** IGN/CNIG Líneas límite municipales (official municipal polygons). Eurostat GISCO LAU is the alternative.

### Gaps and workarounds
1. **GDP below province.** No national municipal GDP. Only Galicia (IGE, municipal GDP, method RE-2024) and Madrid city publish their own.
   **Workaround:** split each province's GVA by branch across municipalities in proportion to workplace employment (Seguridad Social affiliation by CNAE), then sum per metro. Label it as a **modelled estimate** in the Almanac. Optionally validate against IGE Galicia's real municipal figures.
2. **Small-area health / wellbeing.** The ENSE survey is regional only. **Drop the lens**, or use a regional choropleth with a clear caveat.
3. **Religion.** Use the places-of-worship proxy: "worship sites per 10k inhabitants" and "largest non-Catholic tradition".
4. **Not applicable to Spain:** veterans, uninsured (Spain has universal healthcare), shale plays. Drop them.

### Spanish-specific lens ideas (replacements)
- Depopulation: Padrón change over 10 or 20 years ("España vaciada").
- Empty dwellings / second homes (Census 2021, electricity-based).
- Tourism pressure (hotel overnight stays, tourist housing per capita).
- Co-official language territories (static polygons).
- Ageing index / over-80 share.
- Foreign-born share by origin region (the Census has country of birth).
- Inequality: Gini from ADRH.

---

## 4. Design decisions for Spain

- **Projection:** ETRS89-LAEA (**EPSG:3035**), the EU standard equal-area projection and the analogue of Albers.
- **Hex size:** 50 km gives only about 300 hexes over peninsular Spain (~506k km²), far too coarse. Use **12–15 km** (roughly 3–5k hexes). Make it a config parameter.
- **Extent:** peninsula + Balearics in the main frame. **Canary Islands as an inset** (like the missing Alaska/Hawaii). Ceuta and Melilla as small insets or markers.
- **Admin hierarchy:** Comunidad Autónoma (≈ state) → Provincia → Municipio (≈ county, but 8,131 of them vs ~3,100 US counties). Use INE municipal codes (5-digit `CPRO+CMUN`) as the join key everywhere.
- **Small municipalities:** many have suppressed or rounded values. The 7-point sampling + centroid fallback from usaciv handles tiny polygons, but you need a suppression strategy (e.g. distribute the provincial residual, or mark as no-data).
- **Yields:** keep Karpathy's mapping, using CNAE-2009 sections:
  - Food = A
  - Production = B, C, D, E, F (check what Karpathy includes. He uses manufacturing + construction + mining; utilities are probably excluded)
  - Science = J + M
  - Culture = R (CNAE-2009). **Check the CNAE-2025 transition**: section letters may shift.
  - Gold = modelled GDP (see gap #1).
- **Licensing / attribution:** IGN/CNIG is CC BY 4.0. INE allows reuse with attribution ("Fuente: INE"). Check IGME and Observatorio terms. Keep a per-source Almanac entry with URL, date and size, as usaciv does.
- **UI language:** probably bilingual ES/EN. Decide early: it affects every label.

## 5. Suggested plan for the code session

1. Download and read `usaciv-source.zip`. Write `docs/usaciv-architecture.md` describing its pipeline stages, data contracts and front-end inputs.
2. Make the grid generic: projection, hex size, extent and inset definitions in config.
3. Build the Spain base: municipal boundaries (IGN), elevation (ETOPO1 or MDT), land cover (CORINE first, SIOSE later), Natural Earth hydro/roads.
4. Population + income lenses first (Padrón + ADRH). These are the highest-value, cleanest data and prove the hex sampling.
5. Metro areas (FUA) + job yields (Census activity).
6. Modelled GDP (Gold).
7. Resources: power plants, then mines.
8. Remaining lenses, then wonders/infrastructure ([UNVERIFIED] sources: verify each one first).
9. Almanac with full provenance.

## 6. Open questions for Jossi
- Hex size preference (detail vs readability)?
- FUA (EU standard) or Ministerio GAU for cities?
- Spanish only, English only, or bilingual?
- Include Canarias/Ceuta/Melilla from v1, or peninsula + Balearics first?
- Where will it be hosted (jossifresco.com subpath?)
