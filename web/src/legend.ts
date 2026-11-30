import { esc } from "./context";
import { formatInt, formatValue } from "./format";
import { t } from "./i18n";
import { binRange, colorFor, histogram, scaleT } from "./scale";
import type { Lang, Lens } from "./types";

const W = 320;
const H = 56;
const BINS = 24;

export interface LegendArgs {
  el: HTMLElement;
  lens: Lens;
  kind: "hex" | "mun";
  values: (number | null)[];
  lang: Lang;
  onHover: (range: [number, number] | null) => void;
}

/** Histogram legend: bars are places per value bin, coloured by the scale; hover highlights them. */
export function renderLegend({ el, lens, kind, values, lang, onHover }: LegendArgs): void {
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
  const anchor = natX === null ? "middle" : natX < 60 ? "start" : natX > W - 60 ? "end" : "middle";
  el.innerHTML = `
    <div class="legend-title">${esc(t(kind === "hex" ? "legend.hex" : "legend.mun", lang, { n: formatInt(n, lang) }))}</div>
    <svg class="legend-svg" viewBox="0 0 ${W} ${H + 34}" role="img" aria-label="${esc(t(`lens.${lens.id}.label` as never, lang))}">
      ${bars}
      <line x1="0" x2="${W}" y1="${H + 0.5}" y2="${H + 0.5}" class="baseline"></line>
      ${natX === null ? "" : `<line x1="${natX}" x2="${natX}" y1="2" y2="${H + 6}" class="national"></line>
        <text x="${natX}" y="${H + 17}" text-anchor="${anchor}" class="national-label">${esc(t("legend.spain", lang))} ${esc(formatValue(nat, lens, lang))}</text>`}
      <text x="0" y="${H + 31}" class="tick">≤ ${esc(formatValue(domain[0], lens, lang))}</text>
      <text x="${W}" y="${H + 31}" text-anchor="end" class="tick">≥ ${esc(formatValue(domain[1], lens, lang))}</text>
    </svg>
    <div class="legend-caption" aria-live="polite">${esc(t("legend.hint", lang))}</div>`;

  const caption = el.querySelector<HTMLElement>(".legend-caption")!;
  const svg = el.querySelector<SVGSVGElement>("svg")!;
  const reset = () => {
    svg.classList.remove("hovering");
    svg.querySelectorAll(".bin.on").forEach((b) => b.classList.remove("on"));
    caption.textContent = t("legend.hint", lang);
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
