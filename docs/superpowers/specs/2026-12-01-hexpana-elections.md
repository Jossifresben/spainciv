# Hexpaña: general elections 2023 and 2026, winner map and change

Date: 2026-12-01. Asked for by Jossi: "build it now from the provisional count", a map coloured by who won each place, both 2023 and 2026, and "something to show how it changed". The calls marked **for sign-off** are judgment calls made by the model. Each one changes what the map shows, so it needs Jossi's review.

## Sources

| What | Where | Level | How it was obtained |
|---|---|---|---|
| 2026 provisional count | Interior Ministry, provisional results report `es-ES.pdf` (1,898 pages, generated 30 Nov 2026 04:23) | municipality; district in 7 cities | Downloaded by Jossi in a browser. The results site and its data service block scripted access (CloudFront 403), so the pipeline does not scrape it. |
| 2023 final results | Interior Ministry, `02202307_MESA.zip` | polling station → census section | Downloaded by Jossi in a browser (Infoelectoral blocks scripted downloads). |
| 2023 section map | INE `seccionado_2023.zip` | section | Scripted, like the other INE files. |

No public source has the 2026 count per polling station yet. That file goes only to accredited media; the Ministry publishes it on Infoelectoral after the final count.

## How every figure is checked (deterministic, no model numbers)

- **Each municipality:** lists + blank + invalid = voters. All 8,223 entries pass.
- **Each province:** the municipalities add up to the province page, list by list, plus voters, blank and invalid. All 52 pass.
- **Spain:** with the list grouping below, the municipalities reproduce all 48 national lines on the report's Spain page exactly. Voters total 28,593,848.
- **Tests on the built data** check the national 2026 shares against the report: PP + UPN-PP 32.951%, PSOE 28.875%, Vox 16.102%, FA 5.072%, turnout 79.521%.
- **2023 national shares** from the polling stations are within 0.05 points of the official result. The gap is the votes from abroad, which the files leave out.

## Decisions

1. **List grouping** follows the Ministry: PSC, PSdeG, PSE-EE, PSIB and PSN count as PSOE; Comuns, Fronte Ampla, CHA-IU-MS, Fronte Zabala and Aramés count as FA. Two labels were assigned by arithmetic, because they are the only way the national lines add up: "ARAMÉS-EU-MS" (Asturias, 76,139 votes) → FA, and "PAZ,CASA Y TRABAJO" (220) → PODEMOS.
2. **UPN-PP counts with the PP in 2026.** The Ministry lists it separately; ElectoralLab and the press show it with the PP. In the change lenses, 2023's UPN is added to the PP, as ElectoralLab does. Consequence: in Navarra the change map says "no change" where the 2023 winner map shows PSOE, because PP and UPN were separate lists in 2023. **For sign-off.**
3. **City districts:** a city gets 2026 results by district only if every one of its districts pairs one-to-one by name with our census districts (strongest match first; shared words, or character similarity of 0.8 or more for spellings like Rekalde/Errekalde), and every pair's electorate is within −20% and +25% of 2023's. Result: Madrid 21, Barcelona 10, Sevilla 11, Bilbao 8. Málaga, València and Zaragoza stay at municipality level. Madrid's widest change is Vicálvaro, +17% (new housing in El Cañaveral). **For sign-off:** the band.
4. **Name matching to INE codes:** by spelling within the province. The fallbacks are logged on every build:
   - by spelling (accents, Ñ/N, articles): Ràfol de Salem, Porto do Son, Campo Lameiro, A Cañiza;
   - by explicit alias: Palamós ("Palamós i Sant Joan"), Goñi, Noáin (Valle de Elorz), Aldehuela de Jerte, Higuera de Albalat, Cangas ("Cangas de Morrazo").
5. **Shares** are of valid votes (lists plus blank), as the Ministry computes them. Every party's share uses every place's valid votes in its denominator, including places where it got no votes.
6. **The change is computed at the 2026 grain only.** 2023 is first summed into the same municipalities and districts, then spread with the same weights, so a difference never mixes section detail with municipal averages.
7. **Winner colour** = the party with most votes. The shade goes from 35% of the colour (margin 0) to full colour (20 or more points ahead). Ties are dark grey; unchanged places in "flips" are light grey.
8. **Palette:** conventional party hues, adjusted so that every pair of parties that border each other more than ten times on the municipal map passes the dataviz validator for colour-blind and normal vision. That pairing was counted from the data. Rarer pairs (Junts–PP, Bildu–Sumar, ERC–Vox: 8 borders each) rely on the names in the tooltip and legend, and on legend hover highlighting. **For sign-off:** the colours.
9. **Lenses:** 17 new ones, 39 in total. 2026: winner, turnout, PP, PSOE, Vox, FA. 2023: winner, turnout, PP, PSOE, Vox, Sumar. Change: flips, turnout, PP, PSOE, Vox. Sumar and FA are not compared, because they are different lists.

## Costs and follow-ups

- **Download size:** a full visit grows from 4.4 MB to 5.4 MB compressed. At 39 lenses, loading each group's data only when it is selected is the next structural step.
- **When the Ministry publishes the 2026 polling-station file,** read it like 2023's. That gives section detail in every city, including Málaga, València and Zaragoza.
- **Official final 2026 results** replace the provisional count when they are proclaimed.
