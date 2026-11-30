import { esc } from "./context";
import { formatInt, formatValue } from "./format";
import { t } from "./i18n";
import { binRange, colorFor, histogram, ramp, scaleT } from "./scale";
import type { Kind, Lang, Lens } from "./types";

const W = 320;
const H = 44;
const TOP = 14; // room above the bars for the selected place's label
const BINS = 24;

export interface LegendArgs {
  el: HTMLElement;
  lens: Lens;
  kind: Kind;
  values: (number | null)[];
  lang: Lang;
  /** "INE · 2025": publisher and year */
  source: string;
  /** the selected place, marked on the histogram */
  place: { name: string; value: number | null } | null;
  onHover: (range: [number, number] | null) => void;
}

/** Text anchor that keeps a label of ~chars characters inside the strip (≈6.3 units per character). */
export function anchorAt(x: number, chars: number, width = W): "start" | "middle" | "end" {
  const half = (chars * 6.3) / 2;
  return x - half < 0 ? "start" : x + half > width ? "end" : "middle";
}

/** The phone legend: the colour ramp as a slim bar, with ticks for Spain and the selected place. */
function colourBar(lens: Lens, natT: number | null, placeT: number | null, natText: string, lo: string, hi: string): string {
  const stops = ramp(lens);
  const grad = stops.map((c, i) => `${c} ${((i / (stops.length - 1)) * 100).toFixed(1)}%`).join(", ");
  const at = (t: number) => `${(t * 100).toFixed(1)}%`;
  return `<div class="legend-bar" aria-hidden="true"><div class="lb-ramp" style="background:linear-gradient(to right, ${grad})"></div>${
    natT === null ? "" : `<i class="lb-tick" style="left:${at(natT)}"></i>`}${placeT === null ? "" : `<i class="lb-place" style="left:${at(placeT)}"></i>`}</div>
    <div class="lb-labels"><span>≤ ${esc(lo)}</span><span class="lb-spain">┆ ${esc(natText)}</span><span>≥ ${esc(hi)}</span></div>`;
}

/** Histogram legend: bars are places per value bin, coloured by the scale; hover highlights them. */
export function renderLegend({ el, lens, kind, values, lang, source, place, onHover }: LegendArgs): void {
  const domain = lens.domain[kind];
  const counts = histogram(values, lens, domain, BINS);
  const max = Math.max(1, ...counts);
  const n = counts.reduce((a, b) => a + b, 0);
  const bw = W / BINS;
  const bars = counts
    .map((c, i) => {
      const [a, b] = binRange(i, BINS, lens, domain);
      const mid = Number.isFinite(a) && Number.isFinite(b) ? (a + b) / 2 : Number.isFinite(a) ? a : b;
      const h = c ? Math.max(1.5, (c / max) * (H - 4)) : 0;
      return `<g class="bin" data-i="${i}">
        <rect class="hit" x="${i * bw}" y="0" width="${bw}" height="${H + 4}" fill="transparent"></rect>
        <rect class="bar" x="${i * bw + 1}" y="${H - h}" width="${bw - 2}" height="${h}" rx="1.5" fill="${colorFor(mid, lens, domain)}"></rect>
      </g>`;
    })
    .join("");
  const nat = lens.national;
  const natT = nat === null ? null : scaleT(nat, lens, domain);
  const natX = natT === null ? null : Math.min(W - 1, Math.max(1, natT * W));
  const placeT = place ? scaleT(place.value, lens, domain) : null;
  const placeX = placeT === null ? null : Math.min(W - 1.5, Math.max(1.5, placeT * W));
  const natText = `${t("legend.spain", lang)} ${formatValue(nat, lens, lang)}`;
  const placeText = place ? `${place.name} ${formatValue(place.value, lens, lang)}` : "";
  const label = (k: string) => esc(t(`lens.${lens.id}.${k}` as never, lang));
  el.innerHTML = `
    <div class="legend-head"><span class="legend-name">${label("label")}</span><span class="legend-src">${esc(source)}</span></div>
    <p class="legend-desc">${label("desc")}</p>
    <svg class="legend-svg" viewBox="0 ${-TOP} ${W} ${H + 30 + TOP}" role="img" aria-label="${label("label")}">
      ${bars}
      <line x1="0" x2="${W}" y1="${H + 0.5}" y2="${H + 0.5}" class="baseline"></line>
      ${natX === null ? "" : `<line x1="${natX}" x2="${natX}" y1="2" y2="${H + 6}" class="national"></line>
        <text x="${natX}" y="${H + 14}" text-anchor="${anchorAt(natX, natText.length)}" class="national-label">${esc(natText)}</text>`}
      ${placeX === null || !place ? "" : `<line x1="${placeX}" x2="${placeX}" y1="-3" y2="${H}" class="place"></line>
        <text x="${placeX}" y="-6" text-anchor="${anchorAt(placeX, placeText.length)}" class="place-label">${esc(placeText)}</text>`}
      <text x="0" y="${H + 28}" class="tick">≤ ${esc(formatValue(domain[0], lens, lang))}</text>
      <text x="${W}" y="${H + 28}" text-anchor="end" class="tick">≥ ${esc(formatValue(domain[1], lens, lang))}</text>
    </svg>
    ${colourBar(lens, natT, placeT, natText, formatValue(domain[0], lens, lang), formatValue(domain[1], lens, lang))}
    <div class="legend-caption" aria-live="polite">${esc(`${t(`legend.${kind}`, lang, { n: formatInt(n, lang) })} · ${t("legend.hint", lang)}`)}</div>`;

  const caption = el.querySelector<HTMLElement>(".legend-caption")!;
  const idle = caption.textContent ?? "";
  const svg = el.querySelector<SVGSVGElement>("svg")!;
  const reset = () => {
    svg.classList.remove("hovering");
    svg.querySelectorAll(".bin.on").forEach((b) => b.classList.remove("on"));
    caption.textContent = idle;
    onHover(null);
  };
  svg.querySelectorAll<SVGGElement>(".bin").forEach((g) => {
    g.addEventListener("mouseenter", () => {
      const i = Number(g.dataset.i);
      const [a, b] = binRange(i, BINS, lens, domain);
      svg.classList.add("hovering");
      svg.querySelectorAll(".bin.on").forEach((x) => x.classList.remove("on"));
      g.classList.add("on");
      const fa = Number.isFinite(a) ? formatValue(a, lens, lang) : "−∞";
      const fb = Number.isFinite(b) ? formatValue(b, lens, lang) : "+∞";
      caption.textContent = t("legend.bar", lang, { n: formatInt(counts[i], lang), a: fa, b: fb });
      onHover([a, b]);
    });
  });
  svg.addEventListener("mouseleave", reset);
}
