import { describe, expect, it } from "vitest";
import { readState, writeState } from "../src/url";

describe("URL state", () => {
  it("round-trips every field", () => {
    const s = { lang: "en", lens: "income", place: "28079", view: "mun" } as const;
    expect(readState("?" + writeState(s))).toEqual(s);
  });
  it("ignores unknown or invalid values", () => {
    expect(readState("?lang=fr&view=3d&lens=income&x=1")).toEqual({ lens: "income" });
  });
  it("accepts hexagon and district ids as places", () => {
    expect(readState("?place=2807902").place).toBe("2807902");
    expect(readState("?place=P312_-5").place).toBe("P312_-5");
    expect(readState("?place=Pc-41_-60").place).toBe("Pc-41_-60"); // city hexagon
    expect(readState("?place=<script>").place).toBeUndefined();
  });
  it("omits empty fields", () => {
    expect(writeState({ lens: "age" })).toBe("lens=age");
  });
});
