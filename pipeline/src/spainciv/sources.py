"""Registry of every public source the pipeline reads. Nothing else enters the data path."""

from __future__ import annotations

from dataclasses import dataclass

INE_LICENSE = "Reuse permitted with attribution: \"Fuente: INE\" (INE legal notice)"
INE_CSV = "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{t}.csv"
INE_TABLE = "https://www.ine.es/jaxiT3/Tabla.htm?t={t}"


@dataclass(frozen=True)
class Source:
    id: str
    url: str
    filename: str
    page: str
    publisher: str
    license: str
    title_es: str
    title_en: str


def _ine_table(id_: str, t: int, es: str, en: str) -> Source:
    return Source(id_, INE_CSV.format(t=t), f"{t}.csv", INE_TABLE.format(t=t), "INE", INE_LICENSE, es, en)


SOURCES: dict[str, Source] = {
    s.id: s
    for s in [
        _ine_table(
            "ine_padron_29005", 29005,
            "Cifras oficiales de población de los municipios españoles (Revisión del Padrón Municipal)",
            "Official population figures of Spanish municipalities (Municipal Register)",
        ),
        _ine_table(
            "ine_adrh_renta_30824", 30824,
            "Atlas de Distribución de Renta de los Hogares: indicadores de renta media y mediana",
            "Household Income Distribution Atlas: mean and median income indicators",
        ),
        _ine_table(
            "ine_adrh_demo_30832", 30832,
            "Atlas de Distribución de Renta de los Hogares: indicadores demográficos",
            "Household Income Distribution Atlas: demographic indicators",
        ),
        _ine_table(
            "ine_adrh_gini_37677", 37677,
            "Atlas de Distribución de Renta de los Hogares: índice de Gini y distribución P80/P20",
            "Household Income Distribution Atlas: Gini index and P80/P20 ratio",
        ),
        Source(
            "ine_secciones_2025",
            "https://www.ine.es/prodyser/cartografia/seccionado_2025.zip",
            "seccionado_2025.zip",
            "https://www.ine.es/prodyser/cartografia/seccionado_2025.zip",
            "INE",
            INE_LICENSE,
            "Cartografía digitalizada de secciones censales a 1 de enero de 2025",
            "Census-section boundaries at 1 January 2025",
        ),
    ]
}
