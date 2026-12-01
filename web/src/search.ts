import type { Place, PlaceRow } from "./types";

const ARTICLES = new Set(["a", "o", "as", "os", "el", "la", "los", "las", "l", "lo", "els", "les", "es", "sa", "ses", "s"]);

export function normalize(s: string): string {
  return s
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
}

/** Search keys for a name: each bilingual half, with and without a leading article. */
function keysFor(name: string): string[] {
  const keys = new Set<string>();
  for (const part of name.split("/")) {
    const k = normalize(part);
    keys.add(k);
    const [first, ...rest] = k.split(" ");
    if (rest.length && ARTICLES.has(first)) keys.add(rest.join(" "));
  }
  return [...keys];
}

export function makePlaces(rows: PlaceRow[]): Place[] {
  return rows.map(([code, name, prov, lon, lat, minx, miny, maxx, maxy, pop]) => ({
    code, name, prov, lon, lat, bbox: [minx, miny, maxx, maxy], pop, keys: keysFor(name),
  }));
}

/**
 * Every mapped census district as a searchable place: [code7, name | null, municipality, …].
 * A named district is found by its name, or its municipality's name plus its name ("madrid chamberi");
 * an unnamed one by its municipality plus its number ("malaga distrito 3", "malaga district 3", "malaga 3").
 */
export function makeDistrictPlaces(rows: PlaceRow[], munName: (code: string) => string = () => ""): Place[] {
  return rows.map(([code, name, mun, lon, lat, minx, miny, maxx, maxy, pop]) => {
    const city = munName(mun);
    const n = Number(code.slice(5));
    const keys = name
      ? [...keysFor(name), ...keysFor(city).map((c) => `${c} ${normalize(name)}`)]
      : keysFor(city).flatMap((c) => [`${c} distrito ${n}`, `${c} district ${n}`, `${c} ${n}`]);
    return { code, name: name || `${city} ${n}`, prov: mun.slice(0, 2), parent: mun, lon, lat, bbox: [minx, miny, maxx, maxy], pop, keys };
  });
}

function score(p: Place, q: string): number {
  let best = 3;
  for (const k of p.keys) {
    if (k.startsWith(q)) return 0;
    if (k.includes(" " + q)) best = Math.min(best, 1);
    else if (k.includes(q)) best = Math.min(best, 2);
  }
  return best;
}

/** Prefix matches first, then word-prefix, then substring; ties go to the larger population. */
export function searchPlaces(query: string, places: Place[], limit = 8): Place[] {
  const q = normalize(query);
  if (!q) return [];
  return places
    .map((p) => ({ p, s: score(p, q) }))
    .filter((x) => x.s < 3)
    .sort((x, y) => x.s - y.s || (y.p.pop ?? 0) - (x.p.pop ?? 0) || x.p.name.localeCompare(y.p.name))
    .slice(0, limit)
    .map((x) => x.p);
}
