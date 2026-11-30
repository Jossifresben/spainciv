import math

from shapely.geometry import Point, box
from shapely.ops import unary_union

from spainciv.hexgrid import FRAMES, HEX_R, hex_center, hex_id, hex_polygon, hexes_covering

NEIGHBOURS = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]


def test_hex_size_is_12_5_km_corner_to_corner():
    assert HEX_R == 6250.0
    poly = hex_polygon(0, 0, HEX_R)
    xs = [x for x, _ in poly.exterior.coords]
    ys = [y for _, y in poly.exterior.coords]
    assert math.isclose(max(ys) - min(ys), 12500.0, rel_tol=1e-9)  # pointy-top: corner to corner is vertical
    assert math.isclose(poly.area / 1e6, 3 * math.sqrt(3) / 2 * 6.25**2, rel_tol=1e-9)  # ~101.47 km2


def test_neighbours_tile_without_gaps_or_overlaps():
    hexes = [hex_polygon(0, 0, HEX_R)] + [hex_polygon(q, r, HEX_R) for q, r in NEIGHBOURS]
    union = unary_union(hexes)
    assert math.isclose(union.area, 7 * hexes[0].area, rel_tol=1e-9)
    for h in hexes[1:]:
        assert math.isclose(h.intersection(hexes[0]).area, 0.0, abs_tol=1e-6)
        # each neighbour shares one full edge (length R) with the centre hex
        assert math.isclose(h.intersection(hexes[0]).length, HEX_R, rel_tol=1e-9)


def test_covering_leaves_no_point_uncovered():
    bounds = (12_345.0, -40_000.0, 95_000.0, 31_000.0)
    cells = hexes_covering(bounds, HEX_R)
    union = unary_union([hex_polygon(q, r, HEX_R) for q, r in cells])
    assert union.contains(box(*bounds))
    assert len(cells) == len(set(cells))


def test_center_is_inside_its_hex():
    for q, r in [(0, 0), (3, -2), (-7, 11)]:
        assert hex_polygon(q, r, HEX_R).contains(Point(hex_center(q, r, HEX_R)))


def test_ids_and_frames():
    assert hex_id("P", 3, -2) == "P3_-2"
    assert set(FRAMES) == {"P", "C"}
    for f in FRAMES.values():  # equal-area, centred on the frame's own territory
        assert "+proj=laea" in f.crs and "+ellps=GRS80" in f.crs
    assert "+lat_0=40" in FRAMES["P"].crs and "+lon_0=-3.5" in FRAMES["P"].crs
