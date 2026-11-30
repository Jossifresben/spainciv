import { describe, expect, it } from "vitest";
import { ABOUT } from "../src/about-text";
import { detectLang, STRINGS, t } from "../src/i18n";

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
    for (const id of ["density", "change", "age", "over65", "under18", "foreign", "income", "gini", "hhsize", "single"]) {
      expect(t(`lens.${id}.label` as never, "es")).not.toMatch(/^lens\./);
      expect(t(`lens.${id}.desc` as never, "en")).not.toMatch(/^lens\./);
    }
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
