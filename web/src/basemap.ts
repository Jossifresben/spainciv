import type { ExpressionSpecification, StyleSpecification } from "maplibre-gl";
import type { Lang } from "./types";

/** Our data layers are inserted below this one, so place names stay on top. */
export const FIRST_LABEL_LAYER = "labels-city";

const OMT_ATTRIBUTION =
  '<a href="https://openfreemap.org" target="_blank" rel="noopener">OpenFreeMap</a> ' +
  '© <a href="https://www.openmaptiles.org/" target="_blank" rel="noopener">OpenMapTiles</a> ' +
  '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>';

export const labelField = (lang: Lang): ExpressionSpecification =>
  lang === "en" ? ["coalesce", ["get", "name:en"], ["get", "name"]] : ["get", "name"];

const label = (id: string, classes: string[], minzoom: number, size: [number, number, number, number]) => ({
  id,
  type: "symbol" as const,
  source: "omt",
  "source-layer": "place",
  minzoom,
  filter: ["match", ["get", "class"], classes, true, false],
  layout: {
    "text-field": ["get", "name"],
    "text-font": ["Noto Sans Regular"],
    "text-size": ["interpolate", ["linear"], ["zoom"], size[0], size[1], size[2], size[3]],
    "symbol-sort-key": ["coalesce", ["get", "rank"], 99],
    "text-padding": 4,
  },
  paint: { "text-color": "#0b0b0b", "text-halo-color": "rgba(252,252,251,0.92)", "text-halo-width": 1.6 },
});

/** A quiet, neutral basemap: water and land in greys so the data blues own the colour. */
export function baseStyle(): StyleSpecification {
  return {
    version: 8,
    glyphs: "https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf",
    sources: { omt: { type: "vector", url: "https://tiles.openfreemap.org/planet", attribution: OMT_ATTRIBUTION } },
    layers: [
      { id: "land", type: "background", paint: { "background-color": "#f3f2ee" } },
      { id: "water", type: "fill", source: "omt", "source-layer": "water", paint: { "fill-color": "#dcdfe0" } },
      {
        id: "countries", type: "line", source: "omt", "source-layer": "boundary",
        filter: ["all", ["==", ["get", "admin_level"], 2], ["!=", ["get", "maritime"], 1]],
        paint: { "line-color": "#a9a79f", "line-width": 0.8 },
      },
      label(FIRST_LABEL_LAYER, ["city"], 4.5, [5, 11, 10, 15]),
      label("labels-town", ["town"], 8.6, [9, 11, 12, 13]),
      label("labels-village", ["village"], 10.5, [10.5, 10.5, 12, 12]),
    ] as StyleSpecification["layers"],
  };
}

export const LABEL_LAYERS = [FIRST_LABEL_LAYER, "labels-town", "labels-village"];
