import { districtName, esc, placeLine, rankOf, sourceLabel, type Ctx } from "./context";
import { formatInt, formatNumber, formatValue } from "./format";
import { t } from "./i18n";
import { groupLenses, profileRows } from "./profile";
import { categoryColor, colorFor, valueColor } from "./scale";
import type { Kind, Lang, Lens, Props, Selection } from "./types";

export interface CardHandlers {
  onLens: (id: string) => void;
  onPlace: (code: string) => void;
  onDistrict: (code: string) => void;
  onClose: () => void;
}

/** What the panel shows for the current selection; null props = data not loaded yet. */
export interface Subject {
  kind: Kind;
  props: Props | null;
  name: string;
  kicker: string;
}

/**
 * What to call a place on the map. A city hexagon is named after its district ("Tetuán", in Madrid),
 * so its own value is never mistaken for the whole city's; a big hexagon after its main municipality.
 */
export function placeLabel(ctx: Ctx, kind: Kind, props: Props, lang: Lang): { name: string; context: string; size: string } {
  const mainMun = () => ctx.placeByCode.get(String(props.m || "").split(",")[0]?.split(":")[0])?.name ?? "—";
  if (kind === "mun") return { name: String(props.n), context: "", size: "" };
  if (kind === "dis") return { name: districtName(ctx, String(props.c), lang), context: ctx.placeByCode.get(String(props.m))?.name ?? "", size: "" };
  if (kind === "city") {
    const size = t("card.cityTitle", lang, { km: formatNumber(ctx.meta.city.areaKm2, 0, lang) });
    if (!props.dd) return { name: mainMun(), context: "", size };
    const dd = String(props.dd);
    const mun = ctx.placeByCode.get(dd.slice(0, 5))?.name ?? "";
    const name = districtName(ctx, dd, lang);
    return { name, context: ctx.districtRows.get(dd)?.[1] ? mun : "", size };
  }
  return { name: mainMun(), context: "", size: t("card.hexTitle", lang, { km: formatNumber(ctx.meta.hex.areaKm2, 0, lang) }) };
}

/** Resolve the selection (or Spain, when sel is null) to the props and names the panel needs. */
export function subjectOf(ctx: Ctx, sel: Selection | null, lang: Lang): Subject | null {
  if (!sel) return null;
  if (sel.kind === "dis") {
    const mun = ctx.placeByCode.get(sel.key.slice(0, 5));
    return {
      kind: "dis",
      props: ctx.districts?.props.get(sel.key) ?? null,
      name: districtName(ctx, sel.key, lang),
      kicker: t("card.disKicker", lang, { d: Number(sel.key.slice(5)), mun: mun?.name ?? "" }),
    };
  }
  if (sel.kind !== "mun") {
    const props = (sel.kind === "city" ? ctx.cities?.props.get(sel.key) : ctx.hexByKey.get(sel.key)) ?? null;
    if (!props) return { kind: sel.kind, props, name: "—", kicker: "" };
    const l = placeLabel(ctx, sel.kind, props, lang);
    if (sel.kind === "city") {
      // The card names the district and its municipality; the hexagon's size stays in the tooltip only.
      const main = ctx.placeByCode.get(String(props.m || "").split(",")[0]?.split(":")[0]);
      return { kind: "city", props, name: l.name, kicker: l.context || (main ? placeLine(ctx, main.prov) : "") };
    }
    return { kind: sel.kind, props, name: l.name, kicker: l.context ? `${l.size} · ${l.context}` : l.size };
  }
  const place = ctx.placeByCode.get(sel.key);
  const props = ctx.muns?.props.get(sel.key) ?? null;
  return { kind: "mun", props, name: props ? String(props.n) : (place?.name ?? sel.key), kicker: place ? placeLine(ctx, place.prov) : "" };
}

