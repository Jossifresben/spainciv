import { scaleT } from "./scale";
import type { Kind, Lens, Props } from "./types";

/** Lens groups in display order: the selector's optgroups and the profile's headings. */
export const GROUP_ORDER: readonly Lens["group"][] = ["people", "economy", "work", "households", "housing", "vote26", "vote23", "swing", "land"];

export function groupLenses(lenses: Lens[]): { group: Lens["group"]; lenses: Lens[] }[] {
  return GROUP_ORDER.map((group) => ({ group, lenses: lenses.filter((l) => l.group === group) })).filter((g) => g.lenses.length);
}

export interface ProfileRow {
  lens: Lens;
  /** a number, or a party id for the winner lenses */
  value: number | string | null;
  /** the place's position on the lens scale, 0..1 (null for Spain or no data) */
  dot: number | null;
  /** Spain's position on the same scale */
  tick: number | null;
  /** the place's value for this lens has not loaded yet (its group arrives later) */
  pending: boolean;
}

/** One row per lens for a place (props) or for Spain (props = null), on that layer's colour domain. */
export function profileRows(lenses: Lens[], props: Props | null, kind: Kind): ProfileRow[] {
  return lenses.map((lens) => {
    const domain = lens.domain[kind];
    const raw = props ? props[lens.id] : lens.national;
    const value = typeof raw === "string" ? raw : typeof raw === "number" && Number.isFinite(raw) ? raw : null;
    return {
      lens,
      value,
      dot: props ? scaleT(value, lens, domain) : null,
      tick: scaleT(lens.national, lens, domain),
      pending: props !== null && !(lens.id in props),
    };
  });
}
