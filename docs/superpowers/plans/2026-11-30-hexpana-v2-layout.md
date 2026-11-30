# Hexpaña v2, step 1: place-first layout. Implementation plan

> **For agentic workers:** implemented natively in the session (superpowers:executing-plans). Steps use checkbox (`- [ ]`) syntax.

**Goal:** a place's headline value is visible without scrolling. The lens selector scales. The legend lives on the map and marks the selected place.

**Architecture:** static Vite + TypeScript + MapLibre app; no framework. Pure logic goes in small modules with Vitest tests. Renderers write `innerHTML` and attach listeners. `main.ts` owns state and wiring.

**Spec:** `docs/superpowers/specs/2026-11-30-hexpana-v2-design.md` (section "Step 1").

## Global constraints

- ES/EN for every visible string. `tests/i18n.test.ts` fails on key drift.
- Missing values read "no data" and hatch. Never 0.
- No new runtime dependencies.
- Laptop target: headline visible at 1280×720 with a place selected. Phone target: 390×844.

## Review focus

1. A long name (e.g. "Santa María de la Alameda") with the × must not overlap; the title wraps.
2. Selecting a place whose current-lens value is null: hero "no data" with hatched swatch, no rank, and no marker in the legend.
3. Switching lens with a place selected: the hero, legend marker, emphasised profile row and URL all update.
4. Selecting a hexagon before municipalities have loaded: the headline renders from hex props. The profile needs no municipal data.
5. Narrow desktop (761–1100 px): the legend card and inset must not cover the panel or each other.

---

### Task 1: `profile.ts` pure helpers

**Files:** create `web/src/profile.ts`, `web/tests/profile.test.ts`

**Interfaces (produces):**
- `GROUP_ORDER: readonly Lens["group"][]` = `["people", "economy", "households"]`; later steps append `"land"` and `"work"`.
- `groupLenses(lenses: Lens[]): { group: Lens["group"]; lenses: Lens[] }[]` in `GROUP_ORDER`, with lens order preserved and empty groups dropped.
- `profileRows(lenses: Lens[], props: Props | null, kind: "hex" | "mun"): ProfileRow[]` with `ProfileRow = { lens: Lens; value: number | null; dot: number | null; tick: number | null }`.
  - When `props` is null (Spain view), `value = lens.national` and `dot = null`.
  - `tick = scaleT(lens.national, lens, lens.domain[kind])`, and `dot = scaleT(value, …)`.

- [ ] Write tests:
  - grouping order and dropping empty groups;
  - place rows: dot and tick in [0, 1], and null value gives a null dot;
  - Spain rows: the value equals national and the dot is null.
- [ ] Run `npm test` and confirm it fails. Implement. Run again and confirm it passes.

### Task 2: lens selector

**Files:** modify `web/src/panel.ts` (replace `renderLensPicker`, delete `renderLensInfo`) and `web/index.html` (remove `#lenses`, `#lens-info`; add `<select id="lens-select">` inside a `.lens-bar` in the map chrome).

- `renderLensSelect(el: HTMLSelectElement, ctx, active, lang, onPick)`: one `<optgroup label=group>` per `groupLenses` entry, with `aria-label` = `t("lens.select")`, and `change` calling `onPick`.

### Task 3: legend card with place marker

**Files:** modify `web/src/legend.ts` and `web/index.html` (move `#legend` out of the panel into a `.legend-card` on the map).

- `LegendArgs` gains `place: { name: string; value: number | null } | null`.
- Header: the lens name (bold); `INE · {year}` muted; then the description.
- The place marker is a solid line from the top of the histogram to the baseline. Its label sits above the bars, anchored like the Spain label.
- The SVG viewBox grows on top to fit the label.

### Task 4: headline and profile

**Files:** modify `web/src/card.ts`.

- `renderCard(el, ctx, sel, lens, lang, h)` renders:
  - the **Spain headline** when `sel` is null;
  - otherwise the place headline (as v1, minus the "all indicators" table);
  - then the **profile** from `profileRows`, under group headings, with strips `<span class="strip"><i class="tick" style="left:x%"></i><i class="dot" style="left:x%;background:color"></i></span>`;
  - then the notes and sources.
- `main.ts` renders the ranking only when `sel` is null. The ranking element moves between the headline and the profile, so `#card` splits into `#headline`, `#ranking` and `#profile`.
- New i18n keys:
  - `lens.select`;
  - `spain.title`, `spain.hint`;
  - `profile.title`, `profile.place`, `profile.spain`.

### Task 5: styles and phone layout

**Files:** modify `web/src/styles.css`, `web/src/main.ts` (`padding()`).

- Desktop:
  - `.lens-bar` at `top:16px; left:416px`;
  - `.legend-card` at `left:416px; bottom:24px; width:320px`;
  - `.inset` at `bottom: calc(24px + legend height + 10px)`, done as a flex column wrapper `.map-left` holding the inset and the legend.
- Padding: top 76, bottom 48, and left = 424 + 0 (Portugal sits under the column).
- Phone:
  - the selector and the toggle share the top bar;
  - the legend strip sits at `bottom: 40vh` with the description hidden;
  - the sheet is 40vh collapsed and 86vh expanded.

### Task 6: verify and commit

- [ ] `npm test`, `npx tsc --noEmit` and `npm run build` are all green.
- [ ] Browser at 1280×720:
  - search Guadalajara; the hero is visible without scrolling;
  - the legend shows the Guadalajara marker;
  - switching lens updates everything;
  - closing returns to Spain plus the extremes.
- [ ] Browser at 390×844: the same flow.
- [ ] README "What you can do" and About tech note updated in ES and EN.
- [ ] `git commit` (local only).
