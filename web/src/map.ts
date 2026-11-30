import {
  AttributionControl, Map as MLMap, NavigationControl, setWorkerUrl,
  type ExpressionSpecification, type GeoJSONSourceSpecification, type LngLatBoundsLike, type PaddingOptions,
} from "maplibre-gl";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?url";
import "maplibre-gl/dist/maplibre-gl.css";
import { baseStyle, FIRST_LABEL_LAYER, LABEL_LAYERS, labelField, PILL, pillImage } from "./basemap";
import { fillColorExpression } from "./scale";
import type { Lang, Lens, Props, Selection, View } from "./types";

setWorkerUrl(workerUrl);

type FC = GeoJSONSourceSpecification["data"];
type Kind = "hex" | "mun";

export const PENINSULA: LngLatBoundsLike = [[-9.6, 35.8], [4.5, 43.9]];
export const CANARIAS: LngLatBoundsLike = [[-18.25, 27.55], [-13.35, 29.45]];

const FILL = 0.94;
const Z0 = 7.4; // hexagons start fading out
const Z1 = 8.2; // municipalities fully in
const ZMID = (Z0 + Z1) / 2;
const DIM = 0.16;

export interface AtlasOptions {
  container: HTMLElement;
  hexes: FC;
  boundaries: FC;
  lang: Lang;
  padding: () => PaddingOptions;
  onSelect: (sel: Selection | null, props: Props | null) => void;
  onHover: (props: Props | null, kind: Kind, point: { x: number; y: number }) => void;
  onActiveChange: (kind: Kind) => void;
}

export class AtlasMap {
  readonly map: MLMap;
  readonly ready: Promise<void>;
  private lens: Lens | null = null;
  private view: View = "auto";
  private munsLoaded = false;
  private range: [number, number] | null = null;
  private hovered: { kind: Kind; id: number } | null = null;
  private lastActive: Kind = "hex";
  private sel: Selection | null = null;

  constructor(private o: AtlasOptions) {
    this.map = new MLMap({
      container: o.container,
      style: baseStyle(),
      bounds: PENINSULA,
      fitBoundsOptions: { padding: o.padding() },
      hash: true,
      minZoom: 3.5,
      maxZoom: 12.5,
      dragRotate: false,
      pitchWithRotate: false,
      touchPitch: false,
      attributionControl: false,
    });
    this.map.touchZoomRotate.disableRotation();
    this.map.on("styleimagemissing", (e) => {
      if (e.id !== PILL || this.map.hasImage(PILL)) return;
      const { data, options } = pillImage();
      this.map.addImage(PILL, data, options);
    });
    this.map.addControl(new AttributionControl({ compact: true, customAttribution: "Datos / Data: INE" }), "bottom-right");
    this.map.addControl(new NavigationControl({ showCompass: false }), "top-right");
    let warned = false;
    this.map.on("error", (e) => {
      if (!warned) console.warn("Basemap unavailable; data layers still work.", (e as unknown as { error?: { message?: string } }).error?.message);
      warned = true;
    });
    this.ready = new Promise((resolve) => this.map.once("load", () => { this.addBaseLayers(); this.bindEvents(); resolve(); }));
  }

  private addBaseLayers(): void {
    const m = this.map;
    m.addImage("hatch", hatchImage(), { pixelRatio: 2 });
    m.addSource("hexes", { type: "geojson", data: this.o.hexes });
    m.addSource("bounds", { type: "geojson", data: this.o.boundaries });
    const before = FIRST_LABEL_LAYER;
    m.addLayer({ id: "hex-fill", type: "fill", source: "hexes", paint: { "fill-color": "#e1e0d9" } }, before);
    m.addLayer({ id: "hex-nodata", type: "fill", source: "hexes", filter: ["boolean", false], paint: { "fill-pattern": "hatch" } }, before);
    m.addLayer({
      id: "hex-gap", type: "line", source: "hexes",
      paint: { "line-color": "#fcfcfb", "line-width": ["interpolate", ["linear"], ["zoom"], 4, 0.1, 6, 0.4, 8, 1.2] },
    }, before);
    m.addLayer({
      id: "prov-line", type: "line", source: "bounds", filter: ["==", ["get", "l"], "prov"],
      paint: { "line-color": "rgba(11,11,11,0.22)", "line-width": ["interpolate", ["linear"], ["zoom"], 5, 0.4, 9, 1] },
    }, before);
    m.addLayer({
      id: "ca-line", type: "line", source: "bounds", filter: ["==", ["get", "l"], "ca"],
      paint: { "line-color": "rgba(11,11,11,0.5)", "line-width": ["interpolate", ["linear"], ["zoom"], 5, 0.7, 9, 1.5] },
    }, before);
    m.addLayer(hoverLayer("hex-hover", "hexes"), before);
    m.addLayer(selLayer("hex-sel", "hexes"), before);
  }

