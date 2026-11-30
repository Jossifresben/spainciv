"""Checks on the real built data in web/public/data (run the build first)."""

import json
from pathlib import Path

import geopandas as gpd
import pytest

DATA = Path(__file__).resolve().parents[2] / "web" / "public" / "data"
pytestmark = [
    pytest.mark.data,
    pytest.mark.skipif(not (DATA / "meta.json").exists(), reason="run `python -m spainciv.build` first"),
]


@pytest.fixture(scope="module")
def meta():
    return json.loads((DATA / "meta.json").read_text())


@pytest.fixture(scope="module")
def hexes():
    return json.loads((DATA / "hexes.geojson").read_text())["features"]


@pytest.fixture(scope="module")
def muns():
    return json.loads((DATA / "municipalities.geojson").read_text())["features"]


def test_hex_population_conserved(meta, hexes):
    total = sum(f["properties"]["pop"] for f in hexes)
    assert abs(total - meta["totals"]["population"]) <= 0.5 * len(hexes)  # only per-hex rounding


def test_hex_land_never_exceeds_hex_area(meta, hexes):
    assert all(0 < f["properties"]["land"] <= meta["hex"]["areaKm2"] + 0.05 for f in hexes)


def test_all_municipalities_present(meta, muns):
    codes = [f["properties"]["c"] for f in muns]
    assert len(codes) == len(set(codes)) == meta["totals"]["municipalities"] == 8132
    assert all(len(c) == 5 and c.isdigit() for c in codes)
    assert all(f["id"] == int(f["properties"]["c"]) for f in muns)
    places = json.loads((DATA / "places.json").read_text())["places"]
    assert sorted(p[0] for p in places) == sorted(codes)


def test_municipal_population_matches_total(meta, muns):
    assert sum(f["properties"]["pop"] or 0 for f in muns) == meta["totals"]["population"]


def test_unmatched_padron_codes_are_not_mapped(meta, muns):
    codes = {f["properties"]["c"] for f in muns}
    assert meta["totals"]["unmatchedPadronCodes"]
    assert not codes & set(meta["totals"]["unmatchedPadronCodes"])


def test_lens_domains_and_sources(meta):
    source_ids = {s["id"] for s in meta["sources"]}
    assert all(len(s["sha256"]) == 64 and s["bytes"] > 0 for s in meta["sources"])
    for lens in meta["lenses"]:
        for view in ("hex", "mun"):
            lo, hi = lens["domain"][view]
            assert lo < hi, (lens["id"], view)
        assert lens["sources"] and set(lens["sources"]) <= source_ids
        assert lens["national"] is not None


def test_missing_values_are_null_not_zero(muns):
    gini = [f["properties"]["gini"] for f in muns]
    assert any(g is None for g in gini)  # INE suppresses Gini for small places
    assert not any(g == 0 for g in gini)


def test_madrid_density_matches_its_polygon(muns):
    f = next(f for f in muns if f["properties"]["c"] == "28079")
    g = gpd.GeoDataFrame.from_features([f], crs=4326).to_crs(3035)
    implied = f["properties"]["pop"] / (g.geometry.area.iloc[0] / 1e6)
    assert implied == pytest.approx(f["properties"]["density"], rel=0.02)


def test_canary_hexes_in_own_frame(hexes):
    canary = [f for f in hexes if f["properties"]["f"] == "C"]
    assert 50 < len(canary) < 300
    assert all(max(x for x, _ in f["geometry"]["coordinates"][0]) < -13.0 for f in canary)
    assert all(f["properties"]["f"] == "P" for f in hexes if f["geometry"]["coordinates"][0][0][0] > -10.0)


@pytest.fixture(scope="module")
def cities():
    return json.loads((DATA / "cities.geojson").read_text())["features"]


def test_city_cells_conserve_their_split_hexagons(meta, hexes, cities):
    split = [f["properties"]["pop"] for f in hexes if (f["properties"]["pop"] or 0) >= meta["city"]["minPop"]]
    assert len(split) == meta["city"]["parents"]
    total = sum(f["properties"]["pop"] or 0 for f in cities)
    assert abs(total - sum(split)) <= 0.5 * len(cities)  # only per-cell rounding


def test_city_cells_shape(meta, cities):
    assert 5_000 <= len(cities) == meta["city"]["count"] <= 12_000
    assert len({f["properties"]["h"] for f in cities}) == len(cities)
    assert all(0 <= f["properties"]["land"] <= meta["city"]["areaKm2"] + 0.01 for f in cities)
    for l in meta["lenses"]:
        lo, hi = l["domain"]["city"]
        assert lo < hi


def test_ceuta_and_melilla_present(muns, hexes):
    codes = {f["properties"]["c"] for f in muns}
    assert {"51001", "52001"} <= codes
    in_hexes = {m.split(":")[0] for f in hexes for m in str(f["properties"]["m"]).split(",") if m}
    assert {"51001", "52001"} <= in_hexes


def test_terrain_lenses_are_plausible(meta, muns):
    lenses = {l["id"]: l for l in meta["lenses"]}
    assert 550 <= lenses["elevation"]["national"] <= 800  # Spain's mean elevation is ~660 m
    assert lenses["elevation"]["coverage"]["mun"] == meta["totals"]["municipalities"]
    by_code = {f["properties"]["c"]: f["properties"] for f in muns}
    assert 600 <= by_code["28079"]["elevation"] <= 720  # Madrid
    assert by_code["41091"]["elevation"] <= 40  # Sevilla
    assert by_code["41091"]["slope"] < by_code["38026"]["slope"]  # Sevilla is flatter than La Orotava
    assert any(s["id"] == "copernicus_dem_glo90" for s in meta["sources"])


@pytest.fixture(scope="module")
def districts():
    return json.loads((DATA / "districts.geojson").read_text())["features"]


def test_madrid_districts_are_named_from_osm(districts):
    mad = {f["properties"]["c"]: f["properties"]["n"] for f in districts if f["properties"]["m"] == "28079"}
    assert len(mad) == 21 and all(mad.values())
    assert mad["2807902"] == "Arganzuela" and mad["2807907"] == "Chamberí"


def test_district_populations_add_up_to_their_municipality(districts, muns):
    from collections import defaultdict

    total, count = defaultdict(float), defaultdict(int)
    for f in districts:
        total[f["properties"]["m"]] += f["properties"]["pop"] or 0
        count[f["properties"]["m"]] += 1
    pop = {f["properties"]["c"]: f["properties"]["pop"] for f in muns}
    off = [m for m in total if pop[m] and abs(total[m] - pop[m]) > count[m]]
    assert len(off) <= 1  # 07065: a 0.4 km2 enclave district lost its shape in simplification


def test_districts_have_no_population_change(meta):
    cov = {l["id"]: l["coverage"]["dis"] for l in meta["lenses"]}
    assert cov["change"] == 0 and cov["income"] == meta["districts"]["count"]
