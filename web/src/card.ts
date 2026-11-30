import { esc, placeLine, rankOf, type Ctx } from "./context";
import { formatInt, formatNumber, formatValue } from "./format";
import { t } from "./i18n";
import { colorFor, scaleT } from "./scale";
import type { Lang, Lens, Props, Selection } from "./types";

export interface CardHandlers {
  onLens: (id: string) => void;
  onPlace: (code: string) => void;
  onClose: () => void;
}

function lensRows(ctx: Ctx, props: Props, active: Lens, kind: "hex" | "mun", lang: Lang): string {
  return ctx.meta.lenses
    .map((l) => {
      const v = props[l.id] as number | null;
      const pos = scaleT(v, l, l.domain[kind]);
      const gauge = pos === null
        ? `<span class="gauge empty"></span>`
        : `<span class="gauge"><span style="width:${Math.max(4, pos * 100).toFixed(1)}%;background:${colorFor(v, l, l.domain[kind])}"></span></span>`;
      return `<tr class="${l.id === active.id ? "on" : ""}" data-lens="${l.id}" tabindex="0">
        <th scope="row">${esc(t(`lens.${l.id}.label` as never, lang))}</th>
        <td class="num">${esc(formatValue(v, l, lang))}</td><td>${gauge}</td></tr>`;
    })
    .join("");
}

function sourceLine(ctx: Ctx, lens: Lens, lang: Lang): string {
  const srcs = lens.sources
    .map((id) => ctx.meta.sources.find((s) => s.id === id))
    .filter((s) => s !== undefined)
    .map((s) => `<a href="${esc(s.page)}" target="_blank" rel="noopener">${esc(lang === "es" ? s.title_es : s.title_en)}</a>`);
  return `<p class="card-source">${esc(t("card.source", lang))}: INE · ${lens.year}. ${srcs.join(" · ")}</p>`;
}

export function renderCard(el: HTMLElement, ctx: Ctx, sel: Selection | null, lens: Lens, lang: Lang, h: CardHandlers): void {
  if (!sel) {
    el.innerHTML = `<p class="card-empty">${esc(t("card.empty", lang))}</p>`;
    return;
  }
  const isHex = sel.kind === "hex";
  const props = isHex ? ctx.hexByKey.get(sel.key) : ctx.muns?.props.get(sel.key);
  const place = isHex ? null : ctx.placeByCode.get(sel.key);
  if (!props) {
    el.innerHTML = place
      ? `<h2 class="card-title">${esc(place.name)}</h2><p class="card-empty">${esc(t("loading", lang))}</p>`
      : `<p class="card-empty">${esc(t("card.empty", lang))}</p>`;
    return;
  }
  const kind = isHex ? "hex" : "mun";
  const v = props[lens.id] as number | null;
  let kicker = "";
  let title = "";
  let extra = "";
  if (isHex) {
    const parts = String(props.m || "").split(",").filter(Boolean).map((s) => s.split(":"));
    const first = parts[0] ? ctx.placeByCode.get(parts[0][0]) : undefined;
    kicker = t("card.hexTitle", lang, { km: formatNumber(ctx.meta.hex.areaKm2, 0, lang) });
    title = first ? first.name : "—";
    extra = `<p class="card-meta">${esc(t("card.land", lang))}: ${esc(formatNumber(Number(props.land), 0, lang))} km²</p>
      ${parts.length ? `<div class="covers"><span>${esc(t("card.hexCovers", lang))}:</span> ${parts
        .map(([code, share]) => {
          const p = ctx.placeByCode.get(code);
          return p ? `<button class="link" data-place="${esc(code)}">${esc(p.name)}</button> <span class="share">${esc(formatNumber(Number(share) * 100, 0, lang))}%</span>` : "";
        })
        .join(", ")}</div>` : ""}`;
  } else {
    kicker = place ? placeLine(ctx, place.prov) : "";
    title = String(props.n);
  }
  let rank = "";
  if (!isHex && v !== null && ctx.muns) {
    const sorted = ctx.muns.sorted.get(lens.id)!;
    rank = ` · ${esc(t("card.rank", lang, { r: formatInt(rankOf(v, sorted), lang), n: formatInt(sorted.length, lang) }))}`;
  }
  el.innerHTML = `
    <button class="card-close" aria-label="${esc(t("card.close", lang))}">×</button>
    <div class="card-kicker">${esc(kicker)}</div>
    <h2 class="card-title">${esc(title)}</h2>
    <p class="card-meta">${esc(t("card.population", lang))}: <strong>${esc(props.pop === null ? t("nodata", lang) : formatInt(Number(props.pop), lang))}</strong></p>
    <div class="card-hero">
      <span class="swatch ${v === null ? "nodata" : ""}" style="background:${colorFor(v, lens, lens.domain[kind])}"></span>
      <div><div class="hero-value">${esc(formatValue(v, lens, lang))}</div>
      <div class="hero-label">${esc(t(`lens.${lens.id}.label` as never, lang))}</div></div>
    </div>
    <p class="card-compare">${esc(t("card.spain", lang, { v: formatValue(lens.national, lens, lang) }))}${rank}</p>
    ${extra}
    <h3>${esc(t("card.allLenses", lang))}</h3>
    <table class="card-table"><tbody>${lensRows(ctx, props, lens, kind, lang)}</tbody></table>
    ${isHex ? `<p class="card-note">${esc(t("card.hexNote", lang))}</p>` : ""}
    ${sourceLine(ctx, lens, lang)}`;
  el.querySelector(".card-close")?.addEventListener("click", h.onClose);
  el.querySelectorAll<HTMLElement>("tr[data-lens]").forEach((tr) => {
    const go = () => h.onLens(tr.dataset.lens!);
    tr.addEventListener("click", go);
    tr.addEventListener("keydown", (e) => { if (e.key === "Enter") go(); });
  });
  el.querySelectorAll<HTMLElement>("[data-place]").forEach((b) => b.addEventListener("click", () => h.onPlace(b.dataset.place!)));
}
