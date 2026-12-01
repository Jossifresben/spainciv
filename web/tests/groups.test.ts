import { describe, expect, it } from "vitest";
import { GroupLoader, mergeValues } from "../src/groups";
import type { Props } from "../src/types";

const feats = (): { properties: Props }[] => [{ properties: { c: "a" } }, { properties: { c: "b" } }];

describe("mergeValues", () => {
  it("adds every column by position", () => {
    const f = feats();
    mergeValues(f, { n: 2, values: { density: [1.5, null], win26: ["PP", "TIE"] } });
    expect(f[0].properties).toEqual({ c: "a", density: 1.5, win26: "PP" });
    expect(f[1].properties.density).toBeNull();
  });
  it("refuses a file for another layer", () => {
    expect(() => mergeValues(feats(), { n: 3, values: {} })).toThrow(/3 features/);
  });
});

describe("GroupLoader", () => {
  it("fetches each group once per layer and reports each merge", async () => {
    const fetched: string[] = [];
    const merged: string[] = [];
    const loader = new GroupLoader(async (path) => { fetched.push(path); return { n: 2, values: { x: [1, 2] } }; },
      (kind, group) => merged.push(`${group}-${kind}`));
    const f = feats();
    await Promise.all([loader.ensure("mun", "people", f), loader.ensure("mun", "people", f)]);
    await loader.ensure("hex", "people", feats());
    expect(fetched).toEqual(["data/v/people-mun.json", "data/v/people-hex.json"]);
    expect(merged).toEqual(["people-mun", "people-hex"]);
    expect(f[1].properties.x).toBe(2);
  });
  it("retries a group whose file failed", async () => {
    let n = 0;
    const loader = new GroupLoader(async () => { if (n++ === 0) throw new Error("offline"); return { n: 2, values: {} }; }, () => {});
    await expect(loader.ensure("hex", "land", feats())).rejects.toThrow("offline");
    await expect(loader.ensure("hex", "land", feats())).resolves.toBeUndefined();
  });
});
