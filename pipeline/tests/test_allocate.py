"""Allocation on synthetic squares (metres, frame P). Hex circumradius R = 6250 m."""

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import box

from spainciv.allocate import aggregate, municipal_weights, section_hex_shares
from spainciv.hexgrid import FRAMES, HEX_R

CRS = FRAMES["P"].crs
KM = 1000.0


def sections(rows):
    """rows: (sec, mun, minx_km, miny_km, maxx_km, maxy_km)."""
    return gpd.GeoDataFrame(
        {"sec": [r[0] for r in rows], "mun": [r[1] for r in rows]},
        geometry=[box(r[2] * KM, r[3] * KM, r[4] * KM, r[5] * KM) for r in rows],
        crs=CRS,
    )


def test_section_shares_sum_to_one():
    s = sections([("A", "m1", 0, 0, 10, 10), ("B", "m1", 10, 0, 20, 10), ("C", "m2", 20, 0, 30, 10)])
    pop = pd.Series({"A": 100.0, "B": 100.0, "C": 100.0})
    pieces, hexes = section_hex_shares(s, pop, "P")
    sums = pieces.groupby("sec").share.sum()
    assert sums.round(12).eq(1.0).all()
    assert set(pieces.hex) <= set(hexes.hex)
    assert hexes.hex.is_unique


def test_islet_section_keeps_a_hex():
    s = sections([("MAIN", "m1", 0, 0, 30, 30), ("ISLET", "m2", 200, 200, 200.2, 200.2)])  # 0.04 km2, 3 people
    pop = pd.Series({"MAIN": 5000.0, "ISLET": 3.0})
    pieces, hexes = section_hex_shares(s, pop, "P")
    islet = pieces[pieces.sec == "ISLET"]
    assert len(islet) >= 1
    assert islet.share.sum() == pytest.approx(1.0)
    assert set(islet.hex) <= set(hexes.hex)


def test_sliver_hex_without_people_dropped():
    s = sections([("BIG", "m1", 0, 0, 40, 40)])
    pop = pd.Series({"BIG": 160.0})  # 0.1 people per km2: edge slivers hold < 50 people
    pieces, hexes = section_hex_shares(s, pop, "P")
    hex_area_km2 = 3 * 3**0.5 / 2 * (HEX_R / KM) ** 2
    land_share = hexes.set_index("hex").land_km2 / hex_area_km2
    assert (land_share >= 0.15).all()  # nobody lives in the slivers, so none were kept
    touched = section_hex_shares(s, pop, "P", min_land_share=0.0)[1]
    assert len(touched) > len(hexes)  # some touched hexes were dropped


def test_dense_coastal_sliver_is_kept():
    # a thin, dense strip: little land per hex but many people
    s = sections([("STRIP", "m1", 0, 0, 30, 0.5)])
    pop = pd.Series({"STRIP": 100_000.0})
    pieces, hexes = section_hex_shares(s, pop, "P")
    hex_area_km2 = 3 * 3**0.5 / 2 * (HEX_R / KM) ** 2
    assert (hexes.land_km2 / hex_area_km2 < 0.15).all()
    assert pieces.share.sum() == pytest.approx(1.0)


def test_multipart_municipality_weights_cover_parts():
    s = sections([("A", "m1", 0, 0, 5, 5), ("B", "m1", 100, 100, 105, 105), ("C", "m2", 5, 0, 10, 5)])
    pop = pd.Series({"A": 300.0, "B": 100.0, "C": 50.0})
    pieces, _ = section_hex_shares(s, pop, "P")
    w = municipal_weights(pieces, pop, s.set_index("sec").mun)
    m1 = w[w.mun == "m1"]
    hexes_a = set(pieces[pieces.sec == "A"].hex)
    hexes_b = set(pieces[pieces.sec == "B"].hex)
    assert hexes_a.isdisjoint(hexes_b)
    assert m1[m1.hex.isin(hexes_a)].w.sum() == pytest.approx(0.75)
    assert m1[m1.hex.isin(hexes_b)].w.sum() == pytest.approx(0.25)


