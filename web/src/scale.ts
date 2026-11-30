import type { Domain, Lens } from "./types";

/** One-hue sequential ramp, light to dark (dataviz reference palette, blue 100-700). */
export const SEQ = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"];
/** Diverging: red (loss) - neutral grey - blue (gain), three steps per arm. */
export const DIV = ["#9c2626", "#e34948", "#f4a9a7", "#f0efec", "#9ec5f4", "#3987e5", "#184f95"];
export const NODATA = "#e1e0d9";

export const ramp = (lens: Lens) => (lens.scale === "diverging" ? DIV : SEQ);

const fwd = (lens: Lens, v: number) => (lens.scale === "log" ? Math.log(v) : v);
const inv = (lens: Lens, x: number) => (lens.scale === "log" ? Math.exp(x) : x);

function bounds(lens: Lens, [lo, hi]: Domain): [number, number] {
  return [fwd(lens, Math.max(lo, lens.scale === "log" ? 1e-9 : lo)), fwd(lens, hi)];
}

/** Position of a value on the colour scale, 0..1, clamped; null when missing. */
export function scaleT(v: number | null | undefined, lens: Lens, domain: Domain): number | null {
  if (v === null || v === undefined || Number.isNaN(v)) return null;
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
  const stops = ramp(lens);
  const [a, b] = bounds(lens, domain);
  const value = ["to-number", ["get", lens.id]];
  const input = lens.scale === "log" ? ["ln", ["max", value, inv(lens, a)]] : value;
  const pairs = stops.flatMap((c, i) => [a + ((b - a) * i) / (stops.length - 1), c]);
  return ["case", ["==", ["get", lens.id], null], NODATA, ["interpolate", ["linear"], input, ...pairs]];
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
