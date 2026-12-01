import { t } from "./i18n";
import type { Lang, Lens } from "./types";

const LOCALE: Record<Lang, string> = { es: "es-ES", en: "en-GB" };
const MINUS = "−";

const UNITS: Record<string, Record<Lang, (n: string) => string>> = {
  per_km2: { es: (n) => `${n} hab./km²`, en: (n) => `${n} people/km²` },
  m: { es: (n) => `${n} m`, en: (n) => `${n} m` },
  pct: { es: (n) => `${n} %`, en: (n) => `${n}%` },
  years: { es: (n) => `${n} años`, en: (n) => `${n} years` },
  eur: { es: (n) => `${n} €`, en: (n) => `€${n}` },
  people: { es: (n) => `${n} personas`, en: (n) => `${n} people` },
  index: { es: (n) => n, en: (n) => n },
  pts: { es: (n) => `${n} p. p.`, en: (n) => `${n} pts` },
  per100: { es: (n) => `${n} por cada 100`, en: (n) => `${n} per 100` },
};

/** Party names for the winner lenses (the same in both languages). */
export const PARTY_NAMES: Record<string, string> = {
  PP: "PP", PSOE: "PSOE", VOX: "Vox", FA: "Frente Amplio", SUMAR: "Sumar", ERC: "ERC", JUNTS: "Junts",
  BILDU: "EH Bildu", PNV: "PNV", BNG: "BNG", CC: "Coalición Canaria", COMPROMIS: "Compromís", UPN: "UPN",
  CUP: "CUP", TE: "Teruel Existe", NC: "Nueva Canarias", PODEMOS: "Podemos", FO: "Frente Obrero", PAR: "PAR",
  SY: "Soria ¡Ya!", XAV: "Por Ávila", ADELANTE: "Adelante Andalucía", SALF: "SALF",
};

/** A party id as shown: its name, "Tie", or "No change" (flips). */
export function partyName(id: string, lang: Lang): string {
  if (id === "TIE") return t("party.tie", lang);
  if (id === "=") return t("flip.same", lang);
  return PARTY_NAMES[id] ?? id;
}

export function formatNumber(v: number, decimals: number, lang: Lang): string {
  return new Intl.NumberFormat(LOCALE[lang], { minimumFractionDigits: decimals, maximumFractionDigits: decimals })
    .format(v)
    .replace("-", MINUS);
}

export function formatInt(v: number, lang: Lang): string {
  return formatNumber(Math.round(v), 0, lang);
}

/** A lens value with its unit; missing is "no data", never 0. */
export function formatValue(v: number | string | null | undefined, lens: Lens, lang: Lang, withUnit = true): string {
  if (typeof v === "string") return partyName(v, lang);
  if (v === null || v === undefined || Number.isNaN(v)) return t("nodata", lang);
  let n = formatNumber(v, lens.decimals, lang);
  if (lens.scale === "diverging" && v > 0) n = "+" + n;
  if (!withUnit) return n;
  return (UNITS[lens.unit] ?? UNITS.index)[lang](n);
}
