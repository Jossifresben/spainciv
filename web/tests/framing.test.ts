import { describe, expect, it } from "vitest";
import { homePadding } from "../src/framing";

const centre = (vw: number) => {
  const p = homePadding(vw, 800, false);
  return p.left + (vw - p.left - p.right) / 2;
};

describe("home framing", () => {
  it("centres Spain in the window and keeps it clear of the panel", () => {
    for (const vw of [1438, 1512, 1920, 2560]) {
      const p = homePadding(vw, 800, false);
      expect(p.left).toBeGreaterThanOrEqual(416);
      expect(Math.abs(centre(vw) - vw / 2)).toBeLessThanOrEqual(20);
    }
  });
  it("on narrow screens does not shrink below 65% of the space beside the panel", () => {
    const vw = 1100;
    const p = homePadding(vw, 800, false);
    expect(vw - p.left - p.right).toBeGreaterThanOrEqual(Math.floor(0.65 * (vw - 416 - 48)));
    expect(p.left).toBe(416);
  });
  it("frames phones between the one-row top bar and the collapsed sheet", () => {
    expect(homePadding(390, 844, true)).toEqual({ top: 64, bottom: 164, left: 12, right: 12 });
  });
});
