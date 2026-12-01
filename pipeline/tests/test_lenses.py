import math

import pandas as pd
import pytest

from spainciv.allocate import aggregate
from spainciv.lenses import (
    LENSES,
    check_unmatched,
    finalize,
    municipal_terms,
    municipal_values,
    section_terms,
)

IND = {
    "income": "Renta neta media por persona",
    "pop": "Población",
    "age": "Edad media de la población",
    "hh": "Tamaño medio del hogar",
    "single": "Porcentaje de hogares unipersonales",
    "spanish": "Porcentaje de población española",
    "gross": "Renta bruta media por persona",
    "wages": "Fuente de ingreso: salario",
    "low": "Población con ingresos por unidad de consumo por debajo 60% de la mediana",
}


def adrh(rows):
    """rows: (level, code, indicator_key, value)."""
    return pd.DataFrame(
        [(lv, code, IND[k], float("nan") if v is None else float(v)) for lv, code, k, v in rows],
        columns=["level", "code", "indicator", "value"],
    )


def one_hex(secs):
    return pd.DataFrame({"unit": secs, "hex": "H", "w": 1.0})


def hex_value(terms, weights, lens):
    agg = aggregate(terms.rename(columns={"sec": "unit"}), weights)
    out = finalize(agg, key="hex")
    row = out[(out.hex == "H") & (out.lens == lens)]
    return None if row.empty else row.value.iloc[0]


SEC_MUN = pd.Series({"0100101001": "01001", "0100101002": "01001"})


def test_ratio_of_sums_not_mean_of_means():
    df = adrh([
        ("sec", "0100101001", "pop", 100), ("sec", "0100101001", "income", 10_000),
        ("sec", "0100101002", "pop", 300), ("sec", "0100101002", "income", 30_000),
        ("mun", "01001", "income", 25_000), ("mun", "01001", "pop", 400),
    ])
    terms = section_terms(df, SEC_MUN)
    assert hex_value(terms, one_hex(list(SEC_MUN.index)), "income") == pytest.approx(25_000)


def test_hhsize_uses_households():
    df = adrh([
        ("sec", "0100101001", "pop", 100), ("sec", "0100101001", "hh", 2.0), ("sec", "0100101001", "single", 50),
        ("sec", "0100101002", "pop", 300), ("sec", "0100101002", "hh", 3.0), ("sec", "0100101002", "single", 20),
    ])
    terms = section_terms(df, SEC_MUN)
    w = one_hex(list(SEC_MUN.index))
    assert hex_value(terms, w, "hhsize") == pytest.approx(400 / 150)  # 50 + 100 households
    assert hex_value(terms, w, "single") == pytest.approx((50 * 50 + 20 * 100) / 150)


def test_section_missing_value_uses_municipality():
    df = adrh([
        ("sec", "0100101001", "pop", 100), ("sec", "0100101001", "age", None),
        ("mun", "01001", "age", 44.0),
    ])
    terms = section_terms(df, SEC_MUN)
    row = terms[(terms.sec == "0100101001") & (terms.lens == "age")].iloc[0]
    assert row.imputed
    assert row.num / row.den == pytest.approx(44.0)


def test_missing_everywhere_is_null():
    df = adrh([("sec", "0100101001", "pop", 100), ("sec", "0100101001", "age", None), ("mun", "01001", "age", None)])
    terms = section_terms(df, SEC_MUN)
    assert terms[terms.lens == "age"].empty
    assert hex_value(terms, one_hex(["0100101001"]), "age") is None


def test_foreign_is_complement_of_spanish():
    df = adrh([("sec", "0100101001", "pop", 200), ("sec", "0100101001", "spanish", 87.5), ("mun", "01001", "spanish", 90.0)])
    terms = section_terms(df, SEC_MUN)
    assert hex_value(terms, one_hex(["0100101001"]), "foreign") == pytest.approx(12.5)
    mv = municipal_values(df)
    assert mv[(mv.mun == "01001") & (mv.lens == "foreign")].value.iloc[0] == pytest.approx(10.0)


