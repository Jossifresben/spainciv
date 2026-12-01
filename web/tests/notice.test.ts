import { describe, expect, it } from "vitest";
import { shouldShowNotice } from "../src/notice";

describe("mobile notice", () => {
  it("shows on a phone until dismissed, never on desktop", () => {
    expect(shouldShowNotice(true, null)).toBe(true);
    expect(shouldShowNotice(true, "dismissed")).toBe(false);
    expect(shouldShowNotice(false, null)).toBe(false);
  });
});
