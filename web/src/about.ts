import "./styles.css";
import { ABOUT, type AboutKey } from "./about-text";
import { esc } from "./context";
import { formatInt, formatNumber, formatValue } from "./format";
import { detectLang, t } from "./i18n";
import type { Lang, Meta } from "./types";
import { readState } from "./url";

function fill(s: string, vars: Record<string, string>): string {
  return s.replace(/\{(\w+)\}/g, (_, k: string) => esc(vars[k] ?? `{${k}}`));
}

function render(meta: Meta, lang: Lang): void {
  const A = (k: AboutKey) => ABOUT[lang][k];
  const change = meta.lenses.find((l) => l.id === "change");
  const date = new Intl.DateTimeFormat(lang === "es" ? "es-ES" : "en-GB", { dateStyle: "long" }).format(new Date(meta.generated));
  const vars = {
    sections: formatInt(meta.totals.sections, lang),
    hexes: formatInt(meta.hex.count, lang),
    km: formatNumber(meta.hex.sizeKm, 1, lang),
    area: formatNumber(meta.hex.areaKm2, 1, lang),
    muns: formatInt(meta.totals.municipalities, lang),
    new: formatInt(meta.totals.municipalities - (change?.coverage.mun ?? meta.totals.municipalities), lang),
    merged: formatInt(meta.totals.unmatchedPadronCodes.length, lang),
    parents: formatInt(meta.city.parents, lang),
    cities: formatInt(meta.city.count, lang),
    ckm: formatNumber(meta.city.sizeKm, 2, lang),
    carea: formatNumber(meta.city.areaKm2, 0, lang),
    dcount: formatInt(meta.districts.count, lang),
    dmuns: formatInt(meta.districts.municipalities, lang),
    dnamed: formatInt(meta.districts.named, lang),
    csections: formatInt(meta.census.sections, lang),
    chidden: formatInt(meta.census.hiddenSections, lang),
    chiddenPeople: formatInt(meta.census.hiddenPeople, lang),
    cmissing: formatInt(meta.totals.municipalities - meta.census.municipalities, lang),
    vcities: meta.elections.districtCityNames26.join(", "),
    vdist: formatInt(meta.elections.districts26, lang),
    v23: formatInt(meta.elections.sections23, lang),
    pyear: String(meta.pyramid.year),
    d: date,
  };
  const P = (k: AboutKey) => `<p>${fill(A(k), vars)}</p>`;
  const src = (id: string) => meta.sources.find((s) => s.id === id);
  const lensRows = meta.lenses.map((l) => `<tr>
      <th scope="row">${esc(t(`lens.${l.id}.label` as never, lang))}</th>
      <td class="num">${l.year}</td>
      <td class="num">${l.id === "flip" ? "—" : esc(formatValue(l.national, l, lang))}</td>
      <td class="num">${esc(formatInt(l.coverage.mun, lang))} / ${esc(formatInt(meta.totals.municipalities, lang))}</td>
      <td class="num">${l.imputedSections === null ? "—" : esc(formatInt(l.imputedSections, lang))}</td>
      <td>${l.sources.map((id) => src(id)).filter((s) => s).map((s) => `<a href="${esc(s!.page)}" target="_blank" rel="noopener">${esc(s!.id)}</a>`).join(", ")}</td>
    </tr>`).join("");
  const sourceRows = meta.sources.map((s) => `<tr>
      <td><a href="${esc(s.page)}" target="_blank" rel="noopener">${esc(lang === "es" ? s.title_es : s.title_en)}</a><div class="muted mono">${esc(s.id)}</div></td>
      <td>${esc(s.retrieved)}</td>
      <td class="num">${esc(formatNumber(s.bytes / 1e6, 1, lang))} MB</td>
      <td class="mono" title="${esc(s.sha256)}">${esc(s.sha256.slice(0, 16))}…</td>
      <td>${s.publisher === "INE" ? `<a href="https://www.ine.es/aviso_legal" target="_blank" rel="noopener">${esc(A("ineLicense"))}</a>`
        : s.publisher === "Ministerio del Interior" ? esc(A("interiorLicense")) : esc(s.license)}${s.manual ? ` <span class="muted">${esc(A("manualNote"))}</span>` : ""}</td>
    </tr>`).join("");

  document.documentElement.lang = lang;
  document.title = `${A("title")} · Hexpaña`;
  document.getElementById("about")!.innerHTML = `
    <nav class="about-nav"><a href="index.html?lang=${lang}">${esc(A("back"))}</a>
      <button id="lang-btn" class="chip" aria-label="${esc(t("lang.switchLabel", lang))}">${esc(t("lang.switch", lang))}</button></nav>
    <h1>${esc(A("title"))}</h1>
    <p class="lead">${esc(A("intro"))}</p>
    <h2>${esc(A("authorTitle"))}</h2><p>${A("author")}</p>
    <h2>${esc(A("creditTitle"))}</h2><p>${A("credit")}</p>
    <h2>${esc(A("howTitle"))}</h2>${P("how1")}${P("how2")}${P("how3")}${P("how4")}${P("how5")}${P("how6")}${P("how7")}${P("how8")}${P("how9")}${P("how10")}${P("how11")}
    <h2>${esc(A("lensesTitle"))}</h2>
    <div class="table-wrap"><table class="data-table"><thead><tr>
      <th>${esc(A("colLens"))}</th><th class="num">${esc(A("colYear"))}</th><th class="num">${esc(A("colSpain"))}</th>
      <th class="num">${esc(A("colCoverage"))}</th><th class="num">${esc(A("colImputed"))}</th><th>${esc(A("colSource"))}</th>
    </tr></thead><tbody>${lensRows}</tbody></table></div>
    <p class="muted table-note">${esc(A("imputedNote"))}</p>
    <h2>${esc(A("sourcesTitle"))}</h2><p>${esc(A("sourcesIntro"))}</p>
    <div class="table-wrap"><table class="data-table"><thead><tr>
      <th>${esc(A("colTitle"))}</th><th>${esc(A("colRetrieved"))}</th><th class="num">${esc(A("colSize"))}</th>
      <th>${esc(A("colSha"))}</th><th>${esc(A("colLicense"))}</th>
    </tr></thead><tbody>${sourceRows}</tbody></table></div>
    <h2>${esc(A("limitsTitle"))}</h2><ul>${(["limit1", "limit2", "limit3", "limit4", "limit5", "limit6", "limit7", "limit8"] as const).map((k) => `<li>${fill(A(k), vars)}</li>`).join("")}</ul>
    <h2>${esc(A("techTitle"))}</h2>${P("tech")}
    <h2>${esc(A("builtTitle"))}</h2>${P("built")}
    <div class="table-wrap">${A("builtTable")}</div>
    <p class="muted table-note">${esc(A("builtNote"))}</p>
    <h2>${esc(A("licenseTitle"))}</h2>${P("license")}
    <h2>${esc(A("citeTitle"))}</h2><p class="cite">${A("cite")}</p>
    <p class="muted">${fill(A("generated"), vars)}</p>`;
  document.getElementById("lang-btn")!.addEventListener("click", () => {
    const next: Lang = lang === "es" ? "en" : "es";
    localStorage.setItem("lang", next);
    history.replaceState(null, "", `?lang=${next}`);
    render(meta, next);
  });
}

const lang = readState(location.search).lang ?? detectLang(navigator.languages ?? [navigator.language], localStorage.getItem("lang"));
fetch("data/meta.json")
  .then((r) => r.json() as Promise<Meta>)
  .then((meta) => render(meta, lang))
  .catch((e: unknown) => {
    document.getElementById("about")!.textContent = String(e);
  });
