"""General elections to the Congress: the 2026 provisional count and the 2023 final count.

2026 comes from the Interior Ministry's provisional-results dossier (PDF), which
lists every municipality: voters, abstention, invalid and blank votes, and votes
per list. It is read with poppler's `pdftotext -layout`, and every figure is
checked by arithmetic before it is used:

- in each municipality, lists + blank + invalid = voters;
- in each province, the municipalities add up to the province page, list by list;
- in Spain, the provinces add up to the national page.

2023 comes from the Ministry's polling-station files (02202307_MESA.zip): fixed
width, one row per polling station (file 09) and per station and list (file 10),
with each station's census-section code.

Neither count includes the votes of residents abroad (CERA), which are not cast
at a polling station, so the two elections compare like with like.
"""

from __future__ import annotations

import difflib
import re
import subprocess
import unicodedata
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

PDFTOTEXT = "pdftotext"
PAIR = re.compile(r"(?<=\s)(\d{1,3}(?:\.\d{3})*|—)\s+(\d+(?:,\d+)?\s?%|—%)")  # '—': not counted
PCT = re.compile(r"\d+(?:,\d+)?\s?%")
FIXED = {"Participación": "voters", "Abstención": "abstention", "Votos nulos": "invalid", "En blanco": "blank"}


def _int(s: str) -> int | None:
    return None if s == "—" else int(s.replace(".", ""))


def pdf_pages(pdf: Path, first: int, last: int) -> list[str]:
    out = subprocess.run([PDFTOTEXT, "-layout", "-f", str(first), "-l", str(last), str(pdf), "-"],
                         check=True, capture_output=True, text=True).stdout
    return out.split("\f")[: last - first + 1]


# ---------------------------------------------------------------- municipal pages

@dataclass
class Municipality:
    ca: str
    province: str
    name: str
    voters: int | None = 0
    abstention: int | None = 0
    invalid: int | None = 0
    blank: int | None = 0
    lists: dict[str, int] = field(default_factory=dict)

    @property
    def counted(self) -> bool:
        return self.voters is not None

    @property
    def electorate(self) -> int:
        return self.voters + self.abstention


HEADER = re.compile(r"España > (.+?) > Municipios de (.+?)\s{2,}")


def _chunks(line: str) -> list[tuple[int, int, str]]:
    """Runs of text separated by 2+ spaces: (start, end, text)."""
    return [(m.start(), m.end(), m.group(0)) for m in re.finditer(r"\S+(?: \S+)*", line)]


def _join(parts: list[str]) -> str:
    """A wrapped list name: 'COMPROMIS-EUPV-' + 'PODEM-ERPV' -> 'COMPROMIS-EUPV-PODEM-ERPV'."""
    out = parts[0].strip()
    for p in parts[1:]:
        out += p.strip() if out.endswith("-") else " " + p.strip()
    return out.strip()


def _blocks(text: str):
    """(ca, province, name_lines, value_rows) per block of a municipal page, in order.

    value_rows are (label, line) pairs. A list name too long for its column wraps: its
    first part sits alone at the left margin and the rest leads the value row below.
    Municipality names never start at the margin (they are centred over their column).
    """
    lines = text.splitlines()
    head = next((i for i, l in enumerate(lines) if HEADER.search(l)), None)
    if head is None:
        return
    ca, prov = HEADER.search(lines[head]).groups()
    names, rows, prefix = [], [], []
    for line in lines[head + 1:]:
        if not line.strip() or line.startswith("Totalizado"):
            continue
        if PAIR.search(line):
            label = _join([*prefix, line[: PAIR.search(line).start()].strip()])
            rows.append((label, line))
            prefix = []
            continue
        if not line[0].isspace():  # the first part of a wrapped list name (also first in a continued block)
            prefix.append(line.strip())
            continue
        if prefix:
            raise ValueError(f"{prov}: wrapped list name {prefix} with no values after it")
        if rows:  # text after value rows: the next block's names (or the page footer)
            yield ca, prov, names, rows
            names, rows = [], []
        names.append(line)
    if prefix:
        raise ValueError(f"{prov}: wrapped list name {prefix} at the end of a page")
    if rows:
        yield ca, prov, names, rows


