import { describe, expect, it } from "vitest";
import { makePlaces, normalize, searchPlaces } from "../src/search";
import type { PlaceRow } from "../src/types";

const row = (code: string, name: string, pop: number): PlaceRow => [code, name, code.slice(0, 2), 0, 0, 0, 0, 0, 0, pop];
const places = makePlaces([
  row("10037", "Cáceres", 96651),
  row("10900", "Cáceres el Viejo", 40),
  row("09112", "Coruña del Conde", 70),
  row("15030", "A Coruña", 251543),
  row("08101", "L'Hospitalet de Llobregat", 280000),
  row("03014", "Alicante/Alacant", 360000),
  row("28079", "Madrid", 3506730),
  row("28006", "Alcobendas", 120000),
]);

describe("normalize", () => {
  it("strips accents, case and punctuation", () => {
    expect(normalize("  Cáceres ")).toBe("caceres");
    expect(normalize("L'Hospitalet")).toBe("l hospitalet");
    expect(normalize("A Coruña")).toBe("a coruna");
  });
});

describe("searchPlaces", () => {
  it("finds a name typed without accents, the bigger place first", () => {
    const r = searchPlaces("caceres", places);
    expect(r[0].code).toBe("10037");
  });
  it("ignores leading articles", () => {
    expect(searchPlaces("coruna", places)[0].code).toBe("15030");
    expect(searchPlaces("hospitalet", places)[0].code).toBe("08101");
  });
  it("matches either half of a bilingual name", () => {
    expect(searchPlaces("alacant", places)[0].code).toBe("03014");
  });
  it("ranks prefix matches above substring matches", () => {
    const r = searchPlaces("alc", places).map((p) => p.code);
    expect(r[0]).toBe("28006");
  });
  it("returns nothing for an empty query and respects the limit", () => {
    expect(searchPlaces("  ", places)).toEqual([]);
    expect(searchPlaces("a", places, 2)).toHaveLength(2);
  });
});
