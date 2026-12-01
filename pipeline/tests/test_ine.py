import pytest

from spainciv.ine import parse_number, read_adrh, read_padron, split_code


@pytest.mark.parametrize(
    "raw, expected",
    [("3.506.730", 3506730.0), ("40,8", 40.8), ("17.698", 17698.0), ("27,2", 27.2), ("0", 0.0), ("-1,5", -1.5)],
)
def test_parse_number(raw, expected):
    assert parse_number(raw) == expected


@pytest.mark.parametrize("raw", [".", "..", "", " ", "\"\""])
def test_parse_number_suppressed(raw):
    assert parse_number(raw) is None


def test_split_code():
    assert split_code("28079 Madrid") == ("28079", "Madrid")
    assert split_code("0100101001 Alegría-Dulantzi sección 01001") == ("0100101001", "Alegría-Dulantzi sección 01001")


def test_read_adrh_levels_and_year(tmp_path):
    p = tmp_path / "t.csv"
    p.write_text(
        "﻿Municipios;Distritos;Secciones;Indicadores demográficos;Periodo;Total\n"
        "01001 Alegría-Dulantzi;;;Población;2024;3.012\n"
        "01001 Alegría-Dulantzi;;;Población;2023;2.950\n"
        "01001 Alegría-Dulantzi;0100101 Alegría-Dulantzi distrito 01;;Población;2024;3.012\n"
        "01001 Alegría-Dulantzi;0100101 Alegría-Dulantzi distrito 01;0100101001 Alegría-Dulantzi sección 01001;Población;2024;1.500\n"
        "01001 Alegría-Dulantzi;0100101 Alegría-Dulantzi distrito 01;0100101002 Alegría-Dulantzi sección 01002;Población;2024;.\n"
        "01001 Alegría-Dulantzi;;;Edad media de la población;2024;41\n",
        encoding="utf-8",
    )
    df = read_adrh(p, year="2024", indicators={"Población"})
    assert set(df.columns) == {"level", "code", "indicator", "value"}
    assert len(df) == 4  # other year and other indicator filtered out
    mun = df[df.level == "mun"].iloc[0]
    assert (mun.code, mun.value) == ("01001", 3012.0)
    secs = df[df.level == "sec"].set_index("code").value
    assert secs["0100101001"] == 1500.0
    assert secs.isna()["0100101002"]  # suppressed stays missing, never 0
    assert df[df.level == "dis"].code.tolist() == ["0100101"]


def test_read_padron_total_only(tmp_path):
    p = tmp_path / "p.csv"
    p.write_text(
        "﻿Municipios;Sexo;Periodo;Total\n"
        "28079 Madrid;Total;2025;3.506.730\n"
        "28079 Madrid;Hombres;2025;1.650.000\n"
        "28079 Madrid;Total;2015;3.141.991\n"
        "04904 Balanegra;Total;2015;\n"
        "04904 Balanegra;Total;2025;3.100\n",
        encoding="utf-8",
    )
    df = read_padron(p, years=("2015", "2025"))
    assert df.loc["28079", "2025"] == 3506730
    assert df.loc["28079", "2015"] == 3141991
    assert df.isna().loc["04904", "2015"]
    assert df.loc["04904", "name"] == "Balanegra"


def test_read_adrh_keeps_only_totals_of_extra_columns(tmp_path):
    """Threshold tables carry a Sexo column before the indicator: only its Total rows are read."""
    p = tmp_path / "u.csv"
    ind = "Población con ingresos por unidad de consumo por debajo 60% de la mediana"
    p.write_text(
        "\ufeffMunicipios;Distritos;Secciones;Sexo;Distribución de la renta por unidad de consumo;Periodo;Total\n"
        f"28079 Madrid;;;Total;{ind};2024;17,4\n"
        f"28079 Madrid;;;Hombres;{ind};2024;16,9\n"
        f"28079 Madrid;;;Mujeres;{ind};2024;17,8\n"
        f"28079 Madrid;;;Total;{ind};2023;18,0\n"
        "28079 Madrid;;;Total;Población con ingresos por unidad de consumo por debajo 40% de la mediana;2024;7,1\n",
        encoding="utf-8",
    )
    df = read_adrh(p, year="2024", indicators={ind})
    assert df.value.tolist() == [17.4]
    assert df.indicator.tolist() == [ind]
