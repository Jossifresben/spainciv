import "./styles.css";
import { placeLabel, renderHeadline, renderProfile, subjectOf } from "./card";
import { buildLayerData, esc, sourceLabel, type Ctx, type Value } from "./context";
import { formatNumber, formatValue } from "./format";
import { detectLang, t, type Key } from "./i18n";
import { CanaryInset } from "./inset";
import { homePadding } from "./framing";
import { GroupLoader, type ValuesFile } from "./groups";
import { renderPyramid, type PyramidFile } from "./pyramid";
import { setupMobileNotice } from "./notice";
import { renderLegend } from "./legend";
import { renderPartyLegend } from "./legend-party";
import { AtlasMap, CANARIAS, CEUTA_MELILLA, PENINSULA } from "./map";
import { renderLensSelect, renderRanking, renderViewSeg, setupSearch } from "./panel";
import { makeDistrictPlaces, makePlaces } from "./search";
import type { Kind, Lang, Meta, PlacesFile, Props, Selection, View } from "./types";
import { categoryColor, colorFor, valueColor } from "./scale";
import { loadSavedView, saveView } from "./lastview";
import { setupSheet } from "./sheet";
import { readState, writeState } from "./url";

type FC = { type: "FeatureCollection"; features: { id: number; properties: Props; geometry: { coordinates: number[][][] } }[] };

const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;

async function getJSON<T>(path: string): Promise<T> {
  const r = await fetch(path);
  if (!r.ok) throw new Error(`${path}: HTTP ${r.status}`);
  return (await r.json()) as T;
}

const isMobile = () => matchMedia("(max-width: 760px)").matches;
const padding = () =>
  isMobile()
    ? { top: 64, bottom: 164, left: 12, right: 12 } // one-row top bar; collapsed sheet + colour bar
    : { top: 76, bottom: 64, left: 424, right: 48 };

const home = () => homePadding(innerWidth, innerHeight, isMobile());

/** The language a page itself declares (only en.html does). */
function pageLang(): Lang | undefined {
  const v = document.querySelector<HTMLMetaElement>('meta[name="hexpana-lang"]')?.content;
  return v === "en" || v === "es" ? v : undefined;
}

