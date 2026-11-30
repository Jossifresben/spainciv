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

/** Place names sit on small light chips, readable over any fill colour (a halo alone is not, over dark blues). */
export const PILL = "label-pill";

/** Stretchable rounded chip for `icon-text-fit`; drawn at 2x. */
export function pillImage(): { data: ImageData; options: { pixelRatio: number; stretchX: [number, number][]; stretchY: [number, number][]; content: [number, number, number, number] } } {
  const size = 32;
  const c = document.createElement("canvas");
  c.width = c.height = size;
  const ctx = c.getContext("2d")!;
  ctx.beginPath();
  ctx.roundRect(2, 2, size - 4, size - 4, 9);
  ctx.fillStyle = "rgba(252,252,251,0.94)";
  ctx.fill();
  ctx.lineWidth = 2;
  ctx.strokeStyle = "rgba(11,11,11,0.16)";
  ctx.stroke();
  return {
    data: ctx.getImageData(0, 0, size, size),
    options: { pixelRatio: 2, stretchX: [[12, 20]], stretchY: [[12, 20]], content: [8, 7, 24, 25] },
  };
}

const label = (id: string, classes: string[], minzoom: number, size: [number, number, number, number], font = "Noto Sans Regular") => ({
  id,
  type: "symbol" as const,
  source: "omt",
  "source-layer": "place",
  minzoom,
  filter: ["match", ["get", "class"], classes, true, false],
  layout: {
    "text-field": ["get", "name"],
    "text-font": [font],
    "text-size": ["interpolate", ["linear"], ["zoom"], size[0], size[1], size[2], size[3]],
    "symbol-sort-key": ["coalesce", ["get", "rank"], 99],
    "text-padding": 3,
    "icon-image": PILL,
    "icon-text-fit": "both",
    "icon-text-fit-padding": [1, 5, 1, 5],
  },
  paint: { "text-color": "#0b0b0b" },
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
      label(FIRST_LABEL_LAYER, ["city"], 4.5, [5, 11, 10, 14], "Noto Sans Bold"),
      label("labels-town", ["town"], 8.6, [9, 11, 12, 13]),
      label("labels-village", ["village"], 10.5, [10.5, 10.5, 12, 12]),
    ] as StyleSpecification["layers"],
  };
}

export const LABEL_LAYERS = [FIRST_LABEL_LAYER, "labels-town", "labels-village"];
