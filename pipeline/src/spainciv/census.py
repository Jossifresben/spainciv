"""Census 2021 indicators per census section, placed on the 2025 map.

INE publishes fractions (share of people aged 16 to 64, activity rate...) next to a
few counts. The fractions are turned back into the counts they came from, so every
place is valued as sum(num) / sum(den) like every other lens. Sections under 100
people have every indicator hidden; they carry no weight and nothing is imputed.

The sections are those of 1 January 2021, not the 2025 ones the map is built on,
so they get their own overlay:

- hexagons and city cells: area shares over the cells the 2025 pass kept;
- municipalities: the sum of their 2021 sections, by code;
- districts: area shares over the 2025 districts of the same municipality, because
  a district code can cover a different territory four years later.
"""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely

from .allocate import aggregate, fixed_cell_shares
from .cities import mixed_pieces
from .geometry import in_frame
from .hexgrid import FRAMES
from .lenses import CENSUS_LENSES, finalize

CODE = ["cpro", "cmun", "dist", "secc"]
MIN_SHARE = 0.01  # a 2021 section's overlap with a 2025 district below this is digitising noise


def read_census(path: Path) -> pd.DataFrame:
    """One row per 2021 section, indexed by its 10-digit code; hidden indicators stay missing."""
    raw = pd.read_csv(path, dtype=str)
    df = raw.drop(columns=["ccaa", *CODE]).apply(pd.to_numeric, errors="coerce")
    df.index = pd.Index(raw[CODE].agg("".join, axis=1), name="sec")
    return df


def census_terms(c: pd.DataFrame) -> pd.DataFrame:
    """Additive terms per section: DataFrame[sec, lens, num, den]."""
    adults = c.t1_1 * (c.t4_2 + c.t4_3)  # people aged 16 and over
    active = adults * c.t12_1
    young, working, old = c.t1_1 * c.t4_1, c.t1_1 * c.t4_2, c.t1_1 * c.t4_3  # under 16, 16-64, 65 and over
    terms = {
        "women": (c.t2_1 * c.t1_1, c.t1_1),
        "dependency": (young + old, working),
        "ageing": (old, young),
        "students": (c.t16_1 * adults, adults),
        "retired": (c.t14_1 * adults, adults),
        "bighh": (c.t22_5, c.t21_1),
        "divorced": (c.t17_5 * c.t1_1, c.t1_1),
        "widowed": (c.t17_3 * c.t1_1, c.t1_1),
        "bornabroad": (c.t6_1 * c.t1_1, c.t1_1),
        "unemployment": (c.t10_1 * active, active),
        "employment": (c.t11_1 * adults, adults),
        "tertiary": (c.t9_1 * adults, adults),
        "nonmain": (c.t19_2, c.t18_1),
        "renting": (c.t20_2, c.t20_1 + c.t20_2 + c.t20_3),
    }
    assert set(terms) == {l.id for l in CENSUS_LENSES}
    out = [pd.DataFrame({"sec": c.index, "lens": lens, "num": num.values, "den": den.values}) for lens, (num, den) in terms.items()]
    df = pd.concat(out, ignore_index=True)
    return df[df.num.notna() & df.den.notna() & (df.den > 0)].reset_index(drop=True)


def district_shares(sections: gpd.GeoDataFrame, districts: gpd.GeoDataFrame, min_share: float = MIN_SHARE) -> pd.DataFrame:
    """Share of each section in each district of its own municipality: DataFrame[sec, hex, share].

    sections[sec, mun, geometry] and districts[dist, mun, geometry] share a projected CRS.
    The district code goes in the 'hex' column so the result feeds `aggregate`.
    """
    i_sec, i_dis = districts.sindex.query(sections.geometry.values, predicate="intersects")
    same = sections.mun.values[i_sec] == districts.mun.values[i_dis]
    i_sec, i_dis = i_sec[same], i_dis[same]
    km2 = shapely.area(shapely.intersection(sections.geometry.values[i_sec], districts.geometry.values[i_dis])) / 1e6
    p = pd.DataFrame({"sec": sections.sec.values[i_sec], "hex": districts.dist.values[i_dis], "km2": km2})
    p = p[p.km2 > 0]
    p = p[p.km2 / p.groupby("sec").km2.transform("sum") >= min_share].copy()
    p["share"] = p.km2 / p.groupby("sec").km2.transform("sum")
    return p[["sec", "hex", "share"]].reset_index(drop=True)


