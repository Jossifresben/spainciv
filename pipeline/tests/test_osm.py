"""OSM district shapes and the name-matching rule."""

import geopandas as gpd
from shapely.geometry import box

from spainciv.hexgrid import FRAMES
from spainciv.osm import candidate_ids, match_names, osm_polygons

CRS = FRAMES["P"].crs


def way(role, coords):
    return {"type": "way", "role": role, "geometry": [{"lon": x, "lat": y} for x, y in coords]}


def test_polygon_from_split_outer_ways_minus_inner():
    rel = {"id": 1, "tags": {"name": "Arganzuela"}, "members": [
        way("outer", [(0, 0), (1, 0), (1, 1)]),
        way("outer", [(1, 1), (0, 1), (0, 0)]),
        way("inner", [(0.4, 0.4), (0.6, 0.4), (0.6, 0.6), (0.4, 0.6), (0.4, 0.4)]),
    ]}
    g = osm_polygons([rel])
    assert list(g.name) == ["Arganzuela"]
    assert abs(g.geometry.iloc[0].area - (1 - 0.04)) < 1e-9


def test_candidates_skip_ine_entities_and_places_outside():
    muns = gpd.GeoDataFrame(geometry=[box(0, 0, 1, 1)], crs=4326)
    els = [
        {"id": 1, "tags": {"name": "In"}, "center": {"lon": 0.5, "lat": 0.5}},
        {"id": 2, "tags": {"name": "Parish", "ref:ine": "12345678901"}, "center": {"lon": 0.5, "lat": 0.5}},
        {"id": 3, "tags": {"name": "Out"}, "center": {"lon": 5, "lat": 5}},
    ]
    assert candidate_ids(els, muns) == [1]


def gdf(col, rows):
    return gpd.GeoDataFrame({col: [r[0] for r in rows]}, geometry=[r[1] for r in rows], crs=CRS)


def test_names_need_a_mutual_best_match_above_the_threshold():
    km = 1000
    districts = gdf("dist", [("2807901", box(0, 0, 2 * km, 2 * km)), ("2807902", box(2 * km, 0, 4 * km, 2 * km)),
                             ("2807903", box(0, 2 * km, 4 * km, 4 * km))])
    osm = gdf("oid", [(10, box(0, 0, 2.1 * km, 2 * km)),          # ~ district 01
                      (11, box(1 * km, 2 * km, 3 * km, 4 * km)),  # half of 03: IoU 0.5, too low
                      (12, box(2 * km, 0, 4 * km, 2.2 * km))])    # ~ district 02
    osm["name"] = ["Centro", "Ambiguo", "Arganzuela"]
    names = match_names(districts, osm)
    assert names.to_dict() == {"2807901": "Centro", "2807902": "Arganzuela"}


def test_no_osm_shapes_means_no_names():
    districts = gdf("dist", [("2807901", box(0, 0, 1, 1))])
    empty = gpd.GeoDataFrame({"oid": [], "name": []}, geometry=[], crs=CRS)
    assert match_names(districts, empty).empty
