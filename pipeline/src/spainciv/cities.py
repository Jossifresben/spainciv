"""City cells: small hexagons inside the big hexagons where most people live.

Every big hexagon with at least CITY_MIN_POP residents is split into hexagons
CITY_DIV times smaller (1.25 km corner to corner, ~1 km2) on the same frame and
lattice construction. Cells are clipped to the union of the split hexagons, so
a city region is one seamless honeycomb with partial cells only on its outer
edge. Census sections are allocated to the cells exactly like to big hexagons,
then scaled by the share each section had inside the split hexagons, so the
cells of a region add up to its big hexagons.
"""

from __future__ import annotations

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

from .hexgrid import FRAMES, HEX_R, hex_polygon, hexes_covering

CITY_MIN_POP = 100_000
CITY_DIV = 10
CITY_R = HEX_R / CITY_DIV  # 625 m circumradius


def city_id(frame: str, q: int, r: int) -> str:
    return f"{frame}c{q}_{r}"


def city_cells(parents: gpd.GeoDataFrame, frame: str, R: float = CITY_R) -> gpd.GeoDataFrame:
    """Small hexagons clipped to the union of `parents` (projected, frame CRS): [hex, frame, geometry]."""
    region = shapely.union_all(parents.geometry.values)
    cand = sorted({qr for b in parents.geometry.bounds.itertuples(index=False) for qr in hexes_covering(tuple(b), R)})
    polys = np.array([hex_polygon(q, r, R) for q, r in cand], dtype=object)
    clipped = shapely.intersection(polys, region)
    keep = shapely.area(clipped) > 1.0  # m2: drops empty results and numerical slivers
    ids = [city_id(frame, q, r) for (q, r), k in zip(cand, keep) if k]
    return gpd.GeoDataFrame({"hex": ids, "frame": frame}, geometry=list(clipped[keep]), crs=FRAMES[frame].crs)


def mixed_pieces(coarse: pd.DataFrame, fine: pd.DataFrame, split: set[str]) -> pd.DataFrame:
    """Coarse pieces outside `split`, plus fine pieces carrying each section's share mass inside it.

    coarse/fine: [sec, hex, share, km2]; fine shares sum to 1 per section over its cells.
    Every section still sums to 1, so totals are conserved.
    """
    inside = coarse.hex.isin(split)
    mass = coarse[inside].groupby("sec").share.sum()
    f = fine[fine.sec.isin(mass.index)].copy()
    f["share"] = f.share * f.sec.map(mass)
    # a section touching the region by a hair may get no cell: it keeps its big-hexagon pieces
    stray = inside & ~coarse.sec.isin(set(f.sec))
    return pd.concat([coarse[~inside | stray], f], ignore_index=True)
