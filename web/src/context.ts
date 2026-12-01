import { t } from "./i18n";
import type { Lang, Lens, Meta, Place, PlaceRow, PlacesFile, Props } from "./types";

/** Everything the UI reads, loaded once. Municipal data arrives later (lazily). */
export interface Ctx {
  meta: Meta;
  lenses: Map<string, Lens>;
  places: Place[];
  placeByCode: Map<string, Place>;
  placesFile: PlacesFile;
  hexByKey: Map<string, Props>;
  hexValues: Map<string, Value[]>;
  muns: LayerData | null;
  cities: LayerData | null;
  districts: LayerData | null;
  /** every mapped district (named or not), by 7-digit code, from places.json */
  districtRows: Map<string, PlaceRow>;
  /** municipalities plus named districts, for the search box */
  searchable: Place[];
}

/** A lens value: a number, or a party id for the winner lenses; null when missing. */
export type Value = number | string | null;

/** A lazily loaded layer (municipalities or city hexagons), keyed by code or id. */
export interface LayerData {
  props: Map<string, Props>;
  /** per lens: values sorted high to low (for ranks) */
  sorted: Map<string, number[]>;
  values: Map<string, Value[]>;
}

export const esc = (s: unknown): string =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);

export function buildLayerData(features: { properties: Props }[], lenses: Lens[], key: "c" | "h"): LayerData {
  const props = new Map<string, Props>();
  for (const f of features) props.set(String(f.properties[key]), f.properties);
  const values = new Map<string, Value[]>();
  const sorted = new Map<string, number[]>();
  for (const l of lenses) {
    const vals = features.map((f) => f.properties[l.id] as Value);
    values.set(l.id, vals);
    sorted.set(l.id, vals.filter((v): v is number => typeof v === "number").sort((a, b) => b - a));
  }
  return { props, sorted, values };
}

/** 1-based rank, highest first: 1 + number of strictly larger values. */
export function rankOf(v: number, sortedDesc: number[]): number {
  let lo = 0;
  let hi = sortedDesc.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (sortedDesc[mid] > v) lo = mid + 1;
    else hi = mid;
  }
  return lo + 1;
}

/** "Arganzuela", or "Madrid, distrito 3" for a district without an OSM name. */
export function districtName(ctx: Ctx, code: string, lang: Lang): string {
  const row = ctx.districtRows.get(code);
  if (row?.[1]) return row[1];
  const mun = ctx.placeByCode.get(code.slice(0, 5))?.name ?? code.slice(0, 5);
  return t("card.disUnnamed", lang, { mun, d: Number(code.slice(5)) });
}

/** "INE · 2025", "Copernicus · 2021": who publishes a lens's data, and its year. */
export function sourceLabel(ctx: Ctx, lens: Lens): string {
  const pubs = [...new Set(lens.sources.map((id) => ctx.meta.sources.find((s) => s.id === id)?.publisher).filter(Boolean))];
  return `${pubs.join(", ") || "INE"} · ${lens.year}`;
}

/** "Province, Community" (just one name for single-province communities like Madrid). */
export function placeLine(ctx: Ctx, prov: string): string {
  const pf = ctx.placesFile;
  const p = pf.provinces[prov] ?? "";
  const c = pf.communities[pf.provinceCa[prov]] ?? "";
  return !c || p === c ? p : `${p}, ${c}`;
}
