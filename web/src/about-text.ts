/** About page copy. Markup is our own (trusted); {placeholders} are filled with computed numbers. */
const es = {
  title: "Acerca de Hexpaña",
  intro:
    "Hexpaña es un mapa interactivo para explorar España con datos públicos: quién vive dónde, qué edad tiene, cuánto gana y de qué, si tiene trabajo y estudios, cómo son sus hogares y sus viviendas, cómo votó en 2023 y 2026 y cómo es su territorio. Funciona a cuatro escalas: hexágonos de igual superficie, municipios, distritos censales y hexágonos de 1 km² en las ciudades. Cada cifra procede de una fuente oficial registrada y la calcula código reproducible.",
  authorTitle: "Créditos",
  author:
    'Idea, dirección y revisión: <strong>Jose «Jossi» Fresco Benaim</strong> · ORCID <a href="https://orcid.org/0009-0000-2026-0836" target="_blank" rel="noopener">0009-0000-2026-0836</a>.<br>Código: <strong>Claude Opus 5.5</strong> (Anthropic), en <a href="https://claude.com/claude-code" target="_blank" rel="noopener">Claude Code</a>.<br>Código abierto, licencia MIT: <a href="https://github.com/Jossifresben/spainciv" target="_blank" rel="noopener">github.com/Jossifresben/spainciv</a>.',
  citeTitle: "Cómo citar",
  cite:
    'Fresco Benaim, J. (2026). <em>Hexpaña: España en un mapa hexagonal de igual superficie con datos públicos</em> (versión 1.0.0) [software]. Zenodo. <a href="https://doi.org/10.5281/zenodo.24702253" target="_blank" rel="noopener">https://doi.org/10.5281/zenodo.24702253</a>',
  creditTitle: "De dónde viene la idea",
  credit:
    'La idea de dibujar un país como un mosaico de hexágonos hecho solo con datos públicos es de <a href="https://karpathy.ai/usaciv/">usaciv</a>, de Andrej Karpathy, que lo hizo con Estados Unidos. Hexpaña es un diseño y una implementación independientes: no usa código, gráficos ni datos de usaciv, y su aspecto, sus indicadores y su método están pensados para España.',
  howTitle: "Cómo funciona",
  how1:
    "<strong>Fuentes.</strong> Casi todo procede del INE: el Padrón municipal (población de 2015 y 2025), el Atlas de Distribución de Renta de los Hogares (renta, desigualdad y demografía de 2024, hasta el nivel de sección censal), el Censo de Población y Viviendas de 2021 (también por sección), el Censo anual de población a 1 de enero de 2026 (pirámides por municipio) y la cartografía de las {sections} secciones censales a 1 de enero de 2025, más las de 2021 y 2023. Los resultados electorales son del Ministerio del Interior; la altitud, del modelo Copernicus; los nombres de los distritos, de OpenStreetMap. Cada descarga se registra con su dirección, fecha, tamaño y huella SHA-256.",
  how2:
    "<strong>Hexágonos de igual superficie.</strong> España se divide en {hexes} hexágonos de {km} km de vértice a vértice ({area} km² cada uno), trazados en una proyección de áreas iguales (Lambert azimutal sobre ETRS89, centrada en España). Canarias tiene su propia proyección para que sus hexágonos no se deformen. Al contrario que los municipios, todos los hexágonos pesan lo mismo en el mapa: un término enorme y casi vacío no domina la imagen.",
  how3:
    "<strong>Del dato al hexágono.</strong> Cada sección censal se cruza con los hexágonos y se reparte según la superficie que cae en cada uno. Los indicadores que existen por sección (edad, renta, hogares…) se calculan desde las secciones, así que se ven los contrastes dentro de una gran ciudad. La población del Padrón, que solo existe por municipio, se reparte según dónde vive la gente dentro del municipio (la población de sus secciones), no de forma uniforme.",
  how4:
    "<strong>Cuentas correctas.</strong> Cada indicador es el cociente de dos cantidades que se pueden sumar (personas, hogares, euros). El valor de un hexágono es la suma de numeradores entre la suma de denominadores, nunca una media de medias. La población se conserva: la suma de todos los hexágonos es la población de España. El peso de los salarios, las pensiones o las prestaciones en la renta se pondera por los euros de renta bruta de cada sección, no por sus habitantes.",
  how5:
    "<strong>Al acercarse, municipios.</strong> Con poco zoom se ven hexágonos; al acercarse, el mapa pasa a los {muns} municipios, con sus cifras oficiales exactas. La escala de color va del percentil 2 al 98 de los lugares mostrados, y la leyenda es un histograma que marca la media de España y el lugar seleccionado: al pasar el cursor por una barra se resaltan esos lugares (en los mapas de ganadores, la leyenda es la lista de partidos). Al elegir un lugar, el panel muestra primero su valor y después su perfil: cada indicador comparado con España. El buscador encuentra cualquier municipio o distrito: por su nombre (Chamberí, Triana) o, si no lo tiene, por ciudad y número («Málaga distrito 3»).",
  how6:
    "<strong>Más detalle en las ciudades.</strong> Cada hexágono grande con 100.000 habitantes o más ({parents} en total) se divide en hexágonos de {ckm} km de vértice a vértice (aproximadamente {carea} km²), {cities} en total. Se calculan igual que los grandes, desde las secciones censales, y suman exactamente lo mismo que el hexágono que sustituyen. Aparecen al acercarse a una ciudad; mientras se ven, todo el mapa usa su escala de color.",
  how7:
    "<strong>Relieve.</strong> El sombreado del relieve, que puede apagarse con el botón de la montaña, usa las teselas abiertas de Mapterhorn. La altitud media y la pendiente media se calculan aparte, desde el modelo de elevaciones Copernicus GLO-90 (píxeles de 90 m): para cada hexágono, hexágono urbano o municipio se promedian los píxeles de su tierra, ponderados por su superficie real. La pendiente media (y no la desviación típica de la altitud) se elige porque no depende del tamaño del lugar, así que España, un municipio y un hexágono son comparables.",
  how8:
    "<strong>Distritos.</strong> Al acercarse a una ciudad aparecen sus distritos censales del INE ({dcount} en {dmuns} municipios), con sus cifras oficiales del Atlas de Renta 2024, el Censo 2021 y las elecciones, y su puesto dentro de la ciudad. El INE los numera pero no los nombra: el nombre (Arganzuela, Chamberí…) viene de los límites de OpenStreetMap y solo se pone cuando ambos contornos coinciden en más de un 60 % y son el mejor par el uno del otro ({dnamed} distritos); si no, se muestra «distrito 2». Sus bordes y nombres siguen visibles sobre los hexágonos urbanos. La población y la densidad reparten el Padrón 2025 por secciones, y el cambio de población no existe por distrito.",
  how9:
    "<strong>Censo 2021.</strong> El paro, el empleo, los estudios, los jubilados, el lugar de nacimiento, el sexo, la dependencia y el envejecimiento, el estado civil, los hogares grandes y la vivienda vienen del Censo de 2021, que el INE publica para {csections} secciones censales en forma de proporciones. El mapa reconstruye las cantidades que hay detrás (personas de 16 años o más, activos, parados, viviendas) para poder sumarlas. Esas secciones son las de 2021 y no las de 2025, así que se cruzan aparte con los mismos hexágonos. Cada municipio suma sus secciones de 2021, y cada distrito recibe las secciones de 2021 según la superficie que cae dentro de su contorno actual, porque algunos distritos se han redibujado desde entonces. El INE oculta los indicadores de las secciones con menos de 100 habitantes ({chidden} secciones, {chiddenPeople} personas): no se imputan, así que {cmissing} municipios pequeños aparecen sin datos del Censo.",
  how10:
    "<strong>Elecciones generales.</strong> El 29 de noviembre de 2026 viene del informe de resultados provisionales del Ministerio del Interior (PDF), que da cada municipio, y los distritos de las grandes ciudades. El programa lee el PDF y comprueba cada cifra antes de usarla: en cada municipio, candidaturas + blancos + nulos = votantes; los municipios suman, lista a lista, cada provincia del informe; y las provincias, España. Las listas regionales se agrupan como el Ministerio (el PSC con el PSOE, los Comuns con el Frente Amplio…), y la agrupación reproduce exactamente las cifras nacionales del informe. Hay resultados por distrito en {vcities}: sus {vdist} distritos se emparejan por nombre con los distritos censales y se comprueba que su censo electoral cuadra con el de 2023. En el resto, el resultado es municipal y se reparte por hexágonos según dónde vive la gente. El 23 de julio de 2023 viene de los resultados definitivos por mesa electoral ({v23} secciones), colocados por sección censal como el Censo. Ninguno incluye el voto desde el extranjero. El ganador es la lista más votada; su color es más claro cuanto más ajustada fue la victoria. Los colores de los partidos se han comprobado para que los que se tocan en el mapa se distingan también con daltonismo.",
  how11:
    "<strong>Pirámides de población.</strong> Al elegir un municipio (o con España a la vista) aparece su pirámide: el porcentaje de su población en cada grupo de cinco años, hombres a la izquierda y mujeres a la derecha, con la nacionalidad extranjera en un tono más claro y la forma de España como línea para comparar. Viene del Censo anual de población del INE a 1 de enero de {pyear}, que no oculta ningún dato ni en los municipios más pequeños. De la misma tabla sale el indicador de hombres por cada 100 mujeres de 20 a 39 años.",
  lensesTitle: "Indicadores",
  colLens: "Indicador",
  colYear: "Año",
  colSpain: "España",
  colCoverage: "Municipios con dato",
  colImputed: "Secciones imputadas",
  imputedNote:
    "Secciones imputadas: secciones censales sin valor propio (el INE lo oculta por secreto estadístico) que toman el de su municipio. Solo existe en los indicadores del Atlas de Renta, que se publican por sección; un 0 significa que no hizo falta ninguna. «—»: no se aplica (datos municipales, del Censo 2021 o calculados del relieve).",
  colSource: "Fuente",
  sourcesTitle: "Fuentes y procedencia",
  sourcesIntro: "Los archivos exactos con los que se construyó esta versión. La huella SHA-256 permite comprobar que son los mismos.",
  colTitle: "Conjunto de datos",
  colRetrieved: "Descargado",
  colSize: "Tamaño",
  colSha: "SHA-256",
  colLicense: "Licencia",
  ineLicense: "Reutilización permitida citando «Fuente: INE» (aviso legal del INE)",
  manualNote: "(descargado a mano: el sitio no admite descargas automáticas)",
  interiorLicense: "Reutilización permitida citando «Fuente: Ministerio del Interior» (Ley 37/2007 y aviso legal del Ministerio)",
  limitsTitle: "Limitaciones",
  limit1:
    "El valor de un hexágono es un reparto calculado, no una medición: supone que, dentro de cada sección censal, la población se distribuye por igual.",
  limit2:
    "El índice de Gini no se puede sumar: en los hexágonos se muestra la media de sus secciones ponderada por población, no la desigualdad real del hexágono.",
  limit3:
    "El INE no publica algunos datos de secciones o municipios muy pequeños. Cuando falta el dato de una sección se usa el de su municipio (la tabla de indicadores dice cuántas veces); si también falta, el lugar aparece rayado como «sin datos», nunca como cero.",
  limit4:
    "Los años no coinciden: la población es de 2025; la renta y la demografía, de 2024; el trabajo, los estudios y la vivienda, del Censo a 1 de enero de 2021, en plena pandemia; las pirámides y la proporción de hombres jóvenes, de 2026; las elecciones, de 2023 y 2026. {new} municipios creados después de 2015 no tienen cambio de población, y {merged} códigos antiguos del Padrón corresponden a municipios fusionados, sin población actual.",
  limit5: "«Población extranjera» mide la nacionalidad (2024); «Nacidos en el extranjero», el lugar de nacimiento (Censo 2021).",
  limit6: "El modelo Copernicus es de superficie: en ciudades y bosques incluye edificios y árboles, así que la altitud y la pendiente allí son algo mayores que las del suelo.",
  limit7:
    "El dato del Censo usado aquí no separa las segundas residencias de las viviendas vacías. Las pensiones y las prestaciones por desempleo como parte de la renta no tienen datos en el País Vasco. La renta baja sale de datos tributarios y no equivale a la tasa oficial de riesgo de pobreza.",
  limit8:
    "El recuento de 2026 es provisional: el resultado oficial es el que proclaman las juntas electorales. La Vansa i Fórnols (Lleida) no aparece en él. UPN-PP, la coalición del PP en Navarra, se cuenta con el PP; al compararlo con 2023 se suma UPN al PP de 2023, así que en Navarra el mapa de cambios no coincide con el de ganadores de 2023, donde UPN y PP eran listas distintas. Sumar (2023) y el Frente Amplio (2026) no se comparan.",
  techTitle: "Tecnología",
  tech:
    "Datos procesados con Python (geopandas, shapely, pyproj) y mapshaper; mapa con MapLibre GL y teselas de OpenFreeMap (© OpenMapTiles, © colaboradores de OpenStreetMap). Es un sitio estático: sin servidor propio ni base de datos. Los valores de cada grupo de indicadores se descargan solo cuando se usan. Funciona en el móvil, aunque se ve mejor en un ordenador. El mapa recuerda en este navegador la última vista y el lugar elegido (almacenamiento local) para volver ahí en la próxima visita; no se envía a ningún servidor.",
  builtTitle: "Cómo se hizo",
  built:
    "La primera versión se hizo el 30 de noviembre de 2026 en una sola sesión de Claude Code, a partir de un estudio de viabilidad sin código: hexágonos y municipios, diez indicadores, en español y en inglés. La 0.2.0 sumó esa misma noche la ficha centrada en el lugar, los hexágonos urbanos, los distritos, el relieve, el diseño para móviles y la publicación en la web. La 0.3.0 trajo el Censo 2021 y las fuentes de la renta; la 1.0.0, las elecciones de 2023 y 2026, las pirámides de población, más indicadores demográficos y la búsqueda de distritos.",
  builtTable:
    '<table class="data-table"><thead><tr><th>Versión</th><th>Fecha</th><th class="num">Tiempo de reloj</th><th class="num">Trabajo de Claude</th></tr></thead><tbody><tr><td>Primera</td><td>30 nov 2026</td><td class="num">1 h 23 min 53 s</td><td class="num">47 min 11 s</td></tr><tr><td>0.2.0</td><td>30 nov–1 dic</td><td class="num">4 h 00 min 43 s</td><td class="num">1 h 24 min 52 s</td></tr><tr><td>0.3.0</td><td>1 dic</td><td class="num">58 min 00 s</td><td class="num">18 min 35 s</td></tr><tr><td>1.0.0</td><td>1 dic</td><td class="num">2 h 38 min 03 s</td><td class="num">1 h 11 min 12 s</td></tr><tr><td colspan="3"><strong>De la primera a la 1.0.0</strong></td><td class="num"><strong>3 h 41 min 51 s</strong></td></tr></tbody></table>',
  builtNote:
    "El tiempo de reloj va del primer mensaje sobre cada versión hasta su publicación en Zenodo e incluye el tiempo de revisar, probar y responder. El trabajo de Claude suma solo los tramos en que Claude trabajaba, con lo que tardaron en correr los comandos y las descargas, y deja fuera la espera de respuestas. Las dos cifras salen del registro de la sesión, sumadas por un script.",
  licenseTitle: "Licencia",
  license: "Código bajo licencia MIT. Datos: © INE, reutilización permitida citando la fuente («Fuente: INE»). Elevación: Copernicus DEM GLO-90, © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, proporcionado bajo COPERNICUS por la Unión Europea y la ESA. Nombres de distritos: © colaboradores de OpenStreetMap (ODbL). Sombreado del relieve: Mapterhorn. Resultados electorales: Ministerio del Interior, reutilización permitida citando la fuente («Fuente: Ministerio del Interior»).",
  back: "← Volver al mapa",
  generated: "Datos generados el {d}.",
};