  /** Adds the municipality layers once their (heavier) file has loaded. */
  setMunicipalities(data: FC): void {
    if (this.munsLoaded) return;
    const m = this.map;
    m.addSource("muns", { type: "geojson", data });
    m.addLayer({ id: "mun-fill", type: "fill", source: "muns", paint: { "fill-color": "#e1e0d9", "fill-opacity": 0 } }, "prov-line");
    m.addLayer({ id: "mun-nodata", type: "fill", source: "muns", filter: ["boolean", false], paint: { "fill-pattern": "hatch", "fill-opacity": 0 } }, "prov-line");
    m.addLayer({
      id: "mun-line", type: "line", source: "muns",
      paint: { "line-color": "#fcfcfb", "line-width": ["interpolate", ["linear"], ["zoom"], 7, 0.15, 10, 0.6, 12, 1], "line-opacity": 0 },
    }, "prov-line");
    m.addLayer(hoverLayer("mun-hover", "muns"), "hex-sel");
    m.addLayer(selLayer("mun-sel", "muns"), FIRST_LABEL_LAYER);
    this.munsLoaded = true;
    if (this.lens) this.setLens(this.lens);
    this.applySelection();
    this.applyOpacity();
  }

  private bindEvents(): void {
    const m = this.map;
    m.on("click", (e) => {
      const kind = this.active();
      const f = m.queryRenderedFeatures(e.point, { layers: [`${kind}-fill`, `${kind}-nodata`].filter((l) => m.getLayer(l)) })[0];
      if (!f) return this.o.onSelect(null, null);
      const props = f.properties as Props;
      this.o.onSelect({ kind, key: String(kind === "hex" ? props.h : props.c) }, props);
    });
    m.on("mousemove", (e) => {
      const kind = this.active();
      const f = m.queryRenderedFeatures(e.point, { layers: [`${kind}-fill`].filter((l) => m.getLayer(l)) })[0];
      this.setHover(f ? { kind, id: Number(f.id) } : null);
      m.getCanvas().style.cursor = f ? "pointer" : "";
      this.o.onHover(f ? (f.properties as Props) : null, kind, e.point);
    });
    m.getCanvas().addEventListener("mouseleave", () => { this.setHover(null); this.o.onHover(null, "hex", { x: 0, y: 0 }); });
    m.on("zoomend", () => this.checkActive());
    m.on("zoom", () => this.checkActive());
  }

  private setHover(h: { kind: Kind; id: number } | null): void {
    const src = (k: Kind) => (k === "hex" ? "hexes" : "muns");
    if (this.hovered && (!h || h.id !== this.hovered.id || h.kind !== this.hovered.kind)) {
      this.map.setFeatureState({ source: src(this.hovered.kind), id: this.hovered.id }, { hover: false });
    }
    if (h) this.map.setFeatureState({ source: src(h.kind), id: h.id }, { hover: true });
    this.hovered = h;
  }

  private checkActive(): void {
    const a = this.active();
    if (a !== this.lastActive) {
      this.lastActive = a;
      this.setHover(null);
      this.o.onActiveChange(a);
    }
  }

  active(): Kind {
    if (this.view === "hex") return "hex";
    if (this.view === "mun") return this.munsLoaded ? "mun" : "hex";
    return this.munsLoaded && this.map.getZoom() >= ZMID ? "mun" : "hex";
  }

  setLens(lens: Lens): void {
    this.lens = lens;
    const m = this.map;
    const nodata: ExpressionSpecification = ["==", ["get", lens.id], null];
    m.setPaintProperty("hex-fill", "fill-color", fillColorExpression(lens, lens.domain.hex) as ExpressionSpecification);
    m.setFilter("hex-nodata", nodata);
    if (this.munsLoaded) {
      m.setPaintProperty("mun-fill", "fill-color", fillColorExpression(lens, lens.domain.mun) as ExpressionSpecification);
      m.setFilter("mun-nodata", nodata);
    }
    this.range = null;
    this.applyOpacity();
  }

  setView(view: View): void {
    this.view = view;
    this.applyOpacity();
    this.checkActive();
  }

