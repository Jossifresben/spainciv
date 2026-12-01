import { describe, expect, it } from "vitest";
import { pyramidRows } from "../src/pyramid";

describe("pyramidRows", () => {
  it("splits the 84 counts into men and women, Spanish and foreign, per age group", () => {
    const ages = ["0-4", "5-9"];
    const counts = [10, 20, 1, 2, 11, 21, 3, 4]; // men es, men fx, women es, women fx; two ages each
    const { rows, total } = pyramidRows(counts, ages);
    expect(rows[0]).toEqual({ age: "0-4", men: 10, menFx: 1, women: 11, womenFx: 3 });
    expect(rows[1]).toEqual({ age: "5-9", men: 20, menFx: 2, women: 21, womenFx: 4 });
    expect(total).toBe(72);
  });
});