/** The big value: a place's (props) or Spain's (props null). Winner lenses add the margin. */
function hero(ctx: Ctx, props: Props | null, lens: Lens, kind: Kind, lang: Lang): string {
  if (!props && lens.id === "flip") {
    // Spain has no single "flip": count the places whose winner changed, on the finest layer loaded
    const vals = ctx.muns?.values.get("flip") ?? ctx.hexValues.get("flip") ?? [];
    const known = vals.filter((v) => typeof v === "string");
    const changed = known.filter((v) => v !== "=").length;
    const what = t(ctx.muns ? "legend.mun" : "legend.hex", lang, { n: formatInt(known.length, lang) });
    return `<div class="card-hero"><span class="swatch" style="background:${categoryColor("PP", 20, lens)}"></span>
      <div><div class="hero-value">${esc(formatInt(changed, lang))}</div>
      <div class="hero-label">${esc(t("flip.national", lang, { what }))}</div></div></div>`;
  }
  const raw = props ? props[lens.id] : lens.national;
  const v = typeof raw === "number" || typeof raw === "string" ? raw : null;
  const nationalMargin = lens.id === "win23" ? ctx.meta.elections.nationalMargin23 : ctx.meta.elections.nationalMargin26;
  const margin = props ? props[lens.id + "m"] : lens.id === "flip" ? null : nationalMargin;
  const color = props ? valueColor(props, lens, lens.domain[kind])
    : lens.scale === "categorical" ? categoryColor(v, margin, lens) : colorFor(typeof v === "number" ? v : null, lens, lens.domain[kind]);
  const sub = lens.scale === "categorical" && typeof margin === "number" && v !== "=" && v !== "TIE"
    ? `<div class="hero-sub">${esc(t("card.margin", lang, { p: formatNumber(margin, 1, lang) }))}</div>` : "";
  return `<div class="card-hero">
      <span class="swatch ${v === null ? "nodata" : ""}" style="background:${color}"></span>
      <div><div class="hero-value">${esc(formatValue(v, lens, lang))}</div>
      <div class="hero-label">${esc(t(`lens.${lens.id}.label` as never, lang))}</div>${sub}</div>
    </div>`;
}

/** Top of the panel: the selected place's headline, or Spain's when nothing is selected. */
export function renderHeadline(el: HTMLElement, ctx: Ctx, sel: Selection | null, lens: Lens, lang: Lang, h: CardHandlers): void {
  const s = subjectOf(ctx, sel, lang);
  if (!s) {
    el.innerHTML = `
      <div class="card-kicker">${esc(t("spain.kicker", lang))}</div>
      <h2 class="card-title">${esc(t("spain.title", lang))}</h2>
      <p class="card-meta">${esc(t("card.population", lang))}: <strong>${esc(formatInt(ctx.meta.totals.population, lang))}</strong></p>
      ${hero(ctx, null, lens, "hex", lang)}
      <p class="card-hint">${esc(t("card.empty", lang))}</p>`;
    return;
  }
  const close = `<button class="card-close" aria-label="${esc(t("card.close", lang))}">×</button>`;
  if (!s.props) {
    el.innerHTML = `${close}<div class="card-kicker">${esc(s.kicker)}</div><h2 class="card-title">${esc(s.name)}</h2>
      <p class="card-hint">${esc(t("loading", lang))}</p>`;
    el.querySelector(".card-close")?.addEventListener("click", h.onClose);
    return;
  }
  const p = s.props;
  const v = typeof p[lens.id] === "number" ? (p[lens.id] as number) : null;
  let compare = esc(t("card.spain", lang, { v: formatValue(lens.national, lens, lang) }));
  if (s.kind === "mun" && v !== null && ctx.muns) {
    const sorted = ctx.muns.sorted.get(lens.id)!;
    compare += ` · ${esc(t("card.rank", lang, { r: formatInt(rankOf(v, sorted), lang), n: formatInt(sorted.length, lang) }))}`;
  }
  if (s.kind === "dis" && v !== null && ctx.districts) {
    const siblings = [...ctx.districts.props.values()].filter((p) => p.m === sel!.key.slice(0, 5)).map((p) => p[lens.id]);
    const sorted = siblings.filter((x): x is number => typeof x === "number").sort((a, b) => b - a);
    const mun = ctx.placeByCode.get(sel!.key.slice(0, 5))?.name ?? "";
    compare += ` · ${esc(t("card.disRank", lang, { r: formatInt(rankOf(v, sorted), lang), n: formatInt(sorted.length, lang), mun }))}`;
  }
  let extra = "";
  const link = (code: string, attr: "place" | "dis") =>
    `<button class="link" data-${attr}="${esc(code)}">${esc(attr === "dis" ? districtName(ctx, code, lang) : (ctx.placeByCode.get(code)?.name ?? code))}</button>`;
  if (s.kind === "dis") {
    extra = `<p class="card-meta">${esc(t("card.land", lang))}: ${esc(formatNumber(Number(p.land), 1, lang))} km² · ${link(sel!.key.slice(0, 5), "place")}</p>`;
  } else if (s.kind === "mun") {
    const own = [...ctx.districtRows.keys()].filter((c) => c.startsWith(sel!.key));
    if (own.length > 1) extra = `<div class="covers"><span>${esc(t("card.districts", lang))}:</span> ${own.map((c) => link(c, "dis")).join(" · ")}</div>`;
  } else {
    const parts = String(p.m || "").split(",").filter(Boolean).map((x) => x.split(":"));
    extra = `<p class="card-meta">${esc(t("card.land", lang))}: ${esc(formatNumber(Number(p.land), 0, lang))} km²</p>
      ${parts.length ? `<div class="covers"><span>${esc(t("card.hexCovers", lang))}:</span> ${parts
        .map(([code, share]) => {
          const pl = ctx.placeByCode.get(code);
          return pl ? `<button class="link" data-place="${esc(code)}">${esc(pl.name)}</button> <span class="share">${esc(formatNumber(Number(share) * 100, 0, lang))}%</span>` : "";
        })
        .filter(Boolean)
        .join(", ")}</div>` : ""}
      ${s.kind === "city" && p.dd ? `<p class="card-meta">${esc(t("card.district", lang))}: ${link(String(p.dd), "dis")}</p>` : ""}`;
  }
  el.innerHTML = `${close}
    <div class="card-kicker">${esc(s.kicker)}</div>
    <h2 class="card-title">${esc(s.name)}</h2>
    <p class="card-meta">${esc(t("card.population", lang))}: <strong>${esc(p.pop === null ? t("nodata", lang) : formatInt(Number(p.pop), lang))}</strong></p>
    ${hero(ctx, p, lens, s.kind, lang)}
    <p class="card-compare">${compare}</p>
    ${extra}`;
  el.querySelector(".card-close")?.addEventListener("click", h.onClose);
  el.querySelectorAll<HTMLElement>("[data-place]").forEach((b) => b.addEventListener("click", () => h.onPlace(b.dataset.place!)));
  el.querySelectorAll<HTMLElement>("[data-dis]").forEach((b) => b.addEventListener("click", () => h.onDistrict(b.dataset.dis!)));
}

