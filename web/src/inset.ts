import { Map as MLMap, type ExpressionSpecification } from "maplibre-gl";
import { CANARIAS } from "./map";
import { fillColorExpression } from "./scale";
import type { Lens } from "./types";

type FC = { type: "FeatureCollection"; features: { properties: Record<string, unknown> }[] };

/** Non-interactive locator for the Canary Islands, coloured with the active lens. */
export class CanaryInset {
  private map: MLMap;
  private ready: Promise<void>;
  private canary: FC;

  constructor(container: HTMLElement, hexes: FC, onClick: () => void) {
    const canary = { ...hexes, features: hexes.features.filter((f) => f.properties.f === "C") };
    this.canary = canary;
    this.map = new MLMap({
      container,
      style: { version: 8, sources: {}, layers: [{ id: "bg", type: "background", paint: { "background-color": "#dcdfe0" } }] },
      bounds: CANARIAS,
      fitBoundsOptions: { padding: 6 },
      interactive: false,
      attributionControl: false,
    });
    this.ready = new Promise((resolve) =>
      this.map.once("load", () => {
        this.map.addSource("c", { type: "geojson", data: canary as never });
        this.map.addLayer({ id: "c-fill", type: "fill", source: "c", paint: { "fill-color": "#e1e0d9" } });
        this.map.addLayer({ id: "c-gap", type: "line", source: "c", paint: { "line-color": "#fcfcfb", "line-width": 0.5 } });
        // A non-interactive map never re-renders on its own after a source is added on load;
        // resize() forces the update (MapLibre 6).
        this.map.resize();
        resolve();
      }),
    );
    container.addEventListener("click", onClick);
  }

  /** The hexagons' properties changed (a lens group loaded): redraw from them. */
  async refresh(): Promise<void> {
    await this.ready;
    (this.map.getSource("c") as unknown as { setData: (d: unknown) => void }).setData(this.canary);
  }

  async setLens(lens: Lens): Promise<void> {
    await this.ready;
    this.map.setPaintProperty("c-fill", "fill-color", fillColorExpression(lens, lens.domain.hex) as ExpressionSpecification);
  }
}
