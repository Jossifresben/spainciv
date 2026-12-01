"""Census 2021 section indicators: reading, rebuilding counts, and placing 2021 sections on 2025 districts."""

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import box

from spainciv.allocate import aggregate
from spainciv.census import census_terms, district_shares, read_census
from spainciv.hexgrid import FRAMES
from spainciv.lenses import CENSUS_LENSES, finalize

HEADER = (
    "ccaa,cpro,cmun,dist,secc,t1_1,t2_1,t2_2,t3_1,t4_1,t4_2,t4_3,t5_1,t6_1,t7_1,t8_1,t9_1,t10_1,t11_1,t12_1,"
    "t13_1,t14_1,t15_1,t16_1,t17_1,t17_2,t17_3,t17_4,t17_5,t18_1,t19_1,t19_2,t20_1,t20_2,t20_3,t21_1,"
    "t22_1,t22_2,t22_3,t22_4,t22_5"
)


def row(dist, secc, pop, *, a16_64=0.6, a65=0.2, born=0.1, tert=0.25, unemp=0.25, emp=0.375, act=0.5,
        homes=500, main=400, owned=300, rented=80, other=20, women=0.52, student=0.1, retired=0.2,
        widowed=0.07, divorced=0.05, hh=400, hh5=40):
    cells = dict(ccaa="16", cpro="01", cmun="001", dist=dist, secc=secc, t1_1=pop, t2_1=women, t2_2=1 - women,
                 t4_1=1 - a16_64 - a65, t4_2=a16_64, t4_3=a65, t6_1=born,
                 t9_1=tert, t10_1=unemp, t11_1=emp, t12_1=act, t14_1=retired, t16_1=student, t17_3=widowed, t17_5=divorced,
                 t18_1=homes, t19_1=main, t19_2=homes - main,
                 t20_1=owned, t20_2=rented, t20_3=other, t21_1=hh, t22_5=hh5)
    return ",".join(str(cells.get(c, 0)) for c in HEADER.split(","))


def census(tmp_path, *rows):
    p = tmp_path / "c.csv"
    p.write_text("\n".join([HEADER, *rows]) + "\n", encoding="utf-8")
    return read_census(p)


def value(terms, lens, secs=None):
    t = terms if secs is None else terms[terms.sec.isin(secs)]
    w = pd.DataFrame({"unit": t.sec.unique(), "hex": "H", "w": 1.0})
    out = finalize(aggregate(t.rename(columns={"sec": "unit"}), w), "hex")
    r = out[out.lens == lens]
    return None if r.empty else r.value.iloc[0]


def test_read_builds_section_code_and_keeps_suppressed_missing(tmp_path):
    suppressed = "16,01,001,01,002,57" + "," * 35
    c = census(tmp_path, row("01", "001", 1000), suppressed)
    assert c.index.tolist() == ["0100101001", "0100101002"]
    assert c.loc["0100101001", "t1_1"] == 1000
    assert c.loc["0100101002", "t1_1"] == 57
    assert pd.isna(c.loc["0100101002", "t9_1"])  # hidden by INE: missing, never 0