function sourceLine(ctx: Ctx, lens: Lens, lang: Lang): string {
  const srcs = lens.sources
    .map((id) => ctx.meta.sources.find((s) => s.id === id))
    .filter((s) => s !== undefined)
    .map((s) => `<a href="${esc(s.page)}" target="_blank" rel="noopener">${esc(lang === "es" ? s.title_es : s.title_en)}</a>`);
  return `<p class="card-source">${esc(t("card.source", lang))} (${esc(t(`lens.${lens.id}.label` as never, lang))}): ${esc(sourceLabel(ctx, lens))}. ${srcs.join(" · ")}</p>`;
}

const pct = (x: number) => `${(x * 100).toFixed(1)}%`;

/** Every lens for the place (dot) against Spain (tick), grouped like the selector; rows switch the lens. */
export function renderProfile(el: HTMLElement, ctx: Ctx, sel: Selection | null, lens: Lens, lang: Lang, h: CardHandlers): void {
  const s = subjectOf(ctx, sel, lang);
  if (s && !s.props) { el.innerHTML = ""; return; }
  const kind = s?.kind ?? "hex";
  const rows = new Map(profileRows(ctx.meta.lenses, s?.props ?? null, kind).map((r) => [r.lens.id, r]));
  const key = s
    ? `<div class="profile-key"><span><i class="key-dot"></i>${esc(s.name)}</span><span><i class="key-tick"></i>${esc(t("legend.spain", lang))}</span></div>`
    : "";
  const groups = groupLenses(ctx.meta.lenses).map(({ group, lenses }) => `
    <div class="group-label">${esc(t(`group.${group}`, lang))}</div>
    <table class="profile-table"><tbody>${lenses.map((l) => {
      const r = rows.get(l.id)!;
      const strip = !s ? "" : `<td class="strip-cell"><span class="strip">${
        r.tick === null ? "" : `<i class="tick" style="left:${pct(r.tick)}"></i>`}${
        r.dot === null ? "" : `<i class="dot" style="left:${pct(r.dot)};background:${valueColor(s.props, l, l.domain[kind])}"></i>`}${
        l.scale === "categorical" && r.value !== null ? `<i class="party-chip" style="background:${valueColor(s.props, l, l.domain[kind])}"></i>` : ""}</span></td>`;
      return `<tr class="${l.id === lens.id ? "on" : ""}" data-lens="${l.id}" tabindex="0">
        <th scope="row">${esc(t(`lens.${l.id}.label` as never, lang))}</th>
        <td class="num">${r.pending ? "…" : esc(formatValue(r.value, l, lang))}</td>${strip}</tr>`;
    }).join("")}</tbody></table>`).join("");
  el.innerHTML = `<h3>${esc(t("profile.title", lang))}</h3>${key}${groups}
    ${s?.kind === "hex" || s?.kind === "city" ? `<p class="card-note">${esc(t("card.hexNote", lang))}</p>` : ""}
    ${s?.kind === "dis" ? `<p class="card-note">${esc(t("card.disNote", lang))}</p>` : ""}
    ${["vote26", "vote23", "swing"].includes(lens.group) ? `<p class="card-note">${esc(t("card.voteNote", lang))}</p>` : ""}
    ${sourceLine(ctx, lens, lang)}`;
  el.querySelectorAll<HTMLElement>("tr[data-lens]").forEach((tr) => {
    const go = () => h.onLens(tr.dataset.lens!);
    tr.addEventListener("click", go);
    tr.addEventListener("keydown", (e) => { if (e.key === "Enter") go(); });
  });
}
