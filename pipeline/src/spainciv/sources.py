"""Registry of every public source the pipeline reads. Nothing else enters the data path."""

from __future__ import annotations

from dataclasses import dataclass

INE_LICENSE = "Reuse permitted with attribution: \"Fuente: INE\" (INE legal notice)"
INTERIOR_LICENSE = "Reuse permitted with attribution: \"Fuente: Ministerio del Interior\" (Ley 37/2007 and the Ministry's legal notice)"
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
    manual: bool = False  # the publisher blocks scripted downloads: fetch it once in a browser into the cache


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
        _ine_table(
            "ine_censo_anual_68535", 68535,
            "Censo anual de población: población por sexo, edad (grupos quinquenales) y nacionalidad, por municipios",
            "Annual Population Census: population by sex, age (five-year groups) and nationality, by municipality",
        ),
        _ine_table(
            "ine_adrh_fuentes_30825", 30825,
            "Atlas de Distribución de Renta de los Hogares: distribución por fuente de ingresos",
            "Household Income Distribution Atlas: income by source",
        ),
        _ine_table(
            "ine_adrh_umbrales_30829", 30829,
            "Atlas de Distribución de Renta de los Hogares: población por debajo y por encima de umbrales relativos de renta",
            "Household Income Distribution Atlas: population below and above relative income thresholds",
        ),
        Source(
            "ine_censo2021_secciones",
            "https://www.ine.es/censos2021/C2021_Indicadores.csv",
            "C2021_Indicadores.csv",
            "https://www.ine.es/dyngs/INEbase/es/operacion.htm?c=Estadistica_C&cid=1254736176992&menu=resultados&idp=1254735572981",
            "INE",
            INE_LICENSE,
            "Censos de Población y Viviendas 2021: indicadores para secciones censales",
            "Population and Housing Censuses 2021: indicators for census sections",
        ),
        Source(
            "ine_secciones_2021",
            "https://www.ine.es/prodyser/cartografia/seccionado_2021.zip",
            "seccionado_2021.zip",
            "https://www.ine.es/prodyser/cartografia/seccionado_2021.zip",
            "INE",
            INE_LICENSE,
            "Cartografía digitalizada de secciones censales a 1 de enero de 2021",
            "Census-section boundaries at 1 January 2021",
        ),
        Source(
            "ine_secciones_2023",
            "https://www.ine.es/prodyser/cartografia/seccionado_2023.zip",
            "seccionado_2023.zip",
            "https://www.ine.es/prodyser/cartografia/seccionado_2023.zip",
            "INE",
            INE_LICENSE,
            "Cartografía digitalizada de secciones censales a 1 de enero de 2023",
            "Census-section boundaries at 1 January 2023",
        ),
        Source(
            "interior_29n_dossier",
            "https://resultados.29neleccionesgenerales.es/downloads/dossier/pro/es-ES.pdf",
            "es-ES.pdf",
            "https://resultados.29neleccionesgenerales.es/descargas",
            "Ministerio del Interior",
            INTERIOR_LICENSE,
            "Elecciones generales del 29 de noviembre de 2026: informe de resultados provisionales (Congreso y Senado)",
            "General election of 29 November 2026: provisional results report (Congress and Senate)",
            manual=True,
        ),
        Source(
            "interior_congreso_202307_mesa",
            "https://infoelectoral.interior.gob.es/estaticos/docxl/apliextr/02202307_MESA.zip",
            "02202307_MESA.zip",
            "https://infoelectoral.interior.gob.es/es/elecciones-celebradas/area-de-descargas/",
            "Ministerio del Interior",
            INTERIOR_LICENSE,
            "Elecciones al Congreso de 23 de julio de 2023: resultados por mesa electoral",
            "Congress election of 23 July 2023: results by polling station",
            manual=True,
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