def parse_municipal_pages(pages: list[str]) -> list[Municipality]:
    """Every municipality on the pages. A block that runs past the end of a page repeats its
    names on the next page and continues with more list rows (no turnout row): those rows
    are added to the municipalities of the block they continue."""
    out: list[Municipality] = []
    last: list[Municipality] = []
    for text in pages:
        for ca, prov, name_lines, rows in _blocks(text):
            spans = [(m.start(1), m.end(2)) for m in PAIR.finditer(rows[0][1])]
            k = len(spans)
            centres = [(a + b) / 2 for a, b in spans]
            names = [[] for _ in range(k)]
            for l in name_lines:
                for a, b, t in _chunks(l):
                    names[min(range(k), key=lambda c: abs(centres[c] - (a + b) / 2))].append(t)
            names = [" ".join(n) for n in names]
            continuation = not any(label == "Participación" for label, _ in rows)
            if continuation:
                if [m.name for m in last] != names or last[0].province != prov:
                    raise ValueError(f"{prov}: rows without a turnout row that continue no block: {names}")
                block = last
            else:
                block = [Municipality(ca, prov, n) for n in names]
                out += block
            for label, r in rows:
                pairs = PAIR.findall(r)
                if len(pairs) != k or not label:
                    raise ValueError(f"{prov}: row {r.strip()[:60]!r} has {len(pairs)} values, expected {k}")
                for m, (votes, _) in zip(block, pairs):
                    if label in FIXED:
                        setattr(m, FIXED[label], _int(votes))
                    elif _int(votes) is None:
                        continue
                    else:
                        if label in m.lists:
                            raise ValueError(f"{prov} / {m.name}: list {label} appears twice")
                        m.lists[label] = _int(votes)
            last = block
    return out


def check_municipality(m: Municipality) -> None:
    if not m.name:
        raise ValueError(f"{m.province}: a municipality without a name")
    if not m.counted:
        if m.lists or any(v is not None for v in (m.abstention, m.invalid, m.blank)):
            raise ValueError(f"{m.province} / {m.name}: not counted, yet has figures")
        return
    total = sum(m.lists.values()) + m.blank + m.invalid
    if total != m.voters:
        raise ValueError(f"{m.province} / {m.name}: lists + blank + invalid = {total}, voters = {m.voters}")


# ---------------------------------------------------------------- province and national pages

AREA = re.compile(r"^(España(?: > .+?)?)\s{2,}Totalizado\s*$")
LIST_ROW = re.compile(r"^\s{3,}(\S.*?)\s{2,}(\d+)\s+(\d{1,3}(?:\.\d{3})*)\s+\d+,\d+ %")


@dataclass
class Area:
    path: str
    lists: dict[str, int] = field(default_factory=dict)
    invalid: int | None = None
    blank: int | None = None
    voters: int | None = None


def parse_area_pages(pages: list[str]) -> list[Area]:
    """Province or national result pages; a table may continue on the next page without a header."""
    out: list[Area] = []
    for text in pages:
        for line in text.splitlines():
            m = AREA.match(line.strip())
            if m:
                out.append(Area(m.group(1)))
                continue
            if not out:
                continue
            a = out[-1]
            r = LIST_ROW.match(line)
            if r and r.start(1) < 40:  # 2026 column only; 2023 lists start far to the right
                a.lists[r.group(1)] = _int(r.group(3))
            elif (v := re.match(r"^\s*Votos nulos\s+[\d,]+ %\s+([\d.]+)", line)) and a.invalid is None:
                a.invalid = _int(v.group(1))
            elif (v := re.match(r"^\s*En blanco\s+[\d,]+ %\s+([\d.]+)", line)) and a.blank is None:
                a.blank = _int(v.group(1))
            elif (v := re.match(r"^2026\s+[\d,]+ %\s+[+-][\d,]+ p\.p\.\s+([\d.]+)", line)) and a.voters is None:
                a.voters = _int(v.group(1))
    return out


