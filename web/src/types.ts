export type Lang = "es" | "en";
export type View = "auto" | "hex" | "mun";
export type Scale = "log" | "linear" | "diverging";
export type Domain = [number, number];
/** Map layers: big hexagons, municipalities, census districts, and the ~1 km2 city hexagons. */
export type Kind = "hex" | "mun" | "dis" | "city";

export interface Lens {
  id: string;
  group: "people" | "economy" | "work" | "households" | "housing" | "land";
  unit: string;
  scale: Scale;
  decimals: number;
  level: "sec" | "mun" | "dem";
  year: number;
  sources: string[];
  national: number | null;
  domain: Record<Kind, Domain>;
  coverage: Record<Kind, number>;
  /** sections that took their municipality's value; null where nothing is ever imputed */
  imputedSections: number | null;
}

export interface Source {
  id: string;
  url: string;
  page: string;
  retrieved: string;
  bytes: number;
  sha256: string;
  license: string;
  publisher: string;
  title_es: string;
  title_en: string;
}

export interface Meta {
  generated: string;
  hex: { sizeKm: number; areaKm2: number; count: number; frames: Record<string, string> };
  city: { sizeKm: number; areaKm2: number; count: number; minPop: number; parents: number };
  districts: { count: number; named: number; municipalities: number; all: number };
  /** Census 2021 section file: sections under 100 people have every indicator hidden by INE */
  census: { sections: number; people: number; placedPeople: number; hiddenSections: number; hiddenPeople: number; municipalities: number };
  totals: { population: number; municipalities: number; sections: number; unmatchedPadronCodes: string[] };
  lenses: Lens[];
  sources: Source[];
}

/** [code, name, province, lon, lat, minx, miny, maxx, maxy, population 2025] */
export type PlaceRow = [string, string, string, number, number, number, number, number, number, number | null];

export interface Place {
  code: string;
  name: string;
  prov: string;
  lon: number;
  lat: number;
  bbox: [number, number, number, number];
  pop: number | null;
  keys: string[];
  /** set for districts: the municipality code they belong to */
  parent?: string;
}

export interface PlacesFile {
  provinces: Record<string, string>;
  provinceCa: Record<string, string>;
  communities: Record<string, string>;
  places: PlaceRow[];
  /** census districts of multi-district municipalities: [code7, name | null, municipality, lon, lat, bbox…, pop] */
  districts: PlaceRow[];
}

export type Props = Record<string, string | number | null>;

export interface Selection {
  kind: Kind;
  /** municipality code (5 digits), district code (7), hexagon id or city hexagon id */
  key: string;
}
