"""Readers for INE bulk CSV exports (jaxiT3 csv_bdsc).

Conventions: ';' separator, '.' thousands, ',' decimals, and '.', '..' or empty
for suppressed / not available values. Files are large (up to ~450 MB), so they
are streamed and filtered by year while reading.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

MISSING = {"", ".", "..", '""', "-"}


def parse_number(raw: str) -> float | None:
    s = raw.strip()
    if s in MISSING:
        return None
    return float(s.replace(".", "").replace(",", "."))


def split_code(label: str) -> tuple[str, str]:
    code, _, name = label.strip().partition(" ")
    return code, name


def read_adrh(path: Path, *, year: str, indicators: set[str] | None = None) -> pd.DataFrame:
    """Rows of an ADRH table for one year, at municipality, district and section level.

    Some tables carry breakdown columns (e.g. Sexo) between the places and the
    indicator: only their 'Total' rows are read.

    Returns columns: level ('mun' | 'dis' | 'sec'), code, indicator, value (float or NaN).
    """
    rows: list[tuple[str, str, str, float | None]] = []
    with open(path, encoding="utf-8-sig") as f:
        next(f)  # header
        for line in f:
            mun, dis, sec, *breakdowns, ind, period, total = line.rstrip("\n").split(";")
            if period != year or (indicators is not None and ind not in indicators):
                continue
            if any(b != "Total" for b in breakdowns):
                continue
            if sec:
                level, code = "sec", split_code(sec)[0]
            elif dis:
                level, code = "dis", split_code(dis)[0]
            else:
                level, code = "mun", split_code(mun)[0]
            rows.append((level, code, ind, parse_number(total)))
    df = pd.DataFrame(rows, columns=["level", "code", "indicator", "value"])
    df["value"] = df["value"].astype(float)
    return df


def read_padron(path: Path, *, years: tuple[str, ...]) -> pd.DataFrame:
    """Official municipal population (table 29005), sex = Total.

    Returns a frame indexed by 5-char municipality code with a 'name' column and
    one nullable-integer column per requested year.
    """
    data: dict[str, dict[str, object]] = {}
    with open(path, encoding="utf-8-sig") as f:
        next(f)
        for line in f:
            label, sex, period, total = line.rstrip("\n").split(";")
            if sex != "Total" or period not in years:
                continue
            code, name = split_code(label)
            rec = data.setdefault(code, {"name": name})
            rec[period] = parse_number(total)
    df = pd.DataFrame.from_dict(data, orient="index")
    for y in years:
        if y not in df:
            df[y] = None
        df[y] = df[y].astype("Float64").round().astype("Int64")
    df.index.name = "code"
    return df[["name", *years]]