  setLang(lang: Lang): void {
    for (const id of LABEL_LAYERS) if (this.map.getLayer(id)) this.map.setLayoutProperty(id, "text-field", labelField(lang));
  }

  /** Dim everything outside [lo, hi) on both layers (legend hover); null clears. */
  highlight(range: [number, number] | null): void {
    this.range = range;
    this.applyOpacity();
  }

  select(sel: Selection | null): void {
    this.sel = sel;
    this.applySelection();
  }

  private applySelection(): void {
    const s = this.sel;
    this.map.setFilter("hex-sel", s?.kind === "hex" ? ["==", ["get", "h"], s.key] : ["boolean", false]);
    if (this.munsLoaded) this.map.setFilter("mun-sel", s?.kind === "mun" ? ["==", ["get", "c"], s.key] : ["boolean", false]);
  }

  fitBbox(bbox: [number, number, number, number], maxZoom = 10.5): void {
    this.map.fitBounds([[bbox[0], bbox[1]], [bbox[2], bbox[3]]], { padding: this.o.padding(), maxZoom, duration: 900 });
  }

  goTo(bounds: LngLatBoundsLike): void {
    this.map.fitBounds(bounds, { padding: this.o.padding(), duration: 900 });
  }

  /** Base visibility of a layer kind for the current view, as a number or a zoom ramp. */
  private base(kind: Kind): number | "in" | "out" {
    if (this.view === "auto") return this.munsLoaded ? (kind === "hex" ? "out" : "in") : kind === "hex" ? 1 : 0;
    if (this.view === "mun" && !this.munsLoaded) return kind === "hex" ? 1 : 0;
    return (this.view === kind) ? 1 : 0;
  }

  private opacity(kind: Kind, peak: number, dataDriven: boolean): ExpressionSpecification | number {
    let v: ExpressionSpecification | number = peak;
    if (dataDriven && this.range && this.lens) {
      const g: ExpressionSpecification = ["to-number", ["get", this.lens.id]];
      const [a, b] = this.range.map((x) => (Number.isFinite(x) ? x : Math.sign(x) * 1e15));
      v = ["case", ["all", ["!=", ["get", this.lens.id], null], [">=", g, a], ["<", g, b]], peak, peak * DIM];
    } else if (this.range) {
      v = peak * DIM;
    }
    const base = this.base(kind);
    if (base === "out") return ["interpolate", ["linear"], ["zoom"], Z0, v, Z1, 0] as ExpressionSpecification;
    if (base === "in") return ["interpolate", ["linear"], ["zoom"], Z0, 0, Z1, v] as ExpressionSpecification;
    return base === 0 ? 0 : v;
  }

  private applyOpacity(): void {
    const m = this.map;
    m.setPaintProperty("hex-fill", "fill-opacity", this.opacity("hex", FILL, true));
    m.setPaintProperty("hex-nodata", "fill-opacity", this.opacity("hex", FILL, false));
    m.setPaintProperty("hex-gap", "line-opacity", this.opacity("hex", 1, false));
    if (!this.munsLoaded) return;
    m.setPaintProperty("mun-fill", "fill-opacity", this.opacity("mun", FILL, true));
    m.setPaintProperty("mun-nodata", "fill-opacity", this.opacity("mun", FILL, false));
    m.setPaintProperty("mun-line", "line-opacity", this.opacity("mun", 1, false));
  }
}

function hoverLayer(id: string, source: string) {
  return {
    id, type: "line" as const, source,
    paint: {
      "line-color": "#0b0b0b",
      "line-width": 1.6,
      "line-opacity": ["case", ["boolean", ["feature-state", "hover"], false], 0.75, 0] as ExpressionSpecification,
    },
  };
}

function selLayer(id: string, source: string) {
  return {
    id, type: "line" as const, source, filter: ["boolean", false] as ExpressionSpecification,
    paint: { "line-color": "#0b0b0b", "line-width": 2.6 },
  };
}

/** Diagonal hatch for "no data": a texture, so missing never reads as a low value. */
function hatchImage(): ImageData {
  const size = 16;
  const c = document.createElement("canvas");
  c.width = c.height = size;
  const ctx = c.getContext("2d")!;
  ctx.fillStyle = "#f0efec";
  ctx.fillRect(0, 0, size, size);
  ctx.strokeStyle = "#a9a79f";
  ctx.lineWidth = 2;
  for (const o of [-size, 0, size]) {
    ctx.beginPath();
    ctx.moveTo(o, size);
    ctx.lineTo(o + size, 0);
    ctx.stroke();
  }
  return ctx.getImageData(0, 0, size, size);
}