const en: typeof es = {
  title: "About Hexpaña",
  intro:
    "Hexpaña is an interactive map for exploring Spain through public data: who lives where, how old they are, what they earn and from what, whether they have work and higher education, what their households and homes look like, how they voted in 2023 and 2026, and what the land is like. It works at four scales: equal-area hexagons, municipalities, census districts and 1 km² hexagons in cities. Every figure comes from a recorded official source and is computed by reproducible code.",
  authorTitle: "Credits",
  author:
    'Concept, direction and review: <strong>Jose "Jossi" Fresco Benaim</strong> · ORCID <a href="https://orcid.org/0009-0000-2026-0836" target="_blank" rel="noopener">0009-0000-2026-0836</a>.<br>Code: <strong>Claude Opus 5.5</strong> (Anthropic), in <a href="https://claude.com/claude-code" target="_blank" rel="noopener">Claude Code</a>.<br>Open source, MIT licence: <a href="https://github.com/Jossifresben/spainciv" target="_blank" rel="noopener">github.com/Jossifresben/spainciv</a>.',
  citeTitle: "How to cite",
  cite:
    'Fresco Benaim, J. (2026). <em>Hexpaña: Spain as an equal-area hex map built from public data</em> (version 1.0.0) [software]. Zenodo. <a href="https://doi.org/10.5281/zenodo.24702253" target="_blank" rel="noopener">https://doi.org/10.5281/zenodo.24702253</a>',
  creditTitle: "Where the idea comes from",
  credit:
    'The idea of drawing a country as a mosaic of hexagons built only from public data comes from Andrej Karpathy\'s <a href="https://karpathy.ai/usaciv/">usaciv</a>, which did it for the United States. Hexpaña is an independent design and implementation: it uses no code, graphics or data from usaciv, and its look, indicators and method are designed for Spain.',
  howTitle: "How it works",
  how1:
    "<strong>Sources.</strong> Most of it comes from INE, Spain's statistics office: the municipal register (population in 2015 and 2025), the Household Income Distribution Atlas (2024 income, inequality and demographics, down to census sections), the 2021 Population and Housing Census (also per section), the Annual Population Census on 1 January 2026 (pyramids per municipality) and the boundaries of the {sections} census sections on 1 January 2025, plus those of 2021 and 2023. Election results come from the Interior Ministry; elevation from the Copernicus model; district names from OpenStreetMap. Each download is recorded with its address, date, size and SHA-256 fingerprint.",
  how2:
    "<strong>Equal-area hexagons.</strong> Spain is divided into {hexes} hexagons, {km} km corner to corner ({area} km² each), drawn on an equal-area projection (Lambert azimuthal on ETRS89, centred on Spain). The Canary Islands get their own projection so their hexagons keep their shape. Unlike municipalities, every hexagon weighs the same on the map, so a huge, nearly empty municipality doesn't dominate the picture.",
  how3:
    "<strong>From data to hexagon.</strong> Each census section is intersected with the hexagons and split by the area that falls in each one. Indicators that exist per section (age, income, households…) are computed from the sections, so you can see the contrasts inside a big city. Register population, which only exists per municipality, is spread according to where people live within the municipality (its sections' population), not evenly.",
  how4:
    "<strong>Sums done right.</strong> Every indicator is a ratio of two quantities that can be added up (people, households, euros). A hexagon's value is the sum of numerators over the sum of denominators, never an average of averages. Population is conserved: all the hexagons add up to Spain's population. The share of income from wages, pensions or benefits is weighted by each section's euros of gross income, not by its residents.",
  how5:
    "<strong>Zoom in for municipalities.</strong> Zoomed out you see hexagons; zoom in and the map switches to the {muns} municipalities with their exact official figures. The colour scale spans the 2nd to 98th percentile of the places shown, and the legend is a histogram that marks Spain's average and the selected place: hover a bar to highlight those places (on the winner maps, the legend is the list of parties). Pick a place and the panel shows its value first, then its profile: every indicator compared with Spain. The search box finds any municipality or district: by name (Chamberí, Triana) or, for unnamed ones, by city and number (\"Málaga district 3\").",
  how6:
    "<strong>More detail in cities.</strong> Every big hexagon with 100,000 or more residents ({parents} of them) is split into hexagons {ckm} km corner to corner (about {carea} km²), {cities} in all. They are computed like the big ones, from census sections, and add up exactly to the hexagon they replace. They appear as you zoom into a city; while they are on screen, the whole map uses their colour scale.",
  how7:
    "<strong>Relief.</strong> The relief shading, which the mountain button turns off, uses Mapterhorn's open terrain tiles. Average elevation and average slope are computed separately, from the Copernicus GLO-90 elevation model (90 m pixels): for every hexagon, city hexagon or municipality, the pixels on its land are averaged, weighted by their true area. Average slope (rather than the spread of elevations) is used because it does not depend on the size of the place, so Spain, a municipality and a hexagon are comparable.",
  how8:
    "<strong>Districts.</strong> Zoom into a city and its INE census districts appear ({dcount} in {dmuns} municipalities), with their official figures from the 2024 Income Atlas, the 2021 Census and the elections, and their rank within the city. INE numbers them but does not name them: names (Arganzuela, Chamberí…) come from OpenStreetMap boundaries and are used only where both outlines overlap by more than 60% and are each other's best match ({dnamed} districts); otherwise the district shows as \"district 2\". Their borders and names stay visible over the city hexagons. Population and density spread the 2025 register by section, and population change does not exist per district.",
  how9:
    "<strong>2021 Census.</strong> Unemployment, employment, education, retirement, place of birth, sex, dependency and ageing, marital status, large households and housing come from the 2021 Census, which INE publishes for {csections} census sections as proportions. The map rebuilds the counts behind them (people aged 16 or over, active, unemployed, dwellings) so they can be added up. Those sections are the 2021 ones, not the 2025 ones, so they are overlaid separately on the same hexagons. Each municipality adds up its 2021 sections, and each district receives the 2021 sections by the area that falls inside its current outline, because some districts have been redrawn since. INE hides the indicators of sections with fewer than 100 residents ({chidden} sections, {chiddenPeople} people): nothing is imputed, so {cmissing} small municipalities show no Census data.",
  how10:
    "<strong>General elections.</strong> 29 November 2026 comes from the Interior Ministry's provisional results report (a PDF), which lists every municipality, and the districts of the big cities. The pipeline reads the PDF and checks every figure before using it: in each municipality, lists + blank + invalid = voters; the municipalities add up, list by list, to every province in the report; and the provinces to Spain. Regional lists are grouped as the Ministry does (the PSC with the PSOE, Comuns with Frente Amplio…), and the grouping reproduces the report's national figures exactly. There are district results in {vcities}: their {vdist} districts are paired by name with the census districts, and each one's electorate is checked against 2023. Elsewhere the result is per municipality, spread over hexagons by where people live. 23 July 2023 comes from the final results per polling station ({v23} sections), placed by census section like the Census. Neither includes votes cast from abroad. The winner is the list with most votes; its colour is paler the closer the result. The party colours were checked so that parties that border each other on the map stay distinct with colour blindness too.",
  how11:
    "<strong>Population pyramids.</strong> Pick a municipality (or look at Spain) and its pyramid appears: the share of its population in each five-year age group, men on the left and women on the right, foreign nationals in a lighter shade, and Spain's shape as a line to compare. It comes from INE's Annual Population Census on 1 January {pyear}, which hides nothing even in the smallest municipalities. The same table gives the men per 100 women aged 20 to 39 indicator.",
  lensesTitle: "Indicators",
  colLens: "Indicator",
  colYear: "Year",
  colSpain: "Spain",
  colCoverage: "Municipalities with data",
  colImputed: "Imputed sections",
  imputedNote:
    "Imputed sections: census sections without a value of their own (INE withholds it for confidentiality) that take their municipality's value. It only exists for the Income Atlas indicators, which are published per section; 0 means none was needed. \"—\": not applicable (municipal data, the 2021 Census, or computed from the terrain).",
  colSource: "Source",
  sourcesTitle: "Sources and provenance",
  sourcesIntro: "The exact files this version was built from. The SHA-256 fingerprint lets you check they are the same.",
  colTitle: "Dataset",
  colRetrieved: "Retrieved",
  colSize: "Size",
  colSha: "SHA-256",
  colLicense: "Licence",
  ineLicense: "Reuse permitted with attribution, \"Fuente: INE\" (INE legal notice)",
  manualNote: "(downloaded by hand: the site does not allow automated downloads)",
  interiorLicense: "Reuse permitted with attribution, \"Fuente: Ministerio del Interior\" (Law 37/2007 and the Ministry's legal notice)",
  limitsTitle: "Limitations",
  limit1:
    "A hexagon's value is a computed allocation, not a measurement: it assumes people are spread evenly within each census section.",
  limit2:
    "The Gini index can't be added up: for hexagons it shows the population-weighted mean of their sections, not the hexagon's true inequality.",
  limit3:
    "INE withholds some figures for very small sections or municipalities. When a section's value is missing, its municipality's is used (the indicator table says how often); when that is missing too, the place is hatched as \"no data\", never shown as zero.",
  limit4:
    "Years differ: population is from 2025; income and demographics from 2024; work, education and housing from the Census at 1 January 2021, in the middle of the pandemic; pyramids and the young-men ratio from 2026; elections from 2023 and 2026. {new} municipalities created after 2015 have no population change, and {merged} old register codes belong to merged municipalities with no current population.",
  limit5: "\"Foreign nationals\" measures nationality (2024); \"Born abroad\" measures place of birth (2021 Census).",
  limit6: "The Copernicus model is a surface model: in cities and forests it includes buildings and trees, so elevation and slope there are slightly higher than the bare ground.",
  limit7:
    "The Census figure used here does not separate second homes from empty homes. Pensions and unemployment benefits as a share of income have no data for the Basque Country. Low income comes from tax records and is not the official at-risk-of-poverty rate.",
  limit8:
    "The 2026 count is provisional: the official result is the one the electoral boards proclaim. La Vansa i Fórnols (Lleida) is missing from it. UPN-PP, the PP's coalition in Navarra, counts with the PP; compared with 2023, UPN is added to 2023's PP, so in Navarra the change map differs from the 2023 winners, where UPN and PP were separate lists. Sumar (2023) and Frente Amplio (2026) are not compared.",
  techTitle: "Technology",
  tech:
    "Data processed with Python (geopandas, shapely, pyproj) and mapshaper; map drawn with MapLibre GL on OpenFreeMap tiles (© OpenMapTiles, © OpenStreetMap contributors). It is a static site: no server of its own, no database. Each group of indicators downloads only when it is used. It works on phones, though it is best on a computer. The map remembers your last view and selected place in this browser (local storage) to reopen there on your next visit; nothing is sent to any server.",
  builtTitle: "How it was built",
  built:
    "The first version was built on 30 November 2026 in a single Claude Code session, starting from a feasibility study with no code: hexagons and municipalities, ten indicators, in Spanish and English. Version 0.2.0 added, the same evening, the place-first layout, city hexagons, districts, relief, the phone layout and the public website. 0.3.0 brought the 2021 Census and the sources of income; 1.0.0, the 2023 and 2026 elections, population pyramids, more demographic indicators and district search.",
  builtTable:
    '<table class="data-table"><thead><tr><th>Version</th><th>Date</th><th class="num">Clock time</th><th class="num">Claude’s working time</th></tr></thead><tbody><tr><td>First</td><td>30 Nov 2026</td><td class="num">1 h 23 min 53 s</td><td class="num">47 min 11 s</td></tr><tr><td>0.2.0</td><td>30 Nov–1 Dec</td><td class="num">4 h 00 min 43 s</td><td class="num">1 h 24 min 52 s</td></tr><tr><td>0.3.0</td><td>1 Dec</td><td class="num">58 min 00 s</td><td class="num">18 min 35 s</td></tr><tr><td>1.0.0</td><td>1 Dec</td><td class="num">2 h 38 min 03 s</td><td class="num">1 h 11 min 12 s</td></tr><tr><td colspan="3"><strong>From the first to 1.0.0</strong></td><td class="num"><strong>3 h 41 min 51 s</strong></td></tr></tbody></table>',
  builtNote:
    "Clock time runs from the first message about each version to its publication on Zenodo, and includes the time spent reviewing, testing and replying. Claude’s working time adds up only the stretches when Claude was at work, including the time commands and downloads took to run, and leaves out time spent waiting for an answer. Both figures come from the session log, added up by a script.",
  licenseTitle: "Licence",
  license: "Code under the MIT licence. Data: © INE, reuse permitted with attribution (\"Fuente: INE\"). Elevation: Copernicus DEM GLO-90, © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA. District names: © OpenStreetMap contributors (ODbL). Relief shading: Mapterhorn. Election results: Interior Ministry, reuse permitted with attribution (\"Fuente: Ministerio del Interior\").",
  back: "← Back to the map",
  generated: "Data built on {d}.",
};

export const ABOUT = { es, en };
export type AboutKey = keyof typeof es;
