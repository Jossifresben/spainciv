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


def load(name: str, kind: str) -> list[dict]:
    """A layer's features with every lens group's values merged in, as the app does."""
    feats = json.loads((DATA / name).read_text())["features"]
    for f in sorted((DATA / "v").glob(f"*-{kind}.json")):
        g = json.loads(f.read_text())
        assert g["n"] == len(feats), f.name
        for col, vals in g["values"].items():
            for feat, v in zip(feats, vals):
                feat["properties"][col] = v
    return feats


@pytest.fixture(scope="module")
def hexes():
    return load("hexes.geojson", "hex")


@pytest.fixture(scope="module")
def muns():
    return load("municipalities.geojson", "mun")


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
        assert lens["national"] is not None or lens["id"] == "flip"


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
    return load("cities.geojson", "city")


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
    return load("districts.geojson", "dis")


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


NEW = ["poverty", "wages", "pensions", "unempben", "unemployment", "employment", "tertiary", "bornabroad", "nonmain", "renting"]
CENSUS = NEW[4:]


def test_census_people_are_all_placed(meta):
    c = meta["census"]
    assert c["placedPeople"] == c["people"]  # every 2021 section landed on a kept hexagon
    assert 0 < c["hiddenPeople"] < 0.005 * c["people"]  # INE hides sections under 100 residents


def test_new_lenses_are_plausible(meta):
    lenses = {l["id"]: l for l in meta["lenses"]}
    assert len(lenses) == 48
    assert 12 <= lenses["unemployment"]["national"] <= 20  # Census at 1 January 2021
    assert 25 <= lenses["tertiary"]["national"] <= 40
    assert 25 <= lenses["nonmain"]["national"] <= 35  # about 3 in 10 dwellings are not a main home
    assert 12 <= lenses["renting"]["national"] <= 20
    assert 15 <= lenses["poverty"]["national"] <= 25
    assert 55 <= lenses["wages"]["national"] <= 65
    assert lenses["wages"]["national"] + lenses["pensions"]["national"] + lenses["unempben"]["national"] < 100
    for i in CENSUS:
        assert lenses[i]["imputedSections"] is None and lenses[i]["year"] == 2021  # the census is never imputed
    assert lenses["wages"]["imputedSections"] >= 0 and lenses["density"]["imputedSections"] is None


def test_madrid_has_every_new_lens_at_every_level(muns, districts, hexes, cities):
    mad = next(f["properties"] for f in muns if f["properties"]["c"] == "28079")
    assert all(mad[i] is not None for i in NEW)
    dis = [f["properties"] for f in districts if f["properties"]["m"] == "28079"]
    assert all(d[i] is not None for d in dis for i in NEW)
    by_name = {d["n"]: d for d in dis}
    assert by_name["Chamartín"]["tertiary"] > by_name["Puente de Vallecas"]["tertiary"] + 20
    assert by_name["Puente de Vallecas"]["unemployment"] > by_name["Chamartín"]["unemployment"]
    in_madrid = lambda fs: [f["properties"] for f in fs if str(f["properties"]["m"]).startswith("28079:")]  # noqa: E731
    for feats in (hexes, cities):
        got = in_madrid(feats)
        assert got and all(p[i] is not None for p in got for i in CENSUS)


def test_census_gaps_are_null_not_zero(meta, muns):
    by_code = {f["properties"]["c"]: f["properties"] for f in muns}
    assert all(by_code["48916"][i] is None for i in CENSUS)  # Usansolo: created after the 2021 Census
    assert by_code["48036"]["pensions"] is None and by_code["48036"]["wages"] is not None  # Basque Country: no pension share
    missing = sum(1 for p in by_code.values() if p["unemployment"] is None)
    assert missing == meta["totals"]["municipalities"] - meta["census"]["municipalities"]
    assert not any(p["unemployment"] == 0 and (p["pop"] or 0) > 500 for p in by_code.values())


