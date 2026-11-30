import type { Lens, Meta, Place, PlacesFile, Props } from "./types";

/** Everything the UI reads, loaded once. Municipal data arrives later (lazily). */
export interface Ctx {
  meta: Meta;
  lenses: Map<string, Lens>;
  places: Place[];
  placeByCode: Map<string, Place>;
  placesFile: PlacesFile;
  hexByKey: Map<string, Props>;
  hexValues: Map<string, (number | null)[]>;
  muns: MunData | null;
}

export interface MunData {
  props: Map<string, Props>;
  /** per lens: municipal values sorted high to low (for ranks) */
  sorted: Map<string, number[]>;
  values: Map<string, (number | null)[]>;
}

export const esc = (s: unknown): string =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);

export function buildMunData(features: { properties: Props }[], lenses: Lens[]): MunData {
  const props = new Map<string, Props>();
  for (const f of features) props.set(String(f.properties.c), f.properties);
  const values = new Map<string, (number | null)[]>();
  const sorted = new Map<string, number[]>();
  for (const l of lenses) {
    const vals = features.map((f) => f.properties[l.id] as number | null);
    values.set(l.id, vals);
    sorted.set(l.id, vals.filter((v): v is number => v !== null).sort((a, b) => b - a));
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

/** "Province, Community" (just one name for single-province communities like Madrid). */
export function placeLine(ctx: Ctx, prov: string): string {
  const pf = ctx.placesFile;
  const p = pf.provinces[prov] ?? "";
  const c = pf.communities[pf.provinceCa[prov]] ?? "";
  return !c || p === c ? p : `${p}, ${c}`;
}
