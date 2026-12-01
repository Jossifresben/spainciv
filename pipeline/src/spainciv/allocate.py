"""Allocate census sections and municipalities to hexes.

Sections are intersected with a hex grid in the frame's equal-area projection.
Each section-hex piece gets the section's area share. A hex is kept when at least
15% of it is land or at least 50 people are allocated to it. On top of that, every
section keeps the hex holding most of its area, so islets and small exclaves are
never lost. Shares are renormalised over kept hexes, so every section sums to 1.
That makes the allocation conserve totals exactly.
"""

from __future__ import annotations

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

from .hexgrid import FRAMES, HEX_R, hex_id, hex_polygon, hexes_covering

HEX_AREA_KM2 = 3 * np.sqrt(3) / 2 * (HEX_R / 1000.0) ** 2


def candidate_hexes(bounds, frame: str, R: float = HEX_R) -> gpd.GeoDataFrame:
    cells = hexes_covering(bounds, R)
    return gpd.GeoDataFrame(
        {"hex": [hex_id(frame, q, r) for q, r in cells], "frame": frame},
        geometry=[hex_polygon(q, r, R) for q, r in cells],
        crs=FRAMES[frame].crs,
    )


def section_hex_shares(
    sections: gpd.GeoDataFrame,
    sec_pop: pd.Series,
    frame: str,
    R: float = HEX_R,
    *,
    min_land_share: float = 0.15,
    min_pop: float = 50.0,
    cells: gpd.GeoDataFrame | None = None,
) -> tuple[pd.DataFrame, gpd.GeoDataFrame]:
    """Return (pieces[sec, hex, share, km2], hexes[hex, frame, land_km2, geometry]).

    `sections` must be in the frame's projected CRS with a 'sec' column. `cells`
    replaces the full hex grid with given cells (e.g. hexagons clipped to a city
    region); the land-share rule and the land cap then use each cell's own area.
    """
    hexes = candidate_hexes(sections.total_bounds, frame, R) if cells is None else cells.reset_index(drop=True)
    cell_area = pd.Series(hexes.geometry.area.values / 1e6, index=hexes.hex.values)
    i_sec, i_hex = hexes.sindex.query(sections.geometry.values, predicate="intersects")
    km2 = shapely.area(shapely.intersection(sections.geometry.values[i_sec], hexes.geometry.values[i_hex])) / 1e6
    pieces = pd.DataFrame({"sec": sections["sec"].values[i_sec], "hex": hexes["hex"].values[i_hex], "km2": km2})
    pieces = pieces[pieces.km2 > 0].reset_index(drop=True)

    pieces["share"] = pieces.km2 / pieces.groupby("sec").km2.transform("sum")
    land = pieces.groupby("hex").km2.sum()
    pop = pieces.sec.map(sec_pop).fillna(0.0).clip(lower=0.0)
    hex_pop = (pop * pieces.share).groupby(pieces.hex).sum()
    keep = set(land.index[(land / cell_area.reindex(land.index) >= min_land_share) | (hex_pop.reindex(land.index) >= min_pop)])

    has_kept = pieces.hex.isin(keep).groupby(pieces.sec).any()
    orphans = has_kept.index[~has_kept]
    if len(orphans):
        best = pieces[pieces.sec.isin(orphans)].sort_values("km2").groupby("sec").tail(1)
        keep |= set(best.hex)

    pieces = pieces[pieces.hex.isin(keep)].copy()
    pieces["share"] = pieces.km2 / pieces.groupby("sec").km2.transform("sum")
    out = hexes[hexes.hex.isin(keep)].copy()
    # light simplification can make neighbouring sections overlap by a hair; land never exceeds the hex
    out["land_km2"] = np.minimum(out.hex.map(land), out.hex.map(cell_area))
    return pieces[["sec", "hex", "share", "km2"]].reset_index(drop=True), out.reset_index(drop=True)


def fixed_cell_shares(sections: gpd.GeoDataFrame, cells: gpd.GeoDataFrame) -> pd.DataFrame:
    """Area shares of sections over cells that already exist: DataFrame[sec, hex, share, km2].

    For a second section map placed on a grid the first one decided. No cell is added
    or dropped: shares sum to 1 over the cells a section touches, and a section that
    touches none is absent.
    """
    i_sec, i_cell = cells.sindex.query(sections.geometry.values, predicate="intersects")
    km2 = shapely.area(shapely.intersection(sections.geometry.values[i_sec], cells.geometry.values[i_cell])) / 1e6
    pieces = pd.DataFrame({"sec": sections["sec"].values[i_sec], "hex": cells["hex"].values[i_cell], "km2": km2})
    pieces = pieces[pieces.km2 > 0].copy()
    pieces["share"] = pieces.km2 / pieces.groupby("sec").km2.transform("sum")
    return pieces[["sec", "hex", "share", "km2"]].reset_index(drop=True)


def municipal_weights(pieces: pd.DataFrame, sec_pop: pd.Series, sec_mun: pd.Series) -> pd.DataFrame:
    """Share of each municipality's population in each hex: DataFrame[mun, hex, w].

    Weighted by section population; a municipality with no section population
    falls back to land area. Weights sum to 1 per municipality.
    """
    df = pieces.copy()
    df["mun"] = df.sec.map(sec_mun)
    df["pw"] = df.sec.map(sec_pop).fillna(0.0).clip(lower=0.0) * df.share
    g = df.groupby(["mun", "hex"], as_index=False)[["pw", "km2"]].sum()
    tot = g.groupby("mun")[["pw", "km2"]].transform("sum")
    g["w"] = np.where(tot.pw > 0, g.pw / tot.pw.where(tot.pw > 0, 1.0), g.km2 / tot.km2)
    return g[["mun", "hex", "w"]]


def aggregate(terms: pd.DataFrame, weights: pd.DataFrame) -> pd.DataFrame:
    """Spread additive terms[unit, lens, num, den] with weights[unit, hex, w] -> [hex, lens, num, den]."""
    m = terms[["unit", "lens", "num", "den"]].merge(weights[["unit", "hex", "w"]], on="unit")
    m["num"] = m.num * m.w
    m["den"] = m.den * m.w
    return m.groupby(["hex", "lens"], as_index=False)[["num", "den"]].sum()
