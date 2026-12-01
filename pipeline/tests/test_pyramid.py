"""Population pyramids from the annual census (INE table 68535)."""

import pandas as pd

from spainciv.pyramid import AGES, pyramid_arrays, read_pyramids, young_sex_terms


def test_read_keeps_one_year_the_four_parts_and_every_age(tmp_path):
    p = tmp_path / "t.csv"
    lines = ["\ufeffTotal Nacional;Provincias;Municipios;Sexo;Edad;Nacionalidad;Periodo;Total"]
    lines += ["Total Nacional;;;Total;Todas las edades;Total;2026;49.618.622"]  # Spain: skipped
    for sex in ("Hombres", "Mujeres", "Total"):
        for nat in ("Española", "Extranjera", "Total"):
            lines.append(f"Total Nacional;42 Soria;42003 Adradas;{sex};De 20 a 24 años;{nat};2026;3")
            lines.append(f"Total Nacional;42 Soria;42003 Adradas;{sex};100 y más años;{nat};2026;1")
            lines.append(f"Total Nacional;42 Soria;42003 Adradas;{sex};Todas las edades;{nat};2026;70")
            lines.append(f"Total Nacional;42 Soria;42003 Adradas;{sex};De 20 a 24 años;{nat};2025;9")
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    df = read_pyramids(p, "2026")
    assert set(df.code) == {"42003"} and set(df.part) == {0, 1, 2, 3}  # men/women x Spanish/foreign; totals dropped
    assert set(df.age) == {AGES.index("20-24"), AGES.index("100+")}
    a = pyramid_arrays(df)["42003"]
    assert len(a) == 4 * len(AGES) and sum(a) == 4 * (3 + 1)


def test_men_per_100_women_aged_20_to_39():
    df = pd.DataFrame({"code": ["X"] * 4, "part": [0, 1, 2, 3], "age": [AGES.index("25-29")] * 4, "people": [60, 10, 40, 10]})
    t = young_sex_terms(df).iloc[0]
    assert (t.lens, t.num, t.den) == ("masc", 70, 50)
    old = pd.DataFrame({"code": ["Y", "Y"], "part": [0, 2], "age": [AGES.index("70-74")] * 2, "people": [5, 9]})
    assert young_sex_terms(old).empty  # no women aged 20-39: no value, never infinity