def test_change_excludes_new_municipalities():
    padron = pd.DataFrame(
        {"name": ["Old", "New"], "2015": pd.array([1000, None], dtype="Int64"), "2025": pd.array([900, 500], dtype="Int64")},
        index=pd.Index(["01001", "04904"], name="code"),
    )
    land = pd.Series({"01001": 10.0, "04904": 5.0})
    terms = municipal_terms(padron, land)
    change = terms[terms.lens == "change"]
    assert change.unit.tolist() == ["01001"]
    assert change.num.iloc[0] / change.den.iloc[0] * 100 == pytest.approx(-10.0)
    dens = terms[terms.lens == "density"].set_index("unit")
    assert dens.num["04904"] == 500  # new municipality still counts for density


def test_unmatched_codes_have_no_population():
    padron = pd.DataFrame(
        {"name": ["Gone", "Here"], "2025": pd.array([None, 10], dtype="Int64")},
        index=pd.Index(["15026", "01001"], name="code"),
    )
    assert check_unmatched(padron, {"01001"}) == ["15026"]
    padron.loc["15026", "2025"] = 42
    with pytest.raises(ValueError, match="15026"):
        check_unmatched(padron, {"01001"})


def test_income_source_share_is_weighted_by_gross_income():
    """A place's wage share is wage euros over all euros, not the mean of its sections' shares."""
    df = adrh([
        ("sec", "0100101001", "pop", 100), ("sec", "0100101001", "gross", 10_000), ("sec", "0100101001", "wages", 80),
        ("sec", "0100101002", "pop", 100), ("sec", "0100101002", "gross", 30_000), ("sec", "0100101002", "wages", 40),
    ])
    terms = section_terms(df, SEC_MUN)
    # euros: 1.0M at 80% + 3.0M at 40% = 2.0M of 4.0M
    assert hex_value(terms, one_hex(list(SEC_MUN.index)), "wages") == pytest.approx(50.0)


def test_income_source_share_needs_gross_income():
    df = adrh([("sec", "0100101001", "pop", 100), ("sec", "0100101001", "wages", 80), ("mun", "01001", "wages", 70)])
    terms = section_terms(df, SEC_MUN)
    assert terms[terms.lens == "wages"].empty


def test_low_income_share_is_weighted_by_people():
    df = adrh([
        ("sec", "0100101001", "pop", 100), ("sec", "0100101001", "low", 10),
        ("sec", "0100101002", "pop", 300), ("sec", "0100101002", "low", 30),
    ])
    terms = section_terms(df, SEC_MUN)
    assert hex_value(terms, one_hex(list(SEC_MUN.index)), "poverty") == pytest.approx(25.0)
    mv = municipal_values(adrh([("mun", "01001", "low", 22.5)]))
    assert mv[(mv.mun == "01001") & (mv.lens == "poverty")].value.iloc[0] == pytest.approx(22.5)


def test_every_lens_is_defined_once_with_sources():
    ids = [l.id for l in LENSES]
    assert len(ids) == len(set(ids)) == 48
    assert all(l.sources for l in LENSES)
    assert {l.group for l in LENSES} == {"people", "economy", "work", "households", "housing", "vote26", "vote23", "swing", "land"}
    assert {l.id for l in LENSES if l.scale == "categorical"} == {"win26", "win23", "flip"}
    assert {l.id for l in LENSES if l.year == 2021 and l.level == "sec"} == {
        "unemployment", "employment", "tertiary", "bornabroad", "nonmain", "renting",
        "women", "dependency", "ageing", "students", "retired", "bighh", "divorced", "widowed"}
    assert {l.id for l in LENSES if l.level == "dem"} == {"elevation", "slope"}
    assert math.isclose(next(l for l in LENSES if l.id == "change").factor, 100.0)
