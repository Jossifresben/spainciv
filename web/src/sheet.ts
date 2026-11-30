/**
 * The phone bottom sheet: three heights, so the map keeps most of the screen.
 *
 *   peek: a slim bar with the place's name and value (the map takes ~80% of the screen)
 *   half: the headline, extremes and the start of the profile
 *   full: everything
 *
 * Drag the grip (handle or bar) to any height and it snaps to the nearest state;
 * a tap steps peek → half → full → peek. The state lives on <body data-sheet>,
 * so CSS can place the legend and map controls around it.
 */

export type SheetState = "peek" | "half" | "full";

/** Height of the collapsed bar, without the phone's bottom safe area. */
export const PEEK_PX = 92;
const ORDER: SheetState[] = ["peek", "half", "full"];

export function sheetHeights(vh: number): Record<SheetState, number> {
  return { peek: PEEK_PX, half: Math.round(vh * 0.5), full: Math.round(vh * 0.88) };
}

/** The state whose height is closest to h (on a screen vh tall). */
export function nearestState(h: number, vh: number): SheetState {
  const heights = sheetHeights(vh);
  return ORDER.reduce((best, s) => (Math.abs(heights[s] - h) < Math.abs(heights[best] - h) ? s : best), "peek" as SheetState);
}

/** What a tap on the grip does. */
export function nextState(s: SheetState): SheetState {
  return ORDER[(ORDER.indexOf(s) + 1) % ORDER.length];
}

export interface Sheet {
  get(): SheetState;
  set(s: SheetState): void;
}

const TAP_PX = 6;

export function setupSheet(panel: HTMLElement, grips: HTMLElement[], onChange: (s: SheetState) => void = () => {}): Sheet {
  let state: SheetState = "peek";
  const set = (s: SheetState) => {
    state = s;
    document.body.dataset.sheet = s;
    panel.style.height = "";
    onChange(s);
  };
  for (const grip of grips) {
    let start: { y: number; h: number; id: number } | null = null;
    let moved = 0;
    let target = 0; // where the finger has dragged the sheet to
    grip.addEventListener("pointerdown", (e) => {
      if ((e.target as HTMLElement).closest("button:not(.sheet-handle), a, input")) return; // its own controls
      panel.classList.add("dragging"); // no height animation while the finger moves
      start = { y: e.clientY, h: panel.getBoundingClientRect().height, id: e.pointerId };
      target = start.h;
      moved = 0;
      try { grip.setPointerCapture(e.pointerId); } catch { /* synthetic or already-released pointer */ }
    });
    grip.addEventListener("pointermove", (e) => {
      if (!start || e.pointerId !== start.id) return;
      moved = Math.max(moved, Math.abs(e.clientY - start.y));
      target = Math.min(innerHeight * 0.92, Math.max(PEEK_PX, start.h - (e.clientY - start.y)));
      panel.style.height = `${target}px`;
    });
    const end = (e: PointerEvent) => {
      if (!start || e.pointerId !== start.id) return;
      panel.classList.remove("dragging");
      start = null;
      set(moved < TAP_PX ? nextState(state) : nearestState(target, innerHeight));
    };
    grip.addEventListener("pointerup", end);
    grip.addEventListener("pointercancel", end);
  }
  set("peek");
  return { get: () => state, set };
}
