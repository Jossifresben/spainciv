import { esc } from "./context";
import { formatInt, partyName } from "./format";
import { t } from "./i18n";
import { categoryColor, PARTY_COLORS, partyColor, SAME, TIE } from "./scale";
import type { Kind, Lang, Lens } from "./types";

export interface PartyLegendArgs {
  el: HTMLElement;
  lens: Lens;
  kind: Kind;
  values: (number | string | null)[];
  lang: Lang;
  source: string;
  /** the selected place's winner, marked in the list */
  place: { name: string; value: number | string | null } | null;
  onHover: (party: string | null) => void;
}

/**
 * Legend for the winner lenses: one row per party that wins somewhere on this layer, with how many
 * places it wins, most first; hovering a row highlights those places. Below, the shade key.
 */
export function renderPartyLegend({ el, lens, kind, values, lang, source, place, onHover }: PartyLegendArgs): void {
  const counts = new Map<string, number>();
  for (const v of values) if (typeof v === "string") counts.set(v, (counts.get(v) ?? 0) + 1);
  const rows = [...counts.entries()].sort((a, b) => (a[0] === "=" ? 1 : b[0] === "=" ? -1 : b[1] - a[1]));
  const total = [...counts.values()].reduce((a, b) => a + b, 0);
  const swatch = (p: string) => (p === "=" ? SAME : p === "TIE" ? TIE : partyColor(p));
  const label = (k: string) => esc(t(`lens.${lens.id}.${k}` as never, lang));
  const known = (p: string) => p in PARTY_COLORS || p === "=" || p === "TIE";
  const ramp = (c: string) => `linear-gradient(to right, ${categoryColor("x", 0, { ...lens, domain: lens.domain })}, ${c})`;
  el.innerHTML = `
    <div class="legend-head"><span class="legend-name">${label("label")}</span><span class="legend-src">${esc(source)}</span></div>
    <p class="legend-desc">${label("desc")}</p>
    <ul class="party-list" role="list">${rows.map(([p, n]) => `
      <li class="party-row${place?.value === p ? " is-place" : ""}" data-party="${esc(p)}">
        <i class="party-swatch" style="background:${swatch(p)}"></i>
        <span class="party-name">${esc(partyName(p, lang))}${known(p) ? "" : ` <span class="muted">(${esc(t("legend.other", lang))})</span>`}</span>
        <span class="party-n">${esc(formatInt(n, lang))}</span>
      </li>`).join("")}</ul>
    ${lens.id === "flip" ? "" : `<div class="party-shade"><span class="shade-bar" style="background:${ramp(partyColor("PP"))}"></span><span class="shade-bar" style="background:${ramp(partyColor("PSOE"))}"></span>
      <span class="muted">${esc(t("legend.shade", lang))}</span></div>`}
    <div class="legend-caption" aria-live="polite">${esc(`${t(`legend.${kind}`, lang, { n: formatInt(total, lang) })} · ${t("legend.partyHint", lang)}`)}</div>`;
  el.querySelectorAll<HTMLElement>(".party-row").forEach((row) => {
    row.addEventListener("mouseenter", () => {
      el.querySelectorAll(".party-row.on").forEach((r) => r.classList.remove("on"));
      row.classList.add("on");
      onHover(row.dataset.party!);
    });
  });
  el.querySelector(".party-list")?.addEventListener("mouseleave", () => {
    el.querySelectorAll(".party-row.on").forEach((r) => r.classList.remove("on"));
    onHover(null);
  });
}