# ---------------------------------------------------------------- names -> INE codes

def norm(name: str) -> str:
    """Upper case, no accents, no punctuation; Ñ kept apart from N (Píñar is not Pinar)."""
    s = name.replace("ñ", "ny").replace("Ñ", "NY")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().upper()
    s = re.sub(r"[^A-Z0-9/ ]", " ", s.replace("'", " ").replace("-", " "))
    return " ".join(s.split())


def name_keys(name: str) -> set[str]:
    """Spellings of one place: 'Mudarra, La' / 'MUDARRA (LA)' / 'La Mudarra'; a bilingual 'A/B' also gives A and B."""
    keys = set()
    for part in [name, *name.split("/")]:
        p = part.strip()
        m = re.match(r"^(.*?),\s*(.+)$", p) or re.match(r"^(.*?)\s*\((.+)\)$", p)
        variants = [p] if not m else [p, f"{m.group(1)} ({m.group(2)})", f"{m.group(2)} {m.group(1)}"]
        keys |= {norm(v) for v in variants}
    return keys


ARTICLES = {"EL", "LA", "LOS", "LAS", "O", "A", "OS", "AS", "L", "ES", "SA", "SES", "ELS", "LES"}

# Names that differ in substance between the dossier and INE's register; (province, dossier name) -> INE code.
ALIASES = {
    ("Girona", "PALAMÓS I SANT JOAN"): "17118",  # INE: Palamós
    ("Navarra", "VAL DE GOÑI/GOÑERRI"): "31118",  # INE: Goñi
    ("Navarra", "VALLE DE ELORZ/ELORTZIBAR"): "31088",  # INE: Noáin (Valle de Elorz)/Noain (Elortzibar)
    ("Cáceres", "ALDEHUELA DEL JERTE"): "10016",  # INE: Aldehuela de Jerte
    ("Cáceres", "HIGUERA DE ALBALAT"): "10097",  # INE: Higuera
    ("Pontevedra", "CANGAS DE MORRAZO"): "36008",  # INE: Cangas
}


def _loose(key: str) -> str:
    """A spelling key with Ñ folded into N and leading or trailing articles dropped."""
    words = key.replace("NY", "N").split()
    if words and words[0] in ARTICLES:
        words = words[1:]
    if words and words[-1].strip("()") in ARTICLES:
        words = words[:-1]
    return " ".join(words)


def match_codes(munis: list[Municipality], ine: pd.DataFrame) -> tuple[dict[int, str], list[str]]:
    """(index in `munis` -> 5-digit INE code, notes on the matches that needed a fallback).

    `ine` has columns [code, name, prov_name]. Matched within the province by spelling
    keys, then by loose keys (Ñ/N, articles), then by ALIASES. Each step must lead to
    exactly one code, and no code may be used twice. Anything else raises: no guessing.
    """
    prov_of: dict[str, str] = {}
    exact: dict[tuple[str, str], set[str]] = {}
    loose: dict[tuple[str, str], set[str]] = {}
    for r in ine.itertuples():
        for k in name_keys(r.prov_name):
            prov_of[k] = r.prov_name
        for k in name_keys(r.name):
            exact.setdefault((r.prov_name, k), set()).add(r.code)
            loose.setdefault((r.prov_name, _loose(k)), set()).add(r.code)
    out, notes, missing = {}, [], []
    for i, m in enumerate(munis):
        prov = next((prov_of[k] for k in name_keys(m.province) if k in prov_of), None)
        keys = name_keys(m.name)
        cands = set().union(*[exact.get((prov, k), set()) for k in keys])
        if not cands:
            cands = set().union(*[loose.get((prov, _loose(k)), set()) for k in keys])
            if len(cands) == 1:
                notes.append(f"{m.province} / {m.name} -> {next(iter(cands))} (spelling)")
        if not cands and (m.province, m.name) in ALIASES:
            cands = {ALIASES[(m.province, m.name)]}
            notes.append(f"{m.province} / {m.name} -> {next(iter(cands))} (alias)")
        if len(cands) == 1:
            out[i] = cands.pop()
        else:
            missing.append(f"{m.province} / {m.name} ({len(cands)} candidates)")
    if missing:
        raise ValueError(f"{len(missing)} municipalities not matched to an INE code: {missing[:40]}")
    used = pd.Series(list(out.values()))
    if used.duplicated().any():
        raise ValueError(f"INE codes matched twice: {sorted(set(used[used.duplicated()]))}")
    return out, notes