def test_municipal_weights_follow_population():
    # same municipality: small dense town section and a big empty rural section, far apart
    s = sections([("TOWN", "m1", 0, 0, 2, 2), ("RURAL", "m1", 50, 0, 80, 30)])
    pop = pd.Series({"TOWN": 900.0, "RURAL": 100.0})
    pieces, _ = section_hex_shares(s, pop, "P")
    w = municipal_weights(pieces, pop, s.set_index("sec").mun)
    town_hexes = set(pieces[pieces.sec == "TOWN"].hex)
    assert w[w.hex.isin(town_hexes)].w.sum() == pytest.approx(0.9)
    assert w.groupby("mun").w.sum().round(12).eq(1.0).all()


def test_municipality_without_population_uses_area():
    s = sections([("A", "m1", 0, 0, 10, 10), ("B", "m1", 60, 0, 90, 10)])  # areas 100 and 300 km2
    pop = pd.Series({"A": 0.0, "B": float("nan")})
    pieces, _ = section_hex_shares(s, pop, "P", min_pop=0.0)
    w = municipal_weights(pieces, pop, s.set_index("sec").mun)
    assert w.w.sum() == pytest.approx(1.0)
    assert w[w.hex.isin(set(pieces[pieces.sec == "B"].hex))].w.sum() == pytest.approx(0.75, rel=1e-6)


def test_population_conserved():
    s = sections([("A", "m1", 0, 0, 12, 7), ("B", "m1", 12, 0, 25, 9), ("C", "m2", 0, 7, 12, 30), ("D", "m3", 25, 0, 31, 31)])
    sec_pop = pd.Series({"A": 1200.0, "B": 40.0, "C": 15000.0, "D": 7.0})
    pieces, _ = section_hex_shares(s, sec_pop, "P")
    w = municipal_weights(pieces, sec_pop, s.set_index("sec").mun)
    mun_pop = pd.Series({"m1": 1300.0, "m2": 14800.0, "m3": 9.0})  # a later year than the weights
    terms = pd.DataFrame({"unit": mun_pop.index, "lens": "pop", "num": mun_pop.values, "den": 1.0})
    agg = aggregate(terms, w.rename(columns={"mun": "unit"}))
    assert agg.num.sum() == pytest.approx(mun_pop.sum(), abs=1e-6)


def test_clipped_cells_use_their_own_area():
    """Cells clipped to a region: land share and the land cap use each cell's own area."""
    from spainciv.allocate import candidate_hexes

    s = sections([("A", "m1", 0, 0, 10, 10)])
    pop = pd.Series({"A": 1000.0})
    cells = candidate_hexes(s.total_bounds, "P")
    cells["geometry"] = cells.geometry.intersection(box(0, 0, 5 * KM, 10 * KM))
    cells = cells[~cells.geometry.is_empty]
    pieces, kept = section_hex_shares(s, pop, "P", cells=cells)
    assert pieces.groupby("sec").share.sum().round(12).eq(1.0).all()
    area = kept.set_index("hex").geometry.area / 1e6
    assert (kept.set_index("hex").land_km2 <= area + 1e-9).all()


def test_fixed_cells_are_never_added_or_dropped():
    """A second section map is placed on cells that already exist: shares sum to 1 over the cells it touches."""
    from spainciv.allocate import candidate_hexes, fixed_cell_shares

    old = sections([("A", "m1", 0, 0, 20, 20)])
    cells = candidate_hexes(old.total_bounds, "P")
    cells = cells[cells.geometry.centroid.x < 12 * KM]  # the kept grid stops short of the newer sections
    new = sections([("N1", "m1", 0, 0, 14, 20), ("N2", "m1", 14, 0, 20, 20), ("FAR", "m9", 200, 200, 210, 210)])
    pieces = fixed_cell_shares(new, cells)
    assert set(pieces.hex) <= set(cells.hex)
    assert pieces.groupby("sec").share.sum().round(12).eq(1.0).all()
    assert "FAR" not in set(pieces.sec)  # touches no cell: absent, not invented
