import { describe, expect, it } from "vitest";
import { loadSavedView, parseSavedView, saveView } from "../src/lastview";

describe("last view", () => {
  it("round-trips position and place through storage", () => {
    const store = new Map<string, string>();
    const storage = { getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => void store.set(k, v) };
    saveView({ lng: -3.703456789, lat: 40.401234567, zoom: 11.2345, place: "2807902" }, storage);
    expect(loadSavedView(storage)).toEqual({ lng: -3.70346, lat: 40.40123, zoom: 11.23, place: "2807902" });
  });

  it("ignores anything malformed or far from Spain", () => {
    expect(parseSavedView(null)).toBeNull();
    expect(parseSavedView("not json")).toBeNull();
    expect(parseSavedView(JSON.stringify({ lng: 2.17, lat: 41.38 }))).toBeNull(); // no zoom
    expect(parseSavedView(JSON.stringify({ lng: 139.7, lat: 35.7, zoom: 9 }))).toBeNull(); // Tokyo
    expect(parseSavedView(JSON.stringify({ lng: -3.7, lat: 40.4, zoom: 40 }))).toBeNull();
  });

  it("keeps a valid position but drops an unknown place id", () => {
    expect(parseSavedView(JSON.stringify({ lng: -3.7, lat: 40.4, zoom: 9, place: "<script>" }))).toEqual({ lng: -3.7, lat: 40.4, zoom: 9 });
    expect(parseSavedView(JSON.stringify({ lng: -15.4, lat: 28.1, zoom: 10, place: "Cc-3_4" }))?.place).toBe("Cc-3_4");
  });

  it("never throws when storage is unavailable", () => {
    const broken = { getItem: () => { throw new Error("denied"); }, setItem: () => { throw new Error("full"); } };
    expect(loadSavedView(broken)).toBeNull();
    expect(() => saveView({ lng: 0, lat: 40, zoom: 6 }, broken)).not.toThrow();
  });
});
