import type { Lang, View } from "./types";

export interface UrlState {
  lang?: Lang;
  lens?: string;
  place?: string;
  view?: View;
}

const LANGS = new Set(["es", "en"]);
const VIEWS = new Set(["auto", "hex", "mun"]);
const LENS_RE = /^[a-z0-9]{2,20}$/;
const PLACE_RE = /^(\d{5}|\d{7}|[PC]c?-?\d+_-?\d+)$/;

export function readState(search: string): UrlState {
  const p = new URLSearchParams(search);
  const s: UrlState = {};
  const lang = p.get("lang");
  if (lang && LANGS.has(lang)) s.lang = lang as Lang;
  const lens = p.get("lens");
  if (lens && LENS_RE.test(lens)) s.lens = lens;
  const place = p.get("place");
  if (place && PLACE_RE.test(place)) s.place = place;
  const view = p.get("view");
  if (view && VIEWS.has(view)) s.view = view as View;
  return s;
}

export function writeState(s: UrlState): string {
  const p = new URLSearchParams();
  for (const k of ["lang", "lens", "place", "view"] as const) if (s[k]) p.set(k, s[k]!);
  return p.toString();
}