async function boot(): Promise<void> {
  const url = readState(location.search);
  const sharedView = location.hash.length > 1; // MapLibre writes its own hash on load, so read it first
  // A shared link (position or place in the URL) wins; otherwise reopen where this browser left off.
  const saved = !sharedView && !url.place ? loadSavedView() : null;
  const state: { lang: Lang; lens: string; view: View; sel: Selection | null } = {
    // /en (en.html) opens in English; the root page follows the link, then the stored choice, then the browser.
    lang: url.lang ?? pageLang() ?? detectLang(navigator.languages ?? [navigator.language], localStorage.getItem("lang")),
    lens: url.lens ?? "density",
    view: url.view ?? "auto",
    sel: null,
  };
  const [meta, hexes, boundaries, placesFile] = await Promise.all([
    getJSON<Meta>("data/meta.json"),
    getJSON<FC>("data/hexes.geojson"),
    getJSON<FC>("data/boundaries.geojson"),
    getJSON<PlacesFile>("data/places.json"),
  ]);
  if (!meta.lenses.some((l) => l.id === state.lens)) state.lens = "density";
  const places = makePlaces(placesFile.places);
  const ctx: Ctx = {
    meta,
    lenses: new Map(meta.lenses.map((l) => [l.id, l])),
    places,
    placeByCode: new Map(places.map((p) => [p.code, p])),
    placesFile,
    hexByKey: new Map(hexes.features.map((f) => [String(f.properties.h), f.properties])),
    hexValues: new Map(),
    muns: null,
    cities: null,
    districts: null,
    districtRows: new Map((placesFile.districts ?? []).map((r) => [r[0], r])),
    searchable: [...places, ...makeDistrictPlaces(placesFile.districts ?? [], (c) => places.find((p) => p.code === c)?.name ?? "")],
  };
  const lens = () => ctx.lenses.get(state.lens)!;

  // --- lens values load one group at a time (data/v/{group}-{kind}.json) ------------
  const features: Partial<Record<Kind, FC["features"]>> = { hex: hexes.features };
  const layerFC: Partial<Record<Kind, FC>> = { hex: hexes };
  const pendingRefresh = new Set<Kind>();
  const groups = new GroupLoader((path) => getJSON<ValuesFile>(path), (kind) => {
    const f = features[kind]!;
    if (kind === "hex") ctx.hexValues = new Map(meta.lenses.map((l) => [l.id, f.map((x) => x.properties[l.id] as Value)]));
    else ctx[kind === "mun" ? "muns" : kind === "dis" ? "districts" : "cities"] = buildLayerData(f, meta.lenses, kind === "city" ? "h" : "c");
    // One setData per layer per frame, however many groups arrive together.
    if (!pendingRefresh.size) requestAnimationFrame(() => {
      for (const k of pendingRefresh) {
        atlas.refreshData(k, layerFC[k] as never);
        if (k === "hex") void inset.refresh();
      }
      pendingRefresh.clear();
    });
    pendingRefresh.add(kind);
  });
  const loadedKinds = () => (Object.keys(features) as Kind[]);
  /** The current lens's values on every layer loaded so far. */
  const ensureLens = () => Promise.all(loadedKinds().map((k) => groups.ensure(k, lens().group, features[k]!)));
  /** Every group for one layer: what a place's profile lists. */
  const ensureProfile = (kind: Kind) =>
    features[kind] ? Promise.all([...new Set(meta.lenses.map((l) => l.group))].map((g) => groups.ensure(kind, g, features[kind]!))) : Promise.resolve([]);

  const atlas = new AtlasMap({
    container: $("map"),
    hexes: hexes as never,
    boundaries: boundaries as never,
    lang: state.lang,
    padding,
    homePadding: home,
    initialView: saved ? { center: [saved.lng, saved.lat], zoom: saved.zoom } : undefined,
    onSelect: (sel) => select(sel, false),
    onHover: tooltip,
    onActiveChange: () => drawLegend(),
  });
  const sheet = setupSheet($("panel"), [$("sheet-handle"), $("peek")]);
  const inset = new CanaryInset($("inset-map"), hexes as never, () => atlas.goTo(CANARIAS));
  if (import.meta.env.DEV) Object.assign(window, { __hexpana: { atlas, inset, ctx, state } });

  // --- rendering -----------------------------------------------------------------
  function drawChrome(): void {
    document.documentElement.lang = state.lang;
    document.title = `${t("app.title", state.lang)} · ${t("app.tagline", state.lang)}`;
    document.querySelectorAll<HTMLElement>("[data-i18n]").forEach((el) => (el.textContent = t(el.dataset.i18n as Key, state.lang)));
    const search = $<HTMLInputElement>("search");
    search.placeholder = t("search.placeholder", state.lang);
    search.setAttribute("aria-label", t("search.label", state.lang));
    const lb = $("lang-btn");
    lb.textContent = t("lang.switch", state.lang);
    lb.setAttribute("aria-label", t("lang.switchLabel", state.lang));
    $<HTMLAnchorElement>("about-link").href = `about.html?lang=${state.lang}`;
    $("nav-peninsula").title = t("nav.peninsulaLabel", state.lang);
    atlas.setReliefLabel(t("relief.label", state.lang));
    $("more-btn").setAttribute("aria-label", t("menu.more", state.lang));
    $("sheet-handle").setAttribute("aria-label", t("sheet.toggle", state.lang));
  }

  function drawLegend(): void {
    const kind = atlas.active();
    const layer = kind === "mun" ? ctx.muns : kind === "city" ? ctx.cities : kind === "dis" ? ctx.districts : null;
    const values = layer ? layer.values.get(state.lens)! : ctx.hexValues.get(state.lens)!;
    const s = subjectOf(ctx, state.sel, state.lang);
    const v = s?.props?.[state.lens];
    const place = s?.props ? { name: s.name, value: typeof v === "number" || typeof v === "string" ? v : null } : null;
    const common = { el: $("legend"), lens: lens(), kind, values, lang: state.lang, source: sourceLabel(ctx, lens()), place };
    if (lens().scale === "categorical") renderPartyLegend({ ...common, onHover: (p) => atlas.highlight(p) });
    else renderLegend({ ...common, values: values.map((v) => (typeof v === "number" ? v : null)),
      place: place && { name: place.name, value: typeof place.value === "number" ? place.value : null }, onHover: (r) => atlas.highlight(r) });
  }

  const cardHandlers = {
    onLens: setLens,
    onPlace: (code: string) => select({ kind: "mun", key: code }, true),
    onClose: () => select(null, false),
    onDistrict: (code: string) => select({ kind: "dis", key: code }, true),
  };

  /** Headline, extremes (only for Spain), profile and the legend's place marker. */
  function drawSelection(): void {
    renderHeadline($("headline"), ctx, state.sel, lens(), state.lang, cardHandlers);
    renderProfile($("profile"), ctx, state.sel, lens(), state.lang, cardHandlers);
    $("ranking").hidden = state.sel !== null;
    drawPeek();
    drawLegend();
    void drawPyramid();
  }

  const pyramids = new Map<string, Promise<PyramidFile>>();
  /** Spain's pyramid when nothing is selected, a municipality's when one is (its province's file loads once). */
  async function drawPyramid(): Promise<void> {
    const el = $("pyramid");
    const sel = state.sel;
    if (sel && sel.kind !== "mun") { el.hidden = true; return; }
    const py = meta.pyramid;
    let counts = py.spain;
    let name = t("spain.title", state.lang);
    if (sel) {
      const prov = sel.key.slice(0, 2);
      if (!pyramids.has(prov)) pyramids.set(prov, getJSON<PyramidFile>(`data/pyramid/${prov}.json`));
      const file = await pyramids.get(prov)!.catch(() => null);
      if (state.sel !== sel) return; // the selection changed while the file loaded
      if (!file?.m[sel.key]) { el.hidden = true; return; }
      counts = file.m[sel.key];
      name = ctx.placeByCode.get(sel.key)?.name ?? sel.key;
    }
    renderPyramid(el, counts, py.spain, py.ages, py.year, name, state.lang);
    el.hidden = false;
  }

  /** The phone's collapsed sheet: the place (or Spain) and its value, plus a search button. */
  function drawPeek(): void {
    const l = lens();
    const s = subjectOf(ctx, state.sel, state.lang);
    const raw = s ? s.props?.[l.id] : l.national;
    const v = typeof raw === "number" || typeof raw === "string" ? raw : null;
    const color = s ? valueColor(s.props, l, l.domain[s.kind]) : l.scale === "categorical"
      ? categoryColor(l.national, ctx.meta.elections[l.id === "win23" ? "nationalMargin23" : "nationalMargin26"], l)
      : colorFor(typeof v === "number" ? v : null, l, l.domain.hex);
    const name = s ? s.name : t("spain.title", state.lang);
    const where = s ? s.kicker : t("spain.kicker", state.lang);
    $("peek").innerHTML = `<div class="peek-text">
        <div class="peek-name"><strong>${esc(name)}</strong>${where ? ` <span class="muted">· ${esc(where)}</span>` : ""}</div>
        <div class="peek-value"><span class="swatch-sm${v === null ? " nodata" : ""}" style="background:${color}"></span>
          <strong>${esc(formatValue(v, l, state.lang))}</strong> <span class="muted">${esc(t(`lens.${l.id}.label` as Key, state.lang))}</span></div>
      </div>
      <button class="peek-search" aria-label="${esc(t("search.open", state.lang))}"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg></button>`;
    $("peek").querySelector(".peek-search")?.addEventListener("click", () => {
      sheet.set("half");
      setTimeout(() => $<HTMLInputElement>("search").focus(), 280);
    });
  }

  function drawRanking(): void {
    renderRanking($("ranking"), ctx, lens(), state.lang, (code) => select({ kind: "mun", key: code }, true));
  }

  function drawPanel(): void {
    renderLensSelect($<HTMLSelectElement>("lens-select"), ctx, state.lens, state.lang, setLens);
    renderViewSeg($("view-seg"), state.view, state.lang, setView);
    drawRanking();
    drawSelection();
  }

  function syncUrl(): void {
    const q = writeState({ lang: state.lang, lens: state.lens, place: state.sel?.key, view: state.view === "auto" ? undefined : state.view });
    // Absolute path: on /en the page has <base href="/">, and a bare "?…" would resolve to the root page.
    history.replaceState(history.state, "", `${location.pathname}${q ? "?" + q : ""}${location.hash}`);
  }

  // --- actions -------------------------------------------------------------------
  async function setLens(id: string): Promise<void> {
    state.lens = id;
    renderLensSelect($<HTMLSelectElement>("lens-select"), ctx, state.lens, state.lang, setLens);
    await ensureLens();
    if (state.lens !== id) return; // another lens was picked while this one loaded
    atlas.setLens(lens());
    void inset.setLens(lens());
    drawPanel();
    syncUrl();
  }

  /** Load the finer layers this zoom and view need: districts (borders and names show in every view), city hexagons. */
  function loadFiner(): void {
    const z = atlas.map.getZoom();
    if (z >= 8.3) void ensureDistricts();
    if (z >= 9.5 && state.view !== "mun") void ensureCities();
  }

  function setView(v: View): void {
    state.view = v;
    if (v !== "hex") void ensureMuns();
    loadFiner(); // switching view without moving the map must still bring in its layers
    atlas.setView(v);
    renderViewSeg($("view-seg"), state.view, state.lang, setView);
    drawLegend();
    syncUrl();
  }

  function setLang(l: Lang): void {
    state.lang = l;
    localStorage.setItem("lang", l);
    atlas.setLang(l);
    drawChrome();
    drawPanel();
    syncUrl();
  }

  function select(sel: Selection | null, fly: boolean): void {
    state.sel = sel;
    atlas.select(sel);
    if (sel?.kind === "dis") {
      void ensureDistricts().then(drawSelection);
      const r = ctx.districtRows.get(sel.key);
      if (fly && r) atlas.fitBbox([r[5], r[6], r[7], r[8]], 12);
    } else if (sel?.kind === "mun") {
      void ensureMuns().then(drawSelection);
      const p = ctx.placeByCode.get(sel.key);
      if (fly && p) atlas.fitBbox(p.bbox);
    } else if (sel && fly) {
      const f = (sel.kind === "city" ? cityFeatures : hexes.features).find((x) => x.properties.h === sel.key);
      if (f) {
        const xs = f.geometry.coordinates[0].map((c) => c[0]);
        const ys = f.geometry.coordinates[0].map((c) => c[1]);
        atlas.fitBbox([Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)], sel.kind === "city" ? 11.5 : 8);
      }
    }
    drawSelection();
    if (sel) void layerReady(sel.kind).then(() => ensureProfile(sel.kind)).then(() => { if (state.sel === sel) drawSelection(); });
    $("panel").querySelector(".panel-body")?.scrollTo({ top: 0 });
    remember();
    syncUrl();
  }

  /** A layer's features, loaded (with the current lens's group) when first needed. */
  function layerReady(kind: Kind): Promise<void> {
    return kind === "mun" ? ensureMuns() : kind === "dis" ? ensureDistricts() : kind === "city" ? ensureCities() : Promise.resolve();
  }

  let munsPromise: Promise<void> | null = null;
  function ensureMuns(): Promise<void> {
    munsPromise ??= getJSON<FC>("data/municipalities.geojson").then(async (fc) => {
      features.mun = fc.features;
      layerFC.mun = fc;
      await groups.ensure("mun", lens().group, fc.features);
      ctx.muns = buildLayerData(fc.features, meta.lenses, "c");
      atlas.setMunicipalities(fc as never);
      drawRanking();
      drawSelection();
    });
    return munsPromise;
  }

  let districtsPromise: Promise<void> | null = null;
  /** Census districts load the first time the map zooms into a city (or a link or search names one). */
  function ensureDistricts(): Promise<void> {
    districtsPromise ??= getJSON<FC>("data/districts.geojson").then(async (fc) => {
      features.dis = fc.features;
      layerFC.dis = fc;
      await groups.ensure("dis", lens().group, fc.features);
      ctx.districts = buildLayerData(fc.features, meta.lenses, "c");
      const labels = {
        type: "FeatureCollection",
        features: [...ctx.districtRows.values()].filter((r) => r[1]).map((r) => ({
          type: "Feature", properties: { n: r[1], pop: r[9] ?? 0 }, geometry: { type: "Point", coordinates: [r[3], r[4]] },
        })),
      };
      atlas.setDistricts(fc as never, labels as never);
      drawSelection();
    });
    return districtsPromise;
  }

  let cityFeatures: FC["features"] = [];
  let citiesPromise: Promise<void> | null = null;
  /** City hexagons load the first time the map zooms in close (or a link names one). */
  function ensureCities(): Promise<void> {
    citiesPromise ??= getJSON<FC>("data/cities.geojson").then(async (fc) => {
      cityFeatures = fc.features;
      features.city = fc.features;
      layerFC.city = fc;
      await groups.ensure("city", lens().group, fc.features);
      ctx.cities = buildLayerData(fc.features, meta.lenses, "h");
      atlas.setCities(fc as never);
      drawSelection();
    });
    return citiesPromise;
  }

  /** Select a place by id, loading the layer it lives in first. */
  function openPlace(key: string, fly: boolean): void {
    if (/^\d{7}$/.test(key)) void ensureDistricts().then(() => { if (ctx.districts?.props.has(key)) select({ kind: "dis", key }, fly); });
    else if (/^[PC]c/.test(key)) void ensureCities().then(() => { if (ctx.cities?.props.has(key)) select({ kind: "city", key }, fly); });
    else if (/^\d{5}$/.test(key)) select({ kind: "mun", key }, fly);
    else if (ctx.hexByKey.has(key)) select({ kind: "hex", key }, fly);
  }

  /** Remember the map position and selected place in this browser, for the next visit. */
  function remember(): void {
    const c = atlas.map.getCenter();
    saveView({ lng: c.lng, lat: c.lat, zoom: atlas.map.getZoom(), place: state.sel?.key });
  }

  function tooltip(props: Props | null, kind: Kind, point: { x: number; y: number }): void {
    const tip = $("tooltip");
    if (!props || isMobile()) { tip.hidden = true; return; }
    const l = placeLabel(ctx, kind, props, state.lang);
    tip.innerHTML = `<strong>${esc(l.name)}</strong>${l.context ? ` <span class="muted">· ${esc(l.context)}</span>` : ""}`
      + `<br>${esc(formatValue(props[state.lens] as Value, lens(), state.lang))}${
        typeof props[state.lens + "m"] === "number" && props[state.lens] !== "=" && props[state.lens] !== "TIE"
          ? ` <span class="muted">· ${esc(t("card.margin", state.lang, { p: formatNumber(props[state.lens + "m"] as number, 1, state.lang) }))}</span>` : ""}`
      + (l.size ? `<div class="muted tip-size">⬡ ${esc(l.size)}</div>` : "");
    tip.hidden = false;
    const box = $("map").getBoundingClientRect();
    tip.style.left = `${Math.min(point.x + 14, box.width - tip.offsetWidth - 8)}px`;
    tip.style.top = `${Math.min(point.y + 14, box.height - tip.offsetHeight - 8)}px`;
  }

  // --- wiring --------------------------------------------------------------------
  $("lang-btn").addEventListener("click", () => setLang(state.lang === "es" ? "en" : "es"));
  $("nav-peninsula").addEventListener("click", () => atlas.goTo(PENINSULA));
  $("nav-canarias").addEventListener("click", () => atlas.goTo(CANARIAS));
  $("nav-ceutamelilla").addEventListener("click", () => atlas.goTo(CEUTA_MELILLA));
  setupSearch($<HTMLInputElement>("search"), $<HTMLUListElement>("search-results"), ctx, () => state.lang, (code) => {
    select({ kind: code.length === 7 ? "dis" : "mun", key: code }, true);
    if (isMobile()) sheet.set("peek"); // show the place on the map; its value stays in the bar
  });
  // Phone options menu (view, regions, relief): one ⋯ button instead of a second row of chips.
  const mapTop = document.querySelector<HTMLElement>(".map-top")!;
  const setMenu = (open: boolean) => { mapTop.classList.toggle("open", open); $("more-btn").setAttribute("aria-expanded", String(open)); };
  $("more-btn").addEventListener("click", (e) => { e.stopPropagation(); setMenu(!mapTop.classList.contains("open")); });
  $("map-ui").addEventListener("click", (e) => { if ((e.target as HTMLElement).closest(".chip")) setMenu(false); });
  document.addEventListener("click", (e) => { if (!mapTop.contains(e.target as Node)) setMenu(false); });
  const syncRelief = () => $("relief-chip").setAttribute("aria-pressed", String(atlas.reliefOn()));
  $("relief-chip").addEventListener("click", () => { atlas.setRelief(!atlas.reliefOn()); syncRelief(); });
  syncRelief();

  await groups.ensure("hex", lens().group, hexes.features);
  drawChrome();
  drawPanel();
  setupMobileNotice($("mobile-notice"), $<HTMLButtonElement>("mn-continue"), isMobile());
  await atlas.ready;
  atlas.setLang(state.lang);
  atlas.setLens(lens());
  atlas.setView(state.view);
  void inset.setLens(lens());
  atlas.map.on("moveend", loadFiner);
  atlas.map.on("moveend", remember);
  loadFiner();
  // Reopen the place from a shared link (flying to it unless the link also fixes the view),
  // or the place remembered in this browser (the camera is already where it was).
  if (url.place) openPlace(url.place, !sharedView);
  else if (saved?.place) openPlace(saved.place, false);
  if (state.view !== "hex") setTimeout(() => void ensureMuns(), 1200);
  document.body.classList.add("ready");
}

boot().catch((err: unknown) => {
  console.error(err);
  const el = document.getElementById("card");
  if (el) el.innerHTML = `<p class="card-empty">⚠️ ${esc(err instanceof Error ? err.message : String(err))}</p>`;
});
