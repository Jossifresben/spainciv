"""City cells: small hexagons clipped to the union of split big hexagons, and mixed allocation."""

import geopandas as gpd
import pandas as pd
import pytest
import shapely
from shapely.geometry import box

from spainciv.allocate import aggregate, section_hex_shares
from spainciv.cities import CITY_DIV, city_cells, mixed_pieces
from spainciv.hexgrid import FRAMES, HEX_R, hex_id, hex_polygon

CRS = FRAMES["P"].crs
R_FINE = HEX_R / CITY_DIV
FINE_AREA = 3 * 3**0.5 / 2 * R_FINE**2


def parents(*cells):
    return gpd.GeoDataFrame({"hex": [hex_id("P", q, r) for q, r in cells]},
                            geometry=[hex_polygon(q, r, HEX_R) for q, r in cells], crs=CRS)


def test_cells_tile_the_region_without_seams():
    p = parents((0, 0), (1, 0))  # two neighbours sharing an edge
    c = city_cells(p, "P")
    region = shapely.union_all(p.geometry.values)
    assert c.hex.is_unique
    assert c.geometry.area.sum() == pytest.approx(region.area, rel=1e-9)
    assert c.geometry.union_all().area == pytest.approx(c.geometry.area.sum(), rel=1e-9)  # no overlaps
    # cells crossing the shared edge stay whole: no seam inside the region
    shared = p.geometry.iloc[0].intersection(p.geometry.iloc[1])
    crossing = c[c.geometry.crosses(shared) | c.geometry.intersects(shared.interpolate(0.5, normalized=True))]
    assert len(crossing) and (crossing.geometry.area >= FINE_AREA * (1 - 1e-9)).all()
    assert c.hex.str.match(r"^Pc-?\d+_-?\d+$").all()


def test_mixed_pieces_conserve_each_section():
    secs = gpd.GeoDataFrame({"sec": ["IN", "EDGE", "OUT"], "mun": ["m1", "m1", "m2"]},
                            geometry=[box(-2000, -2000, 2000, 2000), box(4000, -1000, 9000, 1000), box(20000, 0, 24000, 4000)],
                            crs=CRS)
    pop = pd.Series({"IN": 4000.0, "EDGE": 500.0, "OUT": 300.0})
    coarse, hexes = section_hex_shares(secs, pop, "P")
    split = {hex_id("P", 0, 0)}
    p = gpd.GeoDataFrame({"hex": list(split)}, geometry=[hex_polygon(0, 0, HEX_R)], crs=CRS)
    region = shapely.union_all(p.geometry.values)
    fine, _ = section_hex_shares(secs[secs.intersects(region)], pop, "P", cells=city_cells(p, "P"))
    mixed = mixed_pieces(coarse, fine, split)
    assert mixed.groupby("sec").share.sum().round(12).eq(1.0).all()
    assert not mixed.hex.isin(split).any()
    # what the split hexagon held is now held by its cells
    terms = pd.DataFrame({"unit": ["IN", "EDGE", "OUT"], "lens": "x", "num": [4000.0, 500.0, 300.0], "den": 1.0})
    before = aggregate(terms, coarse.rename(columns={"sec": "unit", "share": "w"}))
    after = aggregate(terms, mixed.rename(columns={"sec": "unit", "share": "w"}))
    held = before[before.hex.isin(split)].num.sum()
    in_cells = after[after.hex.str.contains("c")].num.sum()
    assert in_cells == pytest.approx(held, rel=1e-9)