def test_2026_national_shares_match_the_ministry(meta):
    """Figures from the dossier's Spain page: valid votes 28,290,539; voters 28,593,848 of 35,957,796."""
    n = {l["id"]: l["national"] for l in meta["lenses"]}
    valid = 28_290_539
    assert n["pp26"] == pytest.approx(100 * (9_203_551 + 118_540) / valid, abs=0.001)  # PP + UPN-PP
    assert n["psoe26"] == pytest.approx(100 * 8_168_941 / valid, abs=0.001)
    assert n["vox26"] == pytest.approx(100 * 4_555_225 / valid, abs=0.001)
    assert n["fa26"] == pytest.approx(100 * 1_434_767 / valid, abs=0.001)
    assert n["turnout26"] == pytest.approx(100 * 28_593_848 / (28_593_848 + 7_363_948), abs=0.001)
    assert n["win26"] == "PP" and n["win23"] == "PP"


def test_2023_is_placed_and_close_to_the_official_shares(meta):
    e = meta["elections"]
    assert e["placedVoters23"] / e["electorate23"] > 0.998
    n = {l["id"]: l["national"] for l in meta["lenses"]}
    # official results include voters abroad; the polling-station files do not, hence a small gap
    assert abs(n["pp23"] - 33.05) < 0.2 and abs(n["psoe23"] - 31.68) < 0.2 and abs(n["vox23"] - 12.38) < 0.2


def test_winners_and_flips_are_consistent(muns, districts, hexes, cities):
    by_code = {f["properties"]["c"]: f["properties"] for f in muns}
    assert by_code["28079"]["win26"] == "PP" and by_code["08019"]["win26"] == "PSOE"
    for p in by_code.values():
        if p["win26"] and p["win26"] != "TIE" and p["win26m"] is not None:
            assert p["win26m"] >= 0
        if p["flip"] not in (None, "="):
            assert p["flip"] == p["win26"]
    mad = {f["properties"]["n"]: f["properties"] for f in districts if f["properties"]["m"] == "28079"}
    assert mad["Puente de Vallecas"]["win26"] == "PSOE" and mad["Salamanca"]["win26"] == "PP"  # district results, not the city's
    for feats in (hexes, cities):
        assert all(f["properties"]["win26"] is not None for f in feats if (f["properties"]["pop"] or 0) > 0)


def test_la_vansa_was_not_counted(muns):
    p = next(f["properties"] for f in muns if f["properties"]["c"] == "25909")
    assert p["win26"] is None and p["turnout26"] is None  # no data, never zero


def test_every_group_file_matches_its_layer(meta):
    groups = {l["group"] for l in meta["lenses"]}
    for kind, name in (("hex", "hexes.geojson"), ("mun", "municipalities.geojson"), ("dis", "districts.geojson"), ("city", "cities.geojson")):
        n = len(json.loads((DATA / name).read_text())["features"])
        for g in groups:
            f = json.loads((DATA / "v" / f"{g}-{kind}.json").read_text())
            assert f["n"] == n and all(len(v) == n for v in f["values"].values()), (g, kind)
    base = json.loads((DATA / "hexes.geojson").read_text())["features"][0]["properties"]
    assert "density" not in base  # lens values live only in the group files


def test_new_census_lenses_are_plausible(meta, muns):
    n = {l["id"]: l["national"] for l in meta["lenses"]}
    assert 50 < n["women"] < 52
    assert 45 < n["dependency"] < 60 and 100 < n["ageing"] < 160  # about 1.3 people over 64 per child under 16 in 2021
    assert 5 < n["students"] < 15 and 15 < n["retired"] < 30
    m = {f["properties"]["c"]: f["properties"] for f in muns}
    assert m["28079"]["women"] > 52  # cities have more women; ageing villages more men


def test_pyramids_cover_every_municipality(meta, muns):
    py = meta["pyramid"]
    assert py["municipalities"] == meta["totals"]["municipalities"] and len(py["spain"]) == 84
    assert 49_000_000 < sum(py["spain"]) < 50_500_000  # 49.6 million on 1 January 2026
    madrid = json.loads((DATA / "pyramid" / "28.json").read_text())["m"]["28079"]
    assert 3_300_000 < sum(madrid) < 3_600_000
    m = {f["properties"]["c"]: f["properties"] for f in muns}
    assert 95 < m["28079"]["masc"] < 105 and any((p["masc"] or 0) > 150 for p in m.values())  # cities balanced; some villages far from it
