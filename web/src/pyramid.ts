import { esc } from "./context";
import { formatInt, formatNumber } from "./format";
import { t } from "./i18n";
import type { Lang } from "./types";

/** One municipality: 84 counts, four runs of 21 age groups: men Spanish, men foreign, women Spanish, women foreign. */
export type PyramidCounts = number[];
export interface PyramidFile { year: number; ages: string[]; m: Record<string, PyramidCounts> }

const MEN = "#256abf";
const MEN_FX = "#9ec5f4";
const WOMEN = "#c2620a";
const WOMEN_FX = "#f2b97d";
const ROW = 8;
const GAP = 1;
const W = 320;
const MID = 26; // room for the age labels between the halves

export interface PyramidRow { age: string; men: number; menFx: number; women: number; womenFx: number }

/** The 84 counts as rows from the youngest group up, plus the total. */
export function pyramidRows(counts: PyramidCounts, ages: string[]): { rows: PyramidRow[]; total: number } {
  const n = ages.length;
  const rows = ages.map((age, i) => ({ age, men: counts[i], menFx: counts[n + i], women: counts[2 * n + i], womenFx: counts[3 * n + i] }));
  return { rows, total: counts.reduce((a, b) => a + b, 0) };
}

/**
 * SVG pyramid as shares of the place's population (so a village and a city compare), with Spain's
 * shape drawn over it as a line. Foreign nationals are the lighter outer part of each bar.
 */
export function renderPyramid(el: HTMLElement, counts: PyramidCounts, spain: PyramidCounts, ages: string[], year: number, name: string, lang: Lang): void {
  const own = pyramidRows(counts, ages);
  const ref = pyramidRows(spain, ages);
  if (!own.total) { el.innerHTML = ""; return; }
  const share = (v: number, total: number) => (100 * v) / total;
  const max = Math.max(...own.rows.flatMap((r) => [share(r.men + r.menFx, own.total), share(r.women + r.womenFx, own.total)]),
    ...ref.rows.flatMap((r) => [share(r.men + r.menFx, ref.total), share(r.women + r.womenFx, ref.total)]));
  const half = (W - MID) / 2;
  const x = (pct: number) => (pct / max) * half;
  const n = ages.length;
  const H = n * (ROW + GAP);
  const y = (i: number) => H - (i + 1) * (ROW + GAP); // youngest at the bottom
  const bars = own.rows.map((r, i) => {
    const m = x(share(r.men, own.total)), mf = x(share(r.menFx, own.total));
    const w = x(share(r.women, own.total)), wf = x(share(r.womenFx, own.total));
    const tip = t("pyramid.tip", lang, {
      age: r.age, m: formatInt(r.men + r.menFx, lang), w: formatInt(r.women + r.womenFx, lang),
      fx: formatNumber(share(r.menFx + r.womenFx, Math.max(1, r.men + r.menFx + r.women + r.womenFx)), 0, lang),
    });
    const cx = half;
    return `<g><title>${esc(tip)}</title>
      <rect x="${cx - m}" y="${y(i)}" width="${m}" height="${ROW}" fill="${MEN}"></rect>
      <rect x="${cx - m - mf}" y="${y(i)}" width="${mf}" height="${ROW}" fill="${MEN_FX}"></rect>
      <rect x="${cx + MID}" y="${y(i)}" width="${w}" height="${ROW}" fill="${WOMEN}"></rect>
      <rect x="${cx + MID + w}" y="${y(i)}" width="${wf}" height="${ROW}" fill="${WOMEN_FX}"></rect>
      ${i % 2 === 0 ? `<text x="${cx + MID / 2}" y="${y(i) + ROW - 1}" text-anchor="middle" class="py-age">${esc(r.age.replace(/-\d+$/, ""))}</text>` : ""}
    </g>`;
  }).join("");
  // Spain's shape: a stepped outline on each side
  const outline = (side: "m" | "w") => ref.rows.map((r, i) => {
    const v = side === "m" ? share(r.men + r.menFx, ref.total) : share(r.women + r.womenFx, ref.total);
    const px = side === "m" ? half - x(v) : half + MID + x(v);
    return `${i ? "L" : "M"}${px.toFixed(1)},${(y(i) + ROW + GAP / 2).toFixed(1)} L${px.toFixed(1)},${(y(i) - GAP / 2).toFixed(1)}`;
  }).join(" ");
  const fx = own.rows.reduce((a, r) => a + r.menFx + r.womenFx, 0);
  el.innerHTML = `<h3>${esc(t("pyramid.title", lang))}</h3>
    <svg class="pyramid" viewBox="0 0 ${W} ${H + 14}" role="img" aria-label="${esc(t("pyramid.title", lang))}: ${esc(name)}">
      ${bars}
      <path d="${outline("m")}" class="py-spain"></path><path d="${outline("w")}" class="py-spain"></path>
      <text x="${half}" y="${H + 12}" text-anchor="end" class="py-sex">${esc(t("pyramid.men", lang))}</text>
      <text x="${half + MID}" y="${H + 12}" class="py-sex">${esc(t("pyramid.women", lang))}</text>
    </svg>
    <div class="py-key">
      <span><i style="background:${MEN}"></i><i style="background:${WOMEN}"></i>${esc(t("pyramid.spanish", lang))}</span>
      <span><i style="background:${MEN_FX}"></i><i style="background:${WOMEN_FX}"></i>${esc(t("pyramid.foreign", lang, { p: formatNumber((100 * fx) / own.total, 1, lang) }))}</span>
      <span><i class="py-line"></i>${esc(t("legend.spain", lang))}</span>
    </div>
    <p class="card-source">${esc(t("pyramid.source", lang, { year: String(year) }))}</p>`;
}
