"""Population pyramids per municipality, from INE's Annual Population Census (table 68535).

The table gives, for every municipality and year since 2021, population by sex, five-year
age group and nationality (Spanish / foreign), with nothing suppressed. One year is kept.
The app loads one province's pyramids when a municipality in it is selected.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .export import write_json
from .ine import parse_number, split_code

AGES = ["0-4", "5-9", "10-14", "15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54", "55-59",
        "60-64", "65-69", "70-74", "75-79", "80-84", "85-89", "90-94", "95-99", "100+"]
AGE_OF = {"100 y más años": "100+", **{f"De {a.split('-')[0]} a {a.split('-')[1]} años": a for a in AGES[:-1]}}
# per municipality, four runs of 21 ages: men Spanish, men foreign, women Spanish, women foreign
PARTS = [("Hombres", "Española"), ("Hombres", "Extranjera"), ("Mujeres", "Española"), ("Mujeres", "Extranjera")]
YOUNG = ["20-24", "25-29", "30-34", "35-39"]


def read_pyramids(path: Path, year: str) -> pd.DataFrame:
    """[code, part (0-3), age index (0-20), people] for every municipality in `year`."""
    part_of = {p: i for i, p in enumerate(PARTS)}
    age_ix = {k: AGES.index(v) for k, v in AGE_OF.items()}
    rows = []
    tail = f";{year};"
    with open(path, encoding="utf-8-sig") as f:
        next(f)
        for line in f:
            if tail not in line:
                continue
            _, _, mun, sex, age, nat, period, total = line.rstrip("\n").split(";")
            if not mun or period != year or age not in age_ix or (sex, nat) not in part_of:
                continue
            rows.append((split_code(mun)[0], part_of[(sex, nat)], age_ix[age], parse_number(total)))
    df = pd.DataFrame(rows, columns=["code", "part", "age", "people"])
    df["people"] = df.people.astype(int)
    return df


def pyramid_arrays(df: pd.DataFrame) -> dict[str, list[int]]:
    """code -> 84 counts: [men Spanish x21, men foreign x21, women Spanish x21, women foreign x21]."""
    df = df.assign(i=df.part * len(AGES) + df.age)
    out = {}
    for code, g in df.groupby("code"):
        a = np.zeros(4 * len(AGES), dtype=int)
        a[g.i.values] = g.people.values
        out[code] = a.tolist()
    return out


def young_sex_terms(df: pd.DataFrame) -> pd.DataFrame:
    """Municipal terms [unit, lens, num, den]: men per 100 women aged 20 to 39 ('masc')."""
    young = df[df.age.isin([AGES.index(a) for a in YOUNG])]
    men = young[young.part <= 1].groupby("code").people.sum()
    women = young[young.part >= 2].groupby("code").people.sum()
    both = pd.concat([men.rename("num"), women.rename("den")], axis=1).fillna(0.0)
    both = both[both.den > 0]
    return pd.DataFrame({"unit": both.index, "lens": "masc", "num": both.num.astype(float).values, "den": both.den.astype(float).values})


def write_pyramids(arrays: dict[str, list[int]], out: Path, year: str) -> dict:
    """data/pyramid/{province}.json per province, and Spain's totals; returns a summary for meta."""
    by_prov: dict[str, dict[str, list[int]]] = {}
    for code, a in arrays.items():
        by_prov.setdefault(code[:2], {})[code] = a
    for prov, m in by_prov.items():
        write_json({"year": int(year), "ages": AGES, "m": m}, out / "pyramid" / f"{prov}.json")
    spain = np.sum(np.array(list(arrays.values())), axis=0).tolist()
    return {"year": int(year), "ages": AGES, "spain": spain, "municipalities": len(arrays)}