# ---------------------------------------------------------------- 2023 polling stations

def read_mesas_2023(zip_path: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(stations, votes, lists) from the Ministry's fixed-width files.

    stations: [sec, mun, electorate, blank, invalid, list_votes] per polling station (CERA excluded)
    votes:    [sec, mun, list, votes] per station and list
    lists:    [list, acronym, name, national] where `national` is the list it is counted with nationally
    """
    with zipfile.ZipFile(zip_path) as z:
        def lines(prefix):
            name = next(n for n in z.namelist() if n.startswith(prefix))
            return z.read(name).decode("latin-1").splitlines()

        lst = [(l[8:14], l[14:64].strip(), l[64:214].strip(), l[226:232]) for l in lines("03")]
        lists = pd.DataFrame(lst, columns=["list", "acronym", "name", "national"])
        st = [(l[11:13] + l[13:16] + l[16:18] + l[18:21], l[11:16], int(l[23:30]), int(l[65:72]), int(l[72:79]), int(l[79:86]))
              for l in lines("09") if l[13:16] != "999"]
        stations = pd.DataFrame(st, columns=["sec", "mun", "electorate", "blank", "invalid", "list_votes"])
        vt = [(l[11:13] + l[13:16] + l[16:18] + l[18:21], l[11:16], l[23:29], int(l[29:36]))
              for l in lines("10") if l[13:16] != "999"]
        votes = pd.DataFrame(vt, columns=["sec", "mun", "list", "votes"])
    return stations, votes, lists


# ---------------------------------------------------------------- national lists and parties

# Dossier labels of regional lists -> the national list the Ministry counts them in. Checked by
# `check_national`: with this table every national line on the dossier's Spain page is reproduced exactly.
LIST_2026 = {
    "PSC": "PSOE", "PSdeG-PSOE": "PSOE", "PSE-EE (PSOE)": "PSOE", "PSIB-PSOE": "PSOE", "PSN-PSOE": "PSOE",
    "COMUNS-FRONT AMPLI": "FA", "FRENTE AMPLIO-FRONTE AMPLA": "FA", "FRENTE AMPLIO - FRONTE AMPLA": "FA",
    "CHA-IU-MS-FRENTE AMPLIO": "FA", "FRENTE AMPLIO-FRONTE ZABALA": "FA", "ARAMÉS-EU-MS": "FA",
    "B.N.G.": "BNG", "EH Bildu": "EH BILDU", "F.I.A.": "FIA", "FRENTE OBRERO": "FO", "PAZ,CASA Y TRABAJO": "PODEMOS",
    "PCTC": "PCTE", "PCTG": "PCTE", "ELAK/PCTE": "PCTE", "PCTE/ELAK": "PCTE", "1.ºCAN-CCa": "CCa-1ºCAN",
}
# National lists -> a party id shared by both elections (colours, change). Lists not named keep their acronym.
PARTY_2026 = {
    "UPN-PP": "PP",  # the PP's coalition in Navarra, shown with the PP (as media and ElectoralLab do)
    "EH BILDU": "BILDU", "JxCat": "JUNTS", "ADELANTE ANDALUCÍA": "ADELANTE", "COMPROMIS-EUPV-PODEM-ERPV": "COMPROMIS",
    "EAJ-PNV": "PNV", "CCa-1ºCAN": "CC", "NC-BC, PODEMOS, IU, SUMAR": "NC", "TERUEL EXISTE": "TE",
}
PARTY_2023 = {
    "JxCAT - JUNTS": "JUNTS", "EH Bildu": "BILDU", "EAJ-PNV": "PNV", "B.N.G.": "BNG", "CCa": "CC", "U.P.N.": "UPN",
    "CUP-PR": "CUP", "NC-bc": "NC", "EXISTE": "TE",
}


def party_2026(label: str) -> str:
    national = LIST_2026.get(label, label)
    return PARTY_2026.get(national, national)


def check_provinces(munis: list[Municipality], areas: list[Area]) -> None:
    provs = {a.path.split(" > ")[-1]: a for a in areas if a.path.count(" > ") == 2}
    key = {k: p for p in provs for k in name_keys(p)}
    sums: dict[str, dict] = {}
    for m in munis:
        if not m.counted:
            continue
        s = sums.setdefault(m.province, {"lists": {}, "voters": 0, "invalid": 0, "blank": 0})
        for l, v in m.lists.items():
            s["lists"][l] = s["lists"].get(l, 0) + v
        for f in ("voters", "invalid", "blank"):
            s[f] += getattr(m, f)
    if len(sums) != len(provs):
        raise ValueError(f"{len(sums)} provinces in the municipal pages, {len(provs)} province pages")
    for prov, s in sums.items():
        a = provs[next(key[k] for k in name_keys(prov) if k in key)]
        if s["lists"] != a.lists or any(s[f] != getattr(a, f) for f in ("voters", "invalid", "blank")):
            raise ValueError(f"{prov}: municipalities do not add up to the province page")


def check_national(munis: list[Municipality], national: Area) -> None:
    tot: dict[str, int] = {}
    for m in munis:
        for l, v in m.lists.items():
            n = LIST_2026.get(l, l)
            tot[n] = tot.get(n, 0) + v
    if tot != national.lists:
        diff = {k: (tot.get(k), national.lists.get(k)) for k in set(tot) | set(national.lists) if tot.get(k) != national.lists.get(k)}
        raise ValueError(f"national lists do not add up: {diff}")
    if sum(m.voters for m in munis if m.counted) != national.voters:
        raise ValueError("national voters do not add up")


def page_ranges(pdf: Path) -> dict[str, tuple[int, int]]:
    """Congress pages from the dossier's index: Spain/regions/provinces, and municipalities."""
    idx = "\n".join(pdf_pages(pdf, 2, 3))
    num = lambda pat: int(re.search(pat + r"\s+(\d+)", idx).group(1))  # noqa: E731 - first match is the Congress one
    spain, first_mun, senate = num("Resultados España"), num("Resultados Municipios Andalucía"), num(r"\n\s*Senado")
    return {"areas": (spain, first_mun - 1), "municipalities": (first_mun, senate - 1)}


@dataclass
class Dossier:
    munis: list[Municipality]
    districts: list[Municipality]
    codes: dict[int, str]
    national: Area
    notes: list[str]


def read_dossier(pdf: Path, ine: pd.DataFrame) -> Dossier:
    """Every municipality of the 2026 provisional count, matched to INE codes and checked by arithmetic."""
    r = page_ranges(pdf)
    allm = parse_municipal_pages(pdf_pages(pdf, *r["municipalities"]))
    for m in allm:
        check_municipality(m)
    munis = [m for m in allm if not m.name.startswith("Distritos de ")]
    districts = [m for m in allm if m.name.startswith("Distritos de ")]
    areas = parse_area_pages(pdf_pages(pdf, *r["areas"]))
    check_provinces(munis, areas)
    check_national(munis, areas[0])
    codes, notes = match_codes(munis, ine)
    return Dossier(munis, districts, codes, areas[0], notes)


def _dkey(name: str) -> set[str]:
    stop = {"DISTRITO", "DE", "DEL", "LA", "EL", "LES", "L", "LOS", "LAS", "Y", "I"}
    return {w for w in norm(name.replace("-", " ").replace("/", " ")).split() if w not in stop}


def _name_sim(a: str, b: str) -> float:
    """Shared words, or character similarity for spelling variants (Rekalde / Errekalde)."""
    ka, kb = _dkey(a), _dkey(b)
    words = len(ka & kb) / max(1, len(ka | kb))
    chars = difflib.SequenceMatcher(None, " ".join(sorted(ka)), " ".join(sorted(kb))).ratio()
    return max(words, chars if chars >= 0.8 else 0.0)


def match_districts(d: Dossier, ours: pd.DataFrame, electorate23: pd.Series,
                    band: tuple[float, float] = (0.8, 1.25), min_sim: float = 0.5) -> tuple[dict[int, str], list[str]]:
    """Dossier city districts -> 7-digit census-district codes, city by city, all or nothing.

    ours: [code, name, mun] of our named districts. Pairs are taken one-to-one, strongest name
    match first. A city is used only if every one of its districts pairs with a name similarity
    of at least `min_sim` and a 2026 electorate within `band` of the 2023 electorate of that
    census district, which catches swapped names.
    """
    city_code = {(m.province, m.name): d.codes[i] for i, m in enumerate(d.munis)}
    out, notes = {}, []
    by_city: dict[tuple[str, str], list[int]] = {}
    for j, m in enumerate(d.districts):
        rest = m.name[len("Distritos de "):]
        city = next((n for (p, n) in city_code if p == m.province and rest.startswith(n + " ")), None)
        by_city.setdefault((m.province, city), []).append(j)
    for (prov, city), js in by_city.items():
        code = city_code.get((prov, city))
        cand = ours[(ours.mun == code) & ours.name.notna()]
        names = {j: d.districts[j].name[len("Distritos de ") + len(city) + 1:] for j in js}
        scored = sorted(((_name_sim(names[j], r.name), j, r.code) for j in js for r in cand.itertuples()), reverse=True)
        pairs, used = {}, set()
        for sim, j, c in scored:
            if j not in pairs and c not in used and sim >= min_sim:
                pairs[j] = c
                used.add(c)
        ratio = {j: d.districts[j].electorate / electorate23[c] if c in electorate23.index else 0.0 for j, c in pairs.items()}
        off = [names[j] for j, r in ratio.items() if not band[0] <= r <= band[1]]
        if len(pairs) == len(js) and not off:
            out.update(pairs)
            notes.append(f"{city}: {len(js)} districts (electorate 2026/2023 between "
                         f"{min(ratio.values()):.2f} and {max(ratio.values()):.2f})")
        else:
            notes.append(f"{city}: by municipality ({len(pairs)} of {len(js)} districts paired; electorate off in {off[:3]})")
    return out, notes


# ---------------------------------------------------------------- vote tables and terms

def tables_2026(d: Dossier, district_codes: dict[int, str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(votes [unit, party, votes], totals [unit, electorate, voters, invalid, blank]) per municipality
    (5-digit code) and per paired city district (7-digit code)."""
    v, t = [], []
    entries = [(d.codes[i], m) for i, m in enumerate(d.munis)] + [(c, d.districts[j]) for j, c in district_codes.items()]
    for unit, m in entries:
        if not m.counted:
            continue
        t.append((unit, m.electorate, m.voters, m.invalid, m.blank))
        for l, n in m.lists.items():
            v.append((unit, party_2026(l), n))
    votes = pd.DataFrame(v, columns=["unit", "party", "votes"]).groupby(["unit", "party"], as_index=False).votes.sum()
    return votes, pd.DataFrame(t, columns=["unit", "electorate", "voters", "invalid", "blank"])


def tables_2023(zip_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(votes [unit=sec, party, votes], totals [unit=sec, electorate, voters, invalid, blank]) per 2023 section."""
    stations, votes, lists = read_mesas_2023(zip_path)
    acronym = lists.set_index("list").acronym
    national = lists.set_index("list").national.map(acronym)
    votes["party"] = votes.list.map(national).map(lambda a: PARTY_2023.get(a, a))
    if votes.party.isna().any():
        raise ValueError(f"lists without a national list: {sorted(votes[votes.party.isna()].list.unique())[:10]}")
    v = votes.groupby(["sec", "party"], as_index=False).votes.sum().rename(columns={"sec": "unit"})
    stations["voters"] = stations.blank + stations.invalid + stations.list_votes
    t = stations.groupby("sec", as_index=False)[["electorate", "voters", "invalid", "blank"]].sum().rename(columns={"sec": "unit"})
    return v, t


def vote_terms(votes: pd.DataFrame, totals: pd.DataFrame, tag: str) -> pd.DataFrame:
    """Additive terms [unit, lens, num, den].

    '{tag}:turnout' = voters / electorate; '{tag}:valid' = valid votes (lists + blank, the base of the
    percentages, as the Ministry computes them); '{tag}:{party}' = votes, with den 0 until `with_valid`
    gives it the place's valid votes. A party that got no votes somewhere still counts that place's
    valid votes in its denominator.
    """
    t = totals.set_index("unit")
    valid = (t.voters - t.invalid).astype(float)
    turnout = pd.DataFrame({"unit": t.index, "lens": f"{tag}:turnout", "num": t.voters.values, "den": t.electorate.values})
    base = pd.DataFrame({"unit": t.index, "lens": f"{tag}:valid", "num": valid.values, "den": 1.0})
    party = pd.DataFrame({"unit": votes.unit, "lens": tag + ":" + votes.party, "num": votes.votes.values, "den": 0.0})
    out = pd.concat([turnout, base, party], ignore_index=True)
    out[["num", "den"]] = out[["num", "den"]].astype(float)
    return out[out.unit.isin(t.index[t.electorate > 0])].reset_index(drop=True)


def with_valid(terms: pd.DataFrame, key: str, tag: str) -> pd.DataFrame:
    """Party terms get the valid votes of their place as denominator (after spreading, before finalising)."""
    valid = terms[terms.lens == f"{tag}:valid"].groupby(key).num.sum()
    party = ~terms.lens.isin([f"{tag}:turnout", f"{tag}:valid"])
    out = terms[terms.lens != f"{tag}:valid"].copy()
    out.loc[party[out.index], "den"] = out.loc[party[out.index], key].map(valid).values
    return out


def election_columns(wide: pd.DataFrame, tag: str, yy: str, lens_party: dict[str, str]) -> pd.DataFrame:
    """Lens columns from finalised fractions: turnout, the named party shares (%), the winner and its margin (points)."""
    out = pd.DataFrame(index=wide.index)
    tcol = f"{tag}:turnout"
    if tcol not in wide:
        return out
    has = wide[tcol].notna()
    pcols = [c for c in wide.columns if c.startswith(tag + ":") and c != tcol]
    shares = wide[pcols].fillna(0.0)
    shares.columns = [c.split(":", 1)[1] for c in pcols]
    out[f"turnout{yy}"] = wide[tcol] * 100
    for lens, party in lens_party.items():
        out[lens] = (shares[party] * 100 if party in shares else 0.0)
        out.loc[~has, lens] = float("nan")
    vals = shares.values
    srt = -np.sort(-vals, axis=1)
    first = srt[:, 0] if vals.shape[1] else np.zeros(len(vals))
    second = srt[:, 1] if vals.shape[1] > 1 else np.zeros(len(vals))
    win = pd.Series([shares.columns[i] for i in vals.argmax(axis=1)], index=shares.index, dtype=object)
    win[first == second] = "TIE"
    out[f"win{yy}"] = win.where(has & (first > 0))
    out[f"win{yy}m"] = pd.Series((first - second) * 100, index=shares.index).where(out[f"win{yy}"].notna())
    return out
