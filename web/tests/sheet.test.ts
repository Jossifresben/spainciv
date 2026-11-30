import { describe, expect, it } from "vitest";
import { nearestState, nextState, PEEK_PX, sheetHeights } from "../src/sheet";

describe("phone sheet", () => {
  it("has a slim collapsed bar, half and nearly full heights", () => {
    expect(sheetHeights(844)).toEqual({ peek: PEEK_PX, half: 422, full: 743 });
  });
  it("snaps a drag to the nearest height", () => {
    expect(nearestState(120, 844)).toBe("peek");
    expect(nearestState(380, 844)).toBe("half");
    expect(nearestState(700, 844)).toBe("full");
  });
  it("a tap steps peek → half → full → peek", () => {
    expect(nextState("peek")).toBe("half");
    expect(nextState("half")).toBe("full");
    expect(nextState("full")).toBe("peek");
  });
});
