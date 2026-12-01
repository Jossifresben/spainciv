import { describe, expect, it } from "vitest";
import { ABOUT } from "../src/about-text";
import { detectLang, STRINGS, t } from "../src/i18n";
import { GROUP_ORDER } from "../src/profile";

describe("string tables", () => {
  it("ES and EN define exactly the same keys, none empty", () => {
    const es = Object.keys(STRINGS.es).sort();
    const en = Object.keys(STRINGS.en).sort();
    expect(en).toEqual(es);
    for (const lang of ["es", "en"] as const) {
      for (const [k, v] of Object.entries(STRINGS[lang])) expect(v.trim(), `${lang}.${k}`).not.toBe("");
    }
  });

  it("About page text is complete in both languages", () => {
    expect(Object.keys(ABOUT.en).sort()).toEqual(Object.keys(ABOUT.es).sort());
    for (const lang of ["es", "en"] as const) {
      for (const [k, v] of Object.entries(ABOUT[lang])) expect(String(v).trim(), `${lang}.${k}`).not.toBe("");
    }
  });

  it("every lens id has a label and a description", () => {
    const ids = [
      "density", "change", "age", "over65", "under18", "foreign", "bornabroad", "income", "gini", "poverty", "wages", "pensions",
      "unempben", "unemployment", "employment", "tertiary", "hhsize", "single", "nonmain", "renting", "elevation", "slope",
      "win26", "turnout26", "pp26", "psoe26", "vox26", "fa26", "win23", "turnout23", "pp23", "psoe23", "vox23", "sumar23",
      "flip", "dturnout", "dpp", "dpsoe", "dvox",
      "women", "dependency", "ageing", "masc", "students", "retired", "bighh", "divorced", "widowed",
    ];
    for (const id of ids) {
      expect(t(`lens.${id}.label` as never, "es")).not.toMatch(/^lens\./);
      expect(t(`lens.${id}.desc` as never, "en")).not.toMatch(/^lens\./);
    }
  });

  it("every lens group has a name", () => {
    for (const g of GROUP_ORDER) expect(t(`group.${g}`, "es")).not.toMatch(/^group\./);
  });

  it("interpolates variables", () => {
    expect(t("card.rank", "en", { r: 3, n: "8,132" })).toBe("Ranked 3 of 8,132 municipalities");
  });
});

describe("detectLang", () => {
  it("prefers a stored choice", () => expect(detectLang(["en-US"], "es")).toBe("es"));
  it("maps Spanish and co-official languages to es", () => {
    for (const l of ["es-ES", "ca", "gl-ES", "eu"]) expect(detectLang([l], null)).toBe("es");
  });
  it("falls back to English", () => expect(detectLang(["fr-FR", "de"], null)).toBe("en"));
});