def _wide(agg: pd.DataFrame, key: str) -> pd.DataFrame:
    return finalize(agg, key).pivot(index=key, columns="lens", values="value")


def overlay_pieces(old_sections, sections25, hexes_proj: dict, cells, split: set[str]) -> dict[str, pd.DataFrame]:
    """Pieces [sec, hex, share] placing an older section map on the 2025 map's places.

    'hex': the big hexagons the 2025 pass kept; 'city': city cells (and big hexagons outside
    cities); 'dis': 2025 census districts of the same municipality. Shares are area shares.
    """
    coarse, fine, dis = [], [], []
    for f in FRAMES:
        s = in_frame(old_sections, f)
        coarse.append(fixed_cell_shares(s, hexes_proj[f]))
        city = cells[cells.frame == f]
        if len(city):
            fine.append(fixed_cell_shares(s, city.to_crs(FRAMES[f].crs)))
        districts = in_frame(sections25, f, simplify_m=0).dissolve("dist")[["mun", "geometry"]].reset_index()
        dis.append(district_shares(in_frame(old_sections, f, simplify_m=0), districts))
    coarse, fine, dis = (pd.concat(x, ignore_index=True) for x in (coarse, fine, dis))
    return {"hex": coarse, "city": mixed_pieces(coarse, fine, split), "dis": dis}


def spread_terms(terms: pd.DataFrame, pieces: dict[str, pd.DataFrame], cell_ids: set[str]) -> dict[str, pd.DataFrame]:
    """Section terms [sec, lens, num, den] summed onto each kind of place: {'hex', 'city', 'mun', 'dis', 'ES'}."""
    units = terms.rename(columns={"sec": "unit"})

    def spread(p: pd.DataFrame) -> pd.DataFrame:
        return aggregate(units, p.rename(columns={"sec": "unit", "share": "w"}))

    city = spread(pieces["city"])
    by_mun = terms.assign(hex=terms.sec.str[:5]).groupby(["hex", "lens"], as_index=False)[["num", "den"]].sum()
    return {
        "hex": spread(pieces["hex"]),
        "city": city[city.hex.isin(cell_ids)],
        "mun": by_mun,
        "dis": spread(pieces["dis"]),
        "ES": terms.assign(hex="ES").groupby(["hex", "lens"], as_index=False)[["num", "den"]].sum(),
    }


def census_values(csv: Path, sections21, sections25, hexes_proj: dict, cells, split: set[str]) -> dict:
    """Census lens values for every kind of place on the 2025 map.

    Returns {'hex', 'city', 'mun', 'dis': wide frames; 'national': {lens: value}; 'stats': counts for the About page}.
    """
    c = read_census(csv)
    terms = census_terms(c)
    pieces = overlay_pieces(sections21, sections25, hexes_proj, cells, split)
    agg = spread_terms(terms, pieces, set(cells.hex))
    hidden = c.t6_1.isna()
    return {
        "hex": _wide(agg["hex"], "hex"),
        "city": _wide(agg["city"], "hex"),
        "mun": _wide(agg["mun"], "hex"),
        "dis": _wide(agg["dis"], "hex"),
        "national": _wide(agg["ES"], "hex").iloc[0].to_dict(),
        "stats": {
            "sections": int(len(c)),
            "people": int(c.t1_1.sum()),
            "placedPeople": int(c.t1_1[c.index.isin(set(pieces["hex"].sec))].sum()),
            "hiddenSections": int(hidden.sum()),
            "hiddenPeople": int(c.t1_1[hidden].sum()),
            "municipalities": int(agg["mun"].hex.nunique()),
        },
    }
