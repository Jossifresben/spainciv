import type { Domain, Lens } from "./types";

/** One-hue sequential ramp, light to dark (dataviz reference palette, blue 100-700). */
export const SEQ = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"];
/** Diverging: red (loss) - neutral grey - blue (gain), three steps per arm. */
export const DIV = ["#9c2626", "#e34948", "#f4a9a7", "#f0efec", "#9ec5f4", "#3987e5", "#184f95"];
export const NODATA = "#e1e0d9";

/**
 * Party colours for the winner lenses: conventional hues, adjusted so that every pair of parties that
 * border each other on the map more than ten times passes the dataviz validator for colour-blind and
 * normal vision. Rarer pairs (Junts-PP, Bildu-Sumar, ERC-Vox) rely on the names in the tooltip and legend.
 */
export const PARTY_COLORS: Record<string, string> = {
  PP: "#2166c4", PSOE: "#c8102e", VOX: "#8cc63f", FA: "#ea74c0", SUMAR: "#ea74c0", ERC: "#cc7404",
  JUNTS: "#086a7a", BILDU: "#1797ae", PNV: "#4aa84f", BNG: "#7ec8ec", CC: "#f7d417", COMPROMIS: "#e0730f",
  UPN: "#22357d", CUP: "#f2e33a",
};
export const OTHER = "#a39383";
export const TIE = "#6f6f6f";
/** "Flips": places whose winner did not change. */
export const SAME = "#ebeae5";
const LIGHT = 0.35; // a winner by a hair keeps 35% of its colour; 20+ points ahead, all of it

export const partyColor = (party: string): string => PARTY_COLORS[party] ?? OTHER;

/** A winner lens's colour: the party's hue, paler the closer the result (margin in points). */
export function categoryColor(party: unknown, margin: unknown, lens: Lens): string {
  if (typeof party !== "string") return NODATA;
  if (party === "=") return SAME;
  if (party === "TIE") return TIE;
  const [a, b] = lens.domain.hex;
  const m = typeof margin === "number" ? Math.min(1, Math.max(0, (margin - a) / (b - a))) : 1;
  return mix("#ffffff", partyColor(party), LIGHT + (1 - LIGHT) * m);
}

/** The colour of a place's value for any lens (props: the feature's properties). */
export function valueColor(props: Record<string, unknown> | null, lens: Lens, domain: Domain): string {
  if (lens.scale === "categorical") return categoryColor(props?.[lens.id], props?.[lens.id + "m"], lens);
  const v = props?.[lens.id];
  return colorFor(typeof v === "number" ? v : null, lens, domain);
}

export const ramp = (lens: Lens) => (lens.scale === "diverging" ? DIV : SEQ);

const fwd = (lens: Lens, v: number) => (lens.scale === "log" ? Math.log(v) : v);
const inv = (lens: Lens, x: number) => (lens.scale === "log" ? Math.exp(x) : x);

function bounds(lens: Lens, [lo, hi]: Domain): [number, number] {
  return [fwd(lens, Math.max(lo, lens.scale === "log" ? 1e-9 : lo)), fwd(lens, hi)];
}

/** Position of a value on the colour scale, 0..1, clamped; null when missing. */
export function scaleT(v: number | string | null | undefined, lens: Lens, domain: Domain): number | null {
  if (typeof v !== "number" || Number.isNaN(v) || lens.scale === "categorical") return null;
  if (lens.scale === "log" && v <= 0) return 0;
  const [a, b] = bounds(lens, domain);
  const t = (fwd(lens, v) - a) / (b - a);
  return Math.min(1, Math.max(0, t));
}

function mix(c1: string, c2: string, f: number): string {
  const p = (c: string, i: number) => parseInt(c.slice(1 + 2 * i, 3 + 2 * i), 16);
  const ch = (i: number) => Math.round(p(c1, i) + (p(c2, i) - p(c1, i)) * f).toString(16).padStart(2, "0");
  return `#${ch(0)}${ch(1)}${ch(2)}`;
}

export function colorAt(t: number, stops: string[]): string {
  const x = t * (stops.length - 1);
  const i = Math.min(stops.length - 2, Math.floor(x));
  return mix(stops[i], stops[i + 1], x - i);
}

export function colorFor(v: number | null | undefined, lens: Lens, domain: Domain): string {
  const t = scaleT(v, lens, domain);
  return t === null ? NODATA : colorAt(t, ramp(lens));
}

/** MapLibre fill-color expression: grey for missing, else the ramp over the domain. */
export function fillColorExpression(lens: Lens, domain: Domain): unknown[] {
  if (lens.scale === "categorical") return categoryExpression(lens);
  const stops = ramp(lens);
  const [a, b] = bounds(lens, domain);
  const value = ["to-number", ["get", lens.id]];
  const input = lens.scale === "log" ? ["ln", ["max", value, inv(lens, a)]] : value;
  const pairs = stops.flatMap((c, i) => [a + ((b - a) * i) / (stops.length - 1), c]);
  return ["case", ["==", ["get", lens.id], null], NODATA, ["interpolate", ["linear"], input, ...pairs]];
}

/** Winner lenses: match the party, then shade from pale (close result) to full colour (20+ points ahead). */
function categoryExpression(lens: Lens): unknown[] {
  const [a, b] = lens.domain.hex;
  const margin = ["to-number", ["coalesce", ["get", lens.id + "m"], b]];
  const shade = (c: string) => ["interpolate", ["linear"], margin, a, mix("#ffffff", c, LIGHT), b, c];
  const arms = Object.entries(PARTY_COLORS).flatMap(([p, c]) => [p, shade(c)]);
  return ["case", ["==", ["get", lens.id], null], NODATA,
    ["match", ["get", lens.id], "=", SAME, "TIE", TIE, ...arms, shade(OTHER)]];
}

/** Cross-fade two colour expressions over a zoom range (both stay data-driven). */
export function zoomBlend(a: unknown[], b: unknown[], z0: number, z1: number): unknown[] {
  return zoomStops([[z0, a], [z1, b]]);
}

/** Interpolate colour expressions across ascending zoom stops: [[zoom, expression], …]. */
export function zoomStops(pairs: [number, unknown[]][]): unknown[] {
  return ["interpolate", ["linear"], ["zoom"], ...pairs.flat()];
}

/** Count of non-null values per bin across the (clamped) domain. */
export function histogram(values: Iterable<number | null | undefined>, lens: Lens, domain: Domain, bins = 24): number[] {
  const counts = new Array<number>(bins).fill(0);
  for (const v of values) {
    const t = scaleT(v, lens, domain);
    if (t === null) continue;
    counts[Math.min(bins - 1, Math.floor(t * bins))]++;
  }
  return counts;
}

/** Value range covered by bin i; the end bins are open so clamped extremes belong to them. */
export function binRange(i: number, bins: number, lens: Lens, domain: Domain): [number, number] {
  const [a, b] = bounds(lens, domain);
  const lo = i === 0 ? -Infinity : inv(lens, a + ((b - a) * i) / bins);
  const hi = i === bins - 1 ? Infinity : inv(lens, a + ((b - a) * (i + 1)) / bins);
  return [lo, hi];
}
