import type { Value } from "./context";
import type { Kind, Props } from "./types";

/** One lens group's values for one layer: data/v/{group}-{kind}.json, in the order of the layer's features. */
export interface ValuesFile {
  n: number;
  values: Record<string, Value[]>;
}

/** Copy a group's values into the features' properties, by position. */
export function mergeValues(features: { properties: Props }[], file: ValuesFile): void {
  if (file.n !== features.length) throw new Error(`values for ${file.n} features, layer has ${features.length}`);
  for (const [col, vals] of Object.entries(file.values)) {
    for (let i = 0; i < features.length; i++) features[i].properties[col] = vals[i];
  }
}

/**
 * Loads lens values one group at a time, the first time a layer needs them (each file once).
 * `onMerged` runs after a group's values are in the features, to refresh what reads them.
 */
export class GroupLoader {
  private done = new Map<string, Promise<void>>();

  constructor(
    private fetchJson: (path: string) => Promise<ValuesFile>,
    private onMerged: (kind: Kind, group: string) => void,
  ) {}

  ensure(kind: Kind, group: string, features: { properties: Props }[]): Promise<void> {
    const key = `${group}-${kind}`;
    let p = this.done.get(key);
    if (!p) {
      p = this.fetchJson(`data/v/${key}.json`).then((file) => {
        mergeValues(features, file);
        this.onMerged(kind, group);
      });
      p.catch(() => this.done.delete(key)); // a failed load may be retried
      this.done.set(key, p);
    }
    return p;
  }

  has(kind: Kind, group: string): boolean {
    return this.done.has(`${group}-${kind}`);
  }
}
