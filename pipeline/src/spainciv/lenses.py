"""Lens definitions and their additive terms.

Every lens is num / den x factor, where num and den are additive (people,
households, euros, people-years). Places are always valued as sum(num) /
sum(den) over their parts, never as an average of averages. Gini is the one
non-additive exception: it is spread as Gini x population, so a hex shows the
population-weighted mean of section Ginis. The UI says so.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

POP = "Población"
HH_SIZE = "Tamaño medio del hogar"
GROSS = "Renta bruta media por persona"
DEMO, RENTA, GINI, PADRON, SECC = (
    "ine_adrh_demo_30832", "ine_adrh_renta_30824", "ine_adrh_gini_37677", "ine_padron_29005", "ine_secciones_2025",
)
FUENTES, UMBRALES = "ine_adrh_fuentes_30825", "ine_adrh_umbrales_30829"
CENSO, SECC21 = "ine_censo2021_secciones", "ine_secciones_2021"
VOTE26, VOTE23, SECC23 = "interior_29n_dossier", "interior_congreso_202307_mesa", "ine_secciones_2023"
CAP = "ine_censo_anual_68535"
DEM = "copernicus_dem_glo90"


@dataclass(frozen=True)
class LensDef:
    id: str
    group: str
    unit: str
    scale: str  # 'log' | 'linear' | 'diverging' | 'categorical' (a party id, shaded by its margin)
    decimals: int
    level: str  # finest data: 'sec' | 'mun' (2026 votes: municipality, or district in some cities) | 'dem' (elevation pixels)
    year: int
    sources: tuple[str, ...]
    indicator: str | None = None  # ADRH indicator name; None for lenses not read from the income atlas
    weight: str = "pop"  # ADRH lenses: 'pop' (people) | 'hh' (households) | 'gross' (euros of gross income)
    complement: bool = False  # value = 100 - indicator
    factor: float = 1.0


LENSES: list[LensDef] = [
    LensDef("density", "people", "per_km2", "log", 0, "mun", 2025, (PADRON, SECC)),
    LensDef("change", "people", "pct", "diverging", 1, "mun", 2025, (PADRON,), factor=100.0),
    LensDef("age", "people", "years", "linear", 1, "sec", 2024, (DEMO,), "Edad media de la población"),
    LensDef("over65", "people", "pct", "linear", 1, "sec", 2024, (DEMO,), "Porcentaje de población de 65 y más años"),
    LensDef("under18", "people", "pct", "linear", 1, "sec", 2024, (DEMO,), "Porcentaje de población menor de 18 años"),
    LensDef("foreign", "people", "pct", "linear", 1, "sec", 2024, (DEMO,), "Porcentaje de población española", complement=True),
    LensDef("bornabroad", "people", "pct", "linear", 1, "sec", 2021, (CENSO, SECC21), factor=100.0),
    LensDef("women", "people", "pct", "linear", 1, "sec", 2021, (CENSO, SECC21), factor=100.0),
    LensDef("dependency", "people", "per100", "linear", 1, "sec", 2021, (CENSO, SECC21), factor=100.0),
    LensDef("ageing", "people", "per100", "log", 0, "sec", 2021, (CENSO, SECC21), factor=100.0),
    LensDef("masc", "people", "per100", "log", 0, "mun", 2026, (CAP, SECC), factor=100.0),
    LensDef("income", "economy", "eur", "linear", 0, "sec", 2024, (RENTA, DEMO), "Renta neta media por persona"),
    LensDef("gini", "economy", "index", "linear", 1, "sec", 2024, (GINI, DEMO), "Índice de Gini"),
    LensDef("poverty", "economy", "pct", "linear", 1, "sec", 2024, (UMBRALES, DEMO),
            "Población con ingresos por unidad de consumo por debajo 60% de la mediana"),
    LensDef("wages", "economy", "pct", "linear", 1, "sec", 2024, (FUENTES, RENTA, DEMO), "Fuente de ingreso: salario", weight="gross"),
    LensDef("pensions", "economy", "pct", "linear", 1, "sec", 2024, (FUENTES, RENTA, DEMO), "Fuente de ingreso: pensiones", weight="gross"),
    LensDef("unempben", "economy", "pct", "linear", 1, "sec", 2024, (FUENTES, RENTA, DEMO),
            "Fuente de ingreso: prestaciones por desempleo", weight="gross"),
    LensDef("unemployment", "work", "pct", "linear", 1, "sec", 2021, (CENSO, SECC21), factor=100.0),
    LensDef("employment", "work", "pct", "linear", 1, "sec", 2021, (CENSO, SECC21), factor=100.0),
    LensDef("tertiary", "work", "pct", "linear", 1, "sec", 2021, (CENSO, SECC21), factor=100.0),
    LensDef("students", "work", "pct", "linear", 1, "sec", 2021, (CENSO, SECC21), factor=100.0),
    LensDef("retired", "work", "pct", "linear", 1, "sec", 2021, (CENSO, SECC21), factor=100.0),
    LensDef("hhsize", "households", "people", "linear", 2, "sec", 2024, (DEMO,), HH_SIZE),
    LensDef("single", "households", "pct", "linear", 1, "sec", 2024, (DEMO,), "Porcentaje de hogares unipersonales", weight="hh"),
    LensDef("bighh", "households", "pct", "linear", 1, "sec", 2021, (CENSO, SECC21), factor=100.0),
    LensDef("divorced", "households", "pct", "linear", 1, "sec", 2021, (CENSO, SECC21), factor=100.0),
    LensDef("widowed", "households", "pct", "linear", 1, "sec", 2021, (CENSO, SECC21), factor=100.0),
    LensDef("nonmain", "housing", "pct", "linear", 1, "sec", 2021, (CENSO, SECC21), factor=100.0),
    LensDef("renting", "housing", "pct", "linear", 1, "sec", 2021, (CENSO, SECC21), factor=100.0),
    LensDef("win26", "vote26", "party", "categorical", 1, "mun", 2026, (VOTE26, SECC)),
    LensDef("turnout26", "vote26", "pct", "linear", 1, "mun", 2026, (VOTE26, SECC)),
    LensDef("pp26", "vote26", "pct", "linear", 1, "mun", 2026, (VOTE26, SECC)),
    LensDef("psoe26", "vote26", "pct", "linear", 1, "mun", 2026, (VOTE26, SECC)),
    LensDef("vox26", "vote26", "pct", "linear", 1, "mun", 2026, (VOTE26, SECC)),
    LensDef("fa26", "vote26", "pct", "linear", 1, "mun", 2026, (VOTE26, SECC)),
    LensDef("win23", "vote23", "party", "categorical", 1, "sec", 2023, (VOTE23, SECC23)),
    LensDef("turnout23", "vote23", "pct", "linear", 1, "sec", 2023, (VOTE23, SECC23)),
    LensDef("pp23", "vote23", "pct", "linear", 1, "sec", 2023, (VOTE23, SECC23)),
    LensDef("psoe23", "vote23", "pct", "linear", 1, "sec", 2023, (VOTE23, SECC23)),
    LensDef("vox23", "vote23", "pct", "linear", 1, "sec", 2023, (VOTE23, SECC23)),
    LensDef("sumar23", "vote23", "pct", "linear", 1, "sec", 2023, (VOTE23, SECC23)),
    LensDef("flip", "swing", "party", "categorical", 1, "mun", 2026, (VOTE26, VOTE23)),
    LensDef("dturnout", "swing", "pts", "diverging", 1, "mun", 2026, (VOTE26, VOTE23)),
    LensDef("dpp", "swing", "pts", "diverging", 1, "mun", 2026, (VOTE26, VOTE23)),
    LensDef("dpsoe", "swing", "pts", "diverging", 1, "mun", 2026, (VOTE26, VOTE23)),
    LensDef("dvox", "swing", "pts", "diverging", 1, "mun", 2026, (VOTE26, VOTE23)),
    LensDef("elevation", "land", "m", "linear", 0, "dem", 2021, (DEM,)),
    LensDef("slope", "land", "pct", "linear", 1, "dem", 2021, (DEM,)),
]
BY_ID = {l.id: l for l in LENSES}
ADRH_LENSES = [l for l in LENSES if l.indicator]
CENSUS_LENSES = [l for l in LENSES if CENSO in l.sources]
VOTE_LENSES = [l for l in LENSES if l.group in ("vote26", "vote23", "swing")]
ADRH_INDICATORS = {POP, HH_SIZE, GROSS} | {l.indicator for l in ADRH_LENSES}


def _wide(adrh: pd.DataFrame, level: str) -> pd.DataFrame:
    sub = adrh[adrh.level == level]
    wide = sub.pivot_table(index="code", columns="indicator", values="value", aggfunc="first", dropna=False)
    return wide.reindex(columns=sorted(ADRH_INDICATORS))


def _terms(values: pd.DataFrame, imputed: pd.DataFrame, unit: str) -> pd.DataFrame:
    """values/imputed: wide frames indexed by unit code. Returns long additive terms."""
    pop = values[POP]
    weights = {"pop": pop, "hh": pop / values[HH_SIZE].where(values[HH_SIZE] > 0), "gross": pop * values[GROSS]}
    needs = {"pop": None, "hh": HH_SIZE, "gross": GROSS}  # the indicator each weight is built from, besides population
    out = []
    for lens in ADRH_LENSES:
        v = values[lens.indicator]
        if lens.id == "hhsize":
            num, den = pop, weights["hh"]
        else:
            if lens.complement:
                v = 100.0 - v
            weight = weights[lens.weight]
            num, den = v * weight, weight
        extra = HH_SIZE if lens.id == "hhsize" else needs[lens.weight]
        imp = imputed[lens.indicator] | imputed[extra] if extra else imputed[lens.indicator]
        df = pd.DataFrame({unit: values.index, "lens": lens.id, "num": num.values, "den": den.values, "imputed": imp.values})
        out.append(df[df.num.notna() & df.den.notna() & (df.den > 0)])
    return pd.concat(out, ignore_index=True)


def section_terms(adrh: pd.DataFrame, sec_mun: pd.Series) -> pd.DataFrame:
    """Section-level terms; a missing section value is imputed from its municipality."""
    sec = _wide(adrh, "sec").reindex(sec_mun.index)
    mun = _wide(adrh, "mun").reindex(sec_mun.values)
    mun.index = sec_mun.index
    imputed = sec.isna() & mun.notna()
    imputed[POP] = False  # population is never imputed: a section without it carries no weight
    filled = sec.fillna(mun.where(imputed))
    return _terms(filled, imputed, "sec")


def municipal_adrh_terms(adrh: pd.DataFrame) -> pd.DataFrame:
    mun = _wide(adrh, "mun")
    return _terms(mun, pd.DataFrame(False, index=mun.index, columns=mun.columns), "unit")


def municipal_values(adrh: pd.DataFrame) -> pd.DataFrame:
    """Published municipal values for section lenses: DataFrame[mun, lens, value]."""
    return published_values(adrh, "mun").rename(columns={"code": "mun"})


def published_values(adrh: pd.DataFrame, level: str) -> pd.DataFrame:
    """Published values for income-atlas lenses at 'mun' or 'dis' level: DataFrame[code, lens, value]."""
    mun = _wide(adrh, level)
    out = []
    for lens in ADRH_LENSES:
        v = mun[lens.indicator]
        if lens.complement:
            v = 100.0 - v
        out.append(pd.DataFrame({"code": mun.index, "lens": lens.id, "value": v.values}))
    df = pd.concat(out, ignore_index=True)
    return df[df.value.notna()].reset_index(drop=True)


def municipal_terms(padron: pd.DataFrame, land_km2: pd.Series) -> pd.DataFrame:
    """Padrón lenses per municipality: density (pop / land) and change 2015-2025."""
    p = padron.reindex(land_km2.index)
    p25 = p["2025"].astype("Float64")
    dens = pd.DataFrame({"unit": p.index, "lens": "density", "num": p25.values, "den": land_km2.values})
    out = [dens[dens.num.notna()]]
    if "2015" in p:
        p15 = p["2015"].astype("Float64")
        ok = p15.notna() & p25.notna() & (p15 > 0)
        out.append(pd.DataFrame({"unit": p.index[ok], "lens": "change", "num": (p25 - p15)[ok].values, "den": p15[ok].values}))
    df = pd.concat(out, ignore_index=True)
    df["num"] = df.num.astype(float)
    df["den"] = df.den.astype(float)
    return df


def check_unmatched(padron: pd.DataFrame, geo_codes: set[str]) -> list[str]:
    """Padrón codes absent from the geometry. Fails if any of them still has 2025 population."""
    missing = [c for c in padron.index if c not in geo_codes]
    with_pop = [c for c in missing if pd.notna(padron.loc[c, "2025"]) and padron.loc[c, "2025"] > 0]
    if with_pop:
        raise ValueError(f"municipalities with 2025 population but no geometry: {with_pop}")
    return missing


def finalize(agg: pd.DataFrame, key: str) -> pd.DataFrame:
    """[key, lens, num, den] -> [key, lens, value], dropping places without data."""
    factor = agg.lens.map({l.id: l.factor for l in LENSES}).fillna(1.0)
    ok = agg.den.notna() & (agg.den > 0) & agg.num.notna()
    value = np.where(ok, agg.num / agg.den.where(ok, 1.0) * factor, np.nan)
    out = pd.DataFrame({key: agg[key].values, "lens": agg.lens.values, "value": value})
    return out[out.value.notna()].reset_index(drop=True)
