import { describe, expect, it } from "vitest";
import { makeDistrictPlaces, makePlaces, normalize, searchPlaces } from "../src/search";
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

describe("district search", () => {
  const rows = [
    ["2807902", "Arganzuela", "28079", -3.7, 40.4, -3.72, 40.39, -3.68, 40.41, 160028],
    ["2906703", null, "29067", -4.4, 36.7, -4.42, 36.69, -4.38, 36.71, 61000],
  ] as never;
  const d = makeDistrictPlaces(rows, (c) => ({ "28079": "Madrid", "29067": "Málaga" })[c] ?? "");

  it("finds named districts by name or with their city, and remembers their municipality", () => {
    expect(searchPlaces("arganz", d)[0].code).toBe("2807902");
    expect(searchPlaces("madrid argan", d)[0].code).toBe("2807902");
    expect(d[0].parent).toBe("28079");
  });

  it("finds unnamed districts by city and number, in either language", () => {
    for (const q of ["malaga distrito 3", "Málaga district 3", "malaga 3"]) expect(searchPlaces(q, d)[0]?.code).toBe("2906703");
    expect(searchPlaces("malaga 4", d)).toEqual([]);
  });

  it("lists a city before its districts", () => {
    const all = [...places, ...d];
    expect(searchPlaces("madrid", all)[0].code).toBe("28079");
  });
});
