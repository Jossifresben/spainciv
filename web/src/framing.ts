/** Where whole regions sit on screen. Pure, so it can be tested without a map. */

const PANEL_RIGHT = 400; // the panel's right edge on desktop (16 px inset + 384 px wide)
const GAP = 16;

/**
 * Framing for whole regions (the first view, and the Mainland / Canary Islands / Ceuta & Melilla chips):
 * centred in the window, shrunk only as much as needed to keep clear of the panel, and never below
 * 65% of the size it would have beside the panel (on narrow screens it then sits as central as it can).
 */
export function homePadding(vw: number, _vh: number, mobile: boolean): { top: number; bottom: number; left: number; right: number } {
  if (mobile) return { top: 64, bottom: 164, left: 12, right: 12 }; // one-row top bar; collapsed sheet + colour bar (vh kept for callers)
  const beside = vw - (PANEL_RIGHT + GAP) - 48;
  const centred = vw - 2 * (PANEL_RIGHT + GAP);
  const width = Math.min(beside, Math.max(centred, 0.65 * beside));
  const left = Math.max((vw - width) / 2, PANEL_RIGHT + GAP);
  return { top: 76, bottom: 64, left: Math.round(left), right: Math.max(0, Math.round(vw - left - width)) };
}
