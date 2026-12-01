"""Election lenses on every kind of place: 2023 (by section), 2026 (by municipality or city district), and the change.

2023 is placed like the 2021 census: its own section map overlaid on the 2025 places.
2026 exists per municipality, and per district in the cities whose dossier districts pair
with our census districts. Its values are spread to hexagons and city cells by where people
live (section population), as municipal population is. The change compares both elections
at the 2026 grain only: 2023 is first summed into the same municipalities and districts, then
spread with the same weights, so a difference never mixes two levels of detail.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .allocate import aggregate, municipal_weights
from .census import overlay_pieces, spread_terms
from .elections import election_columns, match_districts, read_dossier, tables_2023, tables_2026, vote_terms, with_valid
from .geometry import load_sections
from .lenses import finalize
from .names import display_name

LENS26 = {"pp26": "PP", "psoe26": "PSOE", "vox26": "VOX", "fa26": "FA"}
LENS23 = {"pp23": "PP", "psoe23": "PSOE", "vox23": "VOX", "sumar23": "SUMAR"}
CHANGE = {"dturnout": ("turnout26", "turnout23u"), "dpp": ("pp26", "pp23u"), "dpsoe": ("psoe26", "psoe23u"), "dvox": ("vox26", "vox23u")}
U23 = {"pp23u": "PP", "psoe23u": "PSOE", "vox23u": "VOX"}


def _cols(terms: pd.DataFrame, key: str, tag: str, yy: str, lens_party: dict[str, str]) -> pd.DataFrame:
    if terms.empty:
        return pd.DataFrame()
    wide = finalize(with_valid(terms, key, tag), key).pivot(index=key, columns="lens", values="value")
    return election_columns(wide, tag, yy, lens_party)


def _change(c26: pd.DataFrame, c23u: pd.DataFrame) -> pd.DataFrame:
    """Change lenses from 2026 columns and 2023 columns summed into the 2026 units."""
    both = c26.join(c23u, how="outer")
    out = pd.DataFrame(index=both.index)
    for lens, (a, b) in CHANGE.items():
        out[lens] = both.get(a) - both.get(b)
    w26, w23 = both.get("win26"), both.get("win23u")
    flip = pd.Series(np.where(w26 == w23, "=", w26), index=both.index, dtype=object)
    out["flip"] = flip.where(w26.notna() & w23.notna())
    out["flipm"] = both.get("win26m").where(out.flip.notna() & (out.flip != "="))
    return out


def _rename23u(cols: pd.DataFrame) -> pd.DataFrame:
    return cols.rename(columns={"turnout23": "turnout23u", "win23": "win23u", "win23m": "win23um"})


def election_pass(paths: dict, sections, sec_pop: pd.Series, pieces: pd.DataFrame, hexes_proj: dict, cities: dict,
                  dis: dict, ids: dict[str, str]) -> dict:
    """Wide lens frames per kind ('hex', 'city', 'mun', 'dis'), national values and notes."""
    vote26, vote23, secc23 = ids["vote26"], ids["vote23"], ids["secc23"]
    ine = sections.groupby("mun").agg(name=("nmun", "first"), prov_name=("nprov", "first")).reset_index().rename(columns={"mun": "code"})
    dossier = read_dossier(paths[vote26], ine)
    v23, t23 = tables_2023(paths[vote23])
    el23 = t23.set_index("unit").electorate
    ours = dis["geo"][["CDIST", "name", "CUMUN"]].rename(columns={"CDIST": "code", "CUMUN": "mun"})
    dmap, dnotes = match_districts(dossier, ours, el23.groupby(el23.index.str[:7]).sum())
    v26, t26 = tables_2026(dossier, dmap)
    terms26 = vote_terms(v26, t26, "e26")
    split_muns = {c[:5] for c in dmap.values()}

    # 2023: sections overlaid on the 2025 places
    terms23 = vote_terms(v23, t23, "e23").rename(columns={"unit": "sec"})
    pieces23 = overlay_pieces(load_sections(paths[secc23]), sections, hexes_proj, cities["cells"], cities["split"])
    agg23 = spread_terms(terms23, pieces23, set(cities["cells"].hex))
    c23 = {k: _cols(agg23[k], "hex", "e23", "23", LENS23) for k in ("hex", "city", "mun", "dis", "ES")}

    # 2026 units: a city's districts where they pair, else the municipality
    is_mun = terms26.unit.str.len() == 5
    units26 = terms26[~(is_mun & terms26.unit.isin(split_muns))]
    mun26 = terms26[is_mun]
    sec_unit = pd.Series(np.where(sections.mun.isin(split_muns), sections.dist, sections.mun), index=sections.sec.values)
    w_hex = municipal_weights(pieces, sec_pop, sec_unit).rename(columns={"mun": "unit"})
    w_city = municipal_weights(cities["mixed"], sec_pop, sec_unit).rename(columns={"mun": "unit"})
    w_city = w_city[w_city.hex.isin(set(cities["cells"].hex))]
    # 2023 summed into the same units
    m23, d23 = agg23["mun"].rename(columns={"hex": "unit"}), agg23["dis"].rename(columns={"hex": "unit"})
    units23 = pd.concat([m23[~m23.unit.isin(split_muns)], d23[d23.unit.isin(set(dmap.values()))]], ignore_index=True)
    # compared with 2026, where UPN-PP counts with the PP, 2023's UPN counts with the PP too
    units23["lens"] = units23.lens.replace({"e23:UPN": "e23:PP"})
    units23 = units23.groupby(["unit", "lens"], as_index=False)[["num", "den"]].sum()
    m23u = m23.assign(lens=m23.lens.replace({"e23:UPN": "e23:PP"})).groupby(["unit", "lens"], as_index=False)[["num", "den"]].sum()

    def spread(t: pd.DataFrame, w: pd.DataFrame) -> pd.DataFrame:
        return aggregate(t, w)

    c26 = {
        "hex": _cols(spread(units26, w_hex), "hex", "e26", "26", LENS26),
        "city": _cols(spread(units26, w_city), "hex", "e26", "26", LENS26),
        "mun": _cols(mun26.rename(columns={"unit": "hex"}), "hex", "e26", "26", LENS26),
        "unit": _cols(units26.rename(columns={"unit": "hex"}), "hex", "e26", "26", LENS26),
        "ES": _cols(mun26.assign(hex="ES").groupby(["hex", "lens"], as_index=False)[["num", "den"]].sum(), "hex", "e26", "26", LENS26),
    }
    c23u = {
        "hex": _rename23u(_cols(spread(units23, w_hex), "hex", "e23", "23", U23)),
        "city": _rename23u(_cols(spread(units23, w_city), "hex", "e23", "23", U23)),
        "mun": _rename23u(_cols(m23u.rename(columns={"unit": "hex"}), "hex", "e23", "23", U23)),
        "unit": _rename23u(_cols(units23.rename(columns={"unit": "hex"}), "hex", "e23", "23", U23)),
    }

    # districts: paired city districts carry their own 2026 values; other districts carry their municipality's
    dcodes = pd.Index(dis["vals"].index)
    unit_of_dis = pd.Series(np.where(dcodes.isin(list(dmap.values())), dcodes, dcodes.str[:5]), index=dcodes)
    d26 = c26["unit"].reindex(unit_of_dis.values).set_axis(dcodes)
    d23u = c23u["unit"].reindex(unit_of_dis.values).set_axis(dcodes)

    out = {}
    for kind, a26, a23u in (("hex", c26["hex"], c23u["hex"]), ("city", c26["city"], c23u["city"]),
                            ("mun", c26["mun"], c23u["mun"]), ("dis", d26, d23u)):
        frame = a26.join(c23[kind], how="outer").join(_change(a26, a23u), how="outer")
        out[kind] = frame
    nat = c26["ES"].join(c23["ES"], how="outer")
    national = nat.iloc[0].to_dict()
    es23u = agg23["ES"].assign(lens=agg23["ES"].lens.replace({"e23:UPN": "e23:PP"})).groupby(["hex", "lens"], as_index=False)[["num", "den"]].sum()
    c23es = _rename23u(_cols(es23u, "hex", "e23", "23", U23))
    for lens, (a, b) in CHANGE.items():
        national[lens] = national[a] - c23es[b].iloc[0]
    national["flip"] = None
    cities_by_district = sorted({c[:5] for c in dmap.values()})
    return {
        **out,
        "national": national,
        "notes": {"districts": dnotes, "names": dossier.notes},
        "stats": {
            "municipalities26": int(sum(1 for m in dossier.munis if m.counted)),
            "notCounted26": [dossier.codes[i] for i, m in enumerate(dossier.munis) if not m.counted],
            "districtCities26": cities_by_district,
            "districtCityNames26": [display_name(ine.set_index("code").name[c]) for c in cities_by_district],
            "districts26": len(dmap),
            "sections23": int(len(t23)),
            "placedVoters23": int(t23[t23.unit.isin(set(pieces23["hex"].sec))].electorate.sum()),
            "electorate23": int(t23.electorate.sum()),
        },
    }