def test_terms_rebuild_the_counts_behind_the_fractions(tmp_path):
    terms = census_terms(census(tmp_path, row("01", "001", 1000))).set_index("lens")
    # 1000 people, 80% aged 16+ -> 800; half of them active -> 400; a quarter of those unemployed -> 100
    assert (terms.loc["unemployment", "num"], terms.loc["unemployment", "den"]) == pytest.approx((100, 400))
    assert (terms.loc["employment", "num"], terms.loc["employment", "den"]) == pytest.approx((300, 800))
    assert (terms.loc["tertiary", "num"], terms.loc["tertiary", "den"]) == pytest.approx((200, 800))
    assert (terms.loc["bornabroad", "num"], terms.loc["bornabroad", "den"]) == pytest.approx((100, 1000))
    assert (terms.loc["nonmain", "num"], terms.loc["nonmain", "den"]) == pytest.approx((100, 500))
    assert (terms.loc["renting", "num"], terms.loc["renting", "den"]) == pytest.approx((80, 400))
    # 200 under 16, 600 aged 16-64, 200 aged 65+
    assert (terms.loc["dependency", "num"], terms.loc["dependency", "den"]) == pytest.approx((400, 600))
    assert (terms.loc["ageing", "num"], terms.loc["ageing", "den"]) == pytest.approx((200, 200))
    assert (terms.loc["women", "num"], terms.loc["women", "den"]) == pytest.approx((520, 1000))
    assert (terms.loc["retired", "num"], terms.loc["retired", "den"]) == pytest.approx((160, 800))
    assert (terms.loc["students", "num"], terms.loc["students", "den"]) == pytest.approx((80, 800))
    assert (terms.loc["bighh", "num"], terms.loc["bighh", "den"]) == pytest.approx((40, 400))
    assert (terms.loc["widowed", "num"], terms.loc["divorced", "num"]) == pytest.approx((70, 50))
    assert set(terms.index) == {l.id for l in CENSUS_LENSES}


def test_places_are_ratios_of_sums(tmp_path):
    c = census(tmp_path, row("01", "001", 1000, unemp=0.10, act=0.5), row("01", "002", 3000, unemp=0.30, act=0.5))
    # 40 of 400 active + 360 of 1200 active = 400 of 1600, not the mean of 10% and 30%
    assert value(census_terms(c), "unemployment") == pytest.approx(25.0)


def test_suppressed_section_carries_no_weight(tmp_path):
    suppressed = "16,01,001,01,002,57" + "," * 35
    terms = census_terms(census(tmp_path, row("01", "001", 1000, born=0.1), suppressed))
    assert set(terms.sec) == {"0100101001"}
    assert value(terms, "bornabroad") == pytest.approx(10.0)


def test_section_without_active_people_has_no_unemployment(tmp_path):
    terms = census_terms(census(tmp_path, row("01", "001", 200, act=0.0, unemp=0.0)))
    assert "unemployment" not in set(terms.lens)
    assert "tertiary" in set(terms.lens)


KM = 1000.0
CRS = FRAMES["P"].crs


def geo(rows, key):
    """rows: (code, mun, minx_km, miny_km, maxx_km, maxy_km)."""
    return gpd.GeoDataFrame({key: [r[0] for r in rows], "mun": [r[1] for r in rows]},
                            geometry=[box(*(v * KM for v in r[2:])) for r in rows], crs=CRS)


def test_unchanged_district_gets_its_sections_whole():
    """A hair of digitising noise across the border (under 1% of the section) is dropped."""
    secs = geo([("s1", "m1", 0, 0, 10.05, 10), ("s2", "m1", 10.05, 0, 20, 10)], "sec")
    dis = geo([("m101", "m1", 0, 0, 10, 10), ("m102", "m1", 10, 0, 20, 10)], "dist")
    p = district_shares(secs, dis).set_index(["sec", "hex"]).share
    assert p.to_dict() == {("s1", "m101"): 1.0, ("s2", "m102"): 1.0}


def test_redrawn_district_splits_sections_by_area():
    secs = geo([("s1", "m1", 0, 0, 10, 10)], "sec")
    dis = geo([("m101", "m1", 0, 0, 7.5, 10), ("m102", "m1", 7.5, 0, 20, 10)], "dist")
    p = district_shares(secs, dis).set_index("hex").share
    assert p.to_dict() == pytest.approx({"m101": 0.75, "m102": 0.25})


def test_districts_of_another_municipality_get_nothing():
    """A boundary correction must not move people: sections only feed districts of their own municipality."""
    secs = geo([("s1", "m1", 0, 0, 10, 10)], "sec")
    dis = geo([("m101", "m1", 0, 0, 6, 10), ("m201", "m2", 6, 0, 10, 10)], "dist")
    p = district_shares(secs, dis).set_index("hex").share
    assert p.to_dict() == {"m101": 1.0}
