import { describe, expect, it } from "vitest";
import { binRange, categoryColor, colorFor, fillColorExpression, histogram, NODATA, OTHER, PARTY_COLORS, SAME, scaleT, TIE, zoomBlend } from "../src/scale";
import type { Lens } from "../src/types";

const lens = (scale: Lens["scale"]): Lens => ({
  id: "v", group: "people", unit: "pct", scale, decimals: 1, level: "sec", year: 2024, sources: [],
  national: 0, domain: { hex: [0, 1], mun: [0, 1], city: [0, 1], dis: [0, 1] }, coverage: { hex: 1, mun: 1, city: 1, dis: 1 }, imputedSections: 0,
});

describe("scaleT", () => {
  it("is linear inside the domain and clamps outside", () => {
    expect(scaleT(15, lens("linear"), [10, 20])).toBeCloseTo(0.5);
    expect(scaleT(-100, lens("linear"), [10, 20])).toBe(0);
    expect(scaleT(1e9, lens("linear"), [10, 20])).toBe(1);
  });
  it("is logarithmic for log lenses; non-positive values clamp to the bottom", () => {
    expect(scaleT(100, lens("log"), [10, 1000])).toBeCloseTo(0.5);
    expect(scaleT(0, lens("log"), [10, 1000])).toBe(0);
  });
  it("centres diverging lenses on zero", () => {
    expect(scaleT(0, lens("diverging"), [-20, 20])).toBeCloseTo(0.5);
    expect(scaleT(-20, lens("diverging"), [-20, 20])).toBe(0);
  });
  it("returns null for missing values", () => {
    expect(scaleT(null, lens("linear"), [0, 1])).toBeNull();
    expect(colorFor(null, lens("linear"), [0, 1])).toBe(NODATA);
  });
});

describe("colours", () => {
  it("sequential runs light to dark", () => {
    const lum = (hex: string) => parseInt(hex.slice(1, 3), 16) + parseInt(hex.slice(3, 5), 16) + parseInt(hex.slice(5, 7), 16);
    const l = lens("linear");
    expect(lum(colorFor(0, l, [0, 1]))).toBeGreaterThan(lum(colorFor(0.5, l, [0, 1])));
    expect(lum(colorFor(0.5, l, [0, 1]))).toBeGreaterThan(lum(colorFor(1, l, [0, 1])));
  });
  it("the MapLibre expression guards nulls before interpolating", () => {
    const expr = fillColorExpression(lens("linear"), [0, 1]) as unknown[];
    expect(expr[0]).toBe("case");
    expect(JSON.stringify(expr[1])).toContain("null");
    expect(expr[2]).toBe(NODATA);
  });
});

describe("histogram", () => {
  it("counts every non-null value, extremes into the edge bins", () => {
    const h = histogram([null, -5, 0, 0.25, 0.5, 0.99, 7], lens("linear"), [0, 1], 4);
    expect(h.reduce((a, b) => a + b, 0)).toBe(6);
    expect(h[0]).toBe(2); // -5 and 0
    expect(h[3]).toBe(2); // 0.99 and 7
  });
  it("bin ranges tile the domain, open at both ends", () => {
    expect(binRange(0, 4, lens("linear"), [0, 1])).toEqual([-Infinity, 0.25]);
    expect(binRange(1, 4, lens("linear"), [0, 1])).toEqual([0.25, 0.5]);
    expect(binRange(3, 4, lens("linear"), [0, 1])).toEqual([0.75, Infinity]);
    const [a, b] = binRange(1, 2, lens("log"), [1, 100]);
    expect(a).toBeCloseTo(10);
    expect(b).toBe(Infinity);
  });
});

describe("zoomBlend", () => {
  it("interpolates between two colour expressions over a zoom range", () => {
    const a = fillColorExpression(lens("linear"), [0, 1]);
    const b = fillColorExpression(lens("linear"), [0, 10]);
    expect(zoomBlend(a, b, 9, 9.8)).toEqual(["interpolate", ["linear"], ["zoom"], 9, a, 9.8, b]);
  });
});

describe("winner lenses", () => {
  const win = { id: "win26", group: "vote26", unit: "party", scale: "categorical", decimals: 1, level: "mun", year: 2026, sources: [],
    national: "PP", domain: { hex: [0, 20], mun: [0, 20], city: [0, 20], dis: [0, 20] }, coverage: { hex: 1, mun: 1, city: 1, dis: 1 },
    imputedSections: null } as unknown as Lens;

  it("shades the party colour by margin: pale when close, full at 20+ points", () => {
    expect(categoryColor("PP", 25, win)).toBe(PARTY_COLORS.PP);
    expect(categoryColor("PP", 20, win)).toBe(PARTY_COLORS.PP);
    const close = categoryColor("PP", 0, win);
    expect(close).not.toBe(PARTY_COLORS.PP);
    expect(parseInt(close.slice(1, 3), 16)).toBeGreaterThan(parseInt(PARTY_COLORS.PP.slice(1, 3), 16)); // lighter
  });

  it("keeps ties, unchanged places, unknown parties and missing data apart", () => {
    expect(categoryColor("TIE", 0, win)).toBe(TIE);
    expect(categoryColor("=", null, win)).toBe(SAME);
    expect(categoryColor("XAV", 20, win)).toBe(OTHER);
    expect(categoryColor(null, null, win)).toBe(NODATA);
  });

  it("has no position on a numeric scale", () => {
    expect(scaleT("PP", win, [0, 20])).toBeNull();
  });

  it("builds a match expression on the party, missing first", () => {
    const e = fillColorExpression(win, [0, 20]) as unknown[];
    expect(e[0]).toBe("case");
    expect(JSON.stringify(e)).toContain('"match"');
    expect(JSON.stringify(e)).toContain('"win26m"');
  });
});
