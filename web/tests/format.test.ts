import { describe, expect, it } from "vitest";
import { formatNumber, formatValue } from "../src/format";
import type { Lens } from "../src/types";

const lens = (over: Partial<Lens>): Lens => ({
  id: "x", group: "people", unit: "pct", scale: "linear", decimals: 1, level: "sec", year: 2024, sources: [],
  national: 0, domain: { hex: [0, 1], mun: [0, 1], city: [0, 1], dis: [0, 1] }, coverage: { hex: 1, mun: 1, city: 1, dis: 1 }, imputedSections: 0, ...over,
});

describe("formatNumber", () => {
  it("uses Spanish separators (no grouping below 10,000)", () => {
    expect(formatNumber(1234.5, 1, "es")).toBe("1234,5");
    expect(formatNumber(12345.6, 0, "es")).toBe("12.346");
  });
  it("uses English separators", () => expect(formatNumber(1234.5, 1, "en")).toBe("1,234.5"));
});

describe("formatValue", () => {
  it("adds units per language", () => {
    expect(formatValue(5797.4, lens({ unit: "per_km2", decimals: 0, scale: "log" }), "es")).toBe("5797 hab./km²");
    expect(formatValue(20861, lens({ unit: "eur", decimals: 0 }), "en")).toBe("€20,861");
    expect(formatValue(20861, lens({ unit: "eur", decimals: 0 }), "es")).toBe("20.861 €");
    expect(formatValue(18.2, lens({ unit: "pct" }), "es")).toBe("18,2 %");
    expect(formatValue(18.2, lens({ unit: "pct" }), "en")).toBe("18.2%");
  });
  it("signs diverging lenses", () => {
    expect(formatValue(11.61, lens({ scale: "diverging" }), "es")).toBe("+11,6 %");
    expect(formatValue(-3.04, lens({ scale: "diverging" }), "en")).toBe("−3.0%");
  });
  it("shows missing as no data, never 0", () => {
    expect(formatValue(null, lens({}), "es")).toBe("sin datos");
    expect(formatValue(undefined, lens({}), "en")).toBe("no data");
  });
});

describe("party values", () => {
  const win = { id: "win26", unit: "party", scale: "categorical", decimals: 1 } as unknown as Lens;
  const swing = { id: "dpp", unit: "pts", scale: "diverging", decimals: 1 } as unknown as Lens;
  it("names parties, ties and unchanged places in both languages", () => {
    expect(formatValue("BILDU", win, "es")).toBe("EH Bildu");
    expect(formatValue("TIE", win, "en")).toBe("Tie");
    expect(formatValue("=", win, "es")).toBe("Sin cambio");
    expect(formatValue(null, win, "en")).toBe("no data");
  });
  it("writes changes in points with a sign", () => {
    expect(formatValue(3.25, swing, "en")).toBe("+3.3 pts");
    expect(formatValue(-1.5, swing, "es")).toBe("−1,5 p. p.");
  });
});
