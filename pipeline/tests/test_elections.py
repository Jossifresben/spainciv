"""Election results: reading the dossier pages and polling-station files, matching names, winners and margins."""

import zipfile

import pandas as pd
import pytest

from spainciv.elections import (
    Municipality, check_municipality, election_columns, match_codes, parse_area_pages, parse_municipal_pages,
    read_mesas_2023, vote_terms, with_valid,
)

HEAD = "España > Comunidad de Madrid > Municipios de Madrid                                Totalizado\n\n"
BLOCK = """
                       ACEBEDA (LA)                 AJALVIR

Totalizado                       100 %                        100 %
Participación    50            92,59 %     2.867          78,18 %
Abstención       4               7,40 %    800            21,81 %
Votos nulos      1               2,00 %    38                 1,32 %
En blanco        0                    0%   25                 0,88 %
PP               18            36,73 %     1.109          39,20 %
PSOE             13            26,53 %     572            20,21 %
CHA-IU-MS-FRENTE
AMPLIO           18            12,24 %     1.023          25,34 %
"""
CONTINUED = """
                       ACEBEDA (LA)                 AJALVIR

VOX              0                    0%   100                0,88 %
"""


def test_a_block_and_its_continuation_on_the_next_page():
    munis = parse_municipal_pages([HEAD + BLOCK, HEAD + CONTINUED])
    assert [m.name for m in munis] == ["ACEBEDA (LA)", "AJALVIR"]
    a, b = munis
    assert (b.voters, b.abstention, b.invalid, b.blank) == (2867, 800, 38, 25)
    assert b.lists == {"PP": 1109, "PSOE": 572, "CHA-IU-MS-FRENTE AMPLIO": 1023, "VOX": 100}  # wrapped name, continued rows
    assert b.electorate == 3667
    for m in munis:
        check_municipality(m)


def test_lists_blank_and_invalid_must_add_up_to_voters():
    m = Municipality("x", "Madrid", "AJALVIR", voters=10, abstention=0, invalid=1, blank=1, lists={"PP": 7})
    with pytest.raises(ValueError, match="voters = 10"):
        check_municipality(m)
    m.lists["PSOE"] = 1
    check_municipality(m)


def test_a_municipality_not_counted_has_no_figures():
    page = HEAD + """
                 VANSA I FÓRNOLS (LA)          VERDÚ

Totalizado                        0%                 100 %
Participación    —            —%     503          72,37 %
Abstención       —            —%     192          27,62 %
Votos nulos      —            —%     3             0,59 %
En blanco        —            —%     5             1,00 %
PP               —            —%     495          99,00 %
"""
    vansa, verdu = parse_municipal_pages([page])
    assert (vansa.name, verdu.name) == ("VANSA I FÓRNOLS (LA)", "VERDÚ")  # no column shift
    assert not vansa.counted and vansa.lists == {}
    assert verdu.voters == 503 and verdu.lists == {"PP": 495}
    check_municipality(vansa)


def test_province_page_reads_only_the_2026_column():
    page = """España > Comunidad de Madrid > Madrid                                   Totalizado
 Candidaturas                         Diputados/as       Votos        %    Candidaturas    Diputados/as   Votos   %
       PP                                 16        1.500.000   40,00 %         PP              15      1.400.000  41,00 %
                                                                                SUMAR            3        400.000  12,00 %
2026                79,52 % +12,93 p.p.   3.000.000      2026            20,47 %
 Votos nulos          1,06 %      30.000    +0,01 p.p.   Votos nulos                1,05 %            26.436
 En blanco            1,26 %      35.000    +0,45 p.p.   En blanco                  0,81 %            20.067
"""
    (a,) = parse_area_pages([page])
    assert a.path == "España > Comunidad de Madrid > Madrid"
    assert a.lists == {"PP": 1_500_000}
    assert (a.voters, a.invalid, a.blank) == (3_000_000, 30_000, 35_000)


INE = pd.DataFrame({
    "code": ["28001", "18160", "18161", "36008", "15071"],
    "name": ["Acebeda, La", "Pinar, El", "Píñar", "Cangas", "Porto do Son"],
    "prov_name": ["Madrid", "Granada", "Granada", "Pontevedra", "Coruña, A"],
})


def test_names_match_by_spelling_never_by_guess():
    munis = [Municipality("x", "Madrid", "ACEBEDA (LA)"), Municipality("x", "Granada", "PÍÑAR"),
             Municipality("x", "Granada", "PINAR (EL)"), Municipality("x", "A Coruña", "PORTO DO SON (O)"),
             Municipality("x", "Pontevedra", "CANGAS DE MORRAZO")]
    codes, notes = match_codes(munis, INE)
    assert codes == {0: "28001", 1: "18161", 2: "18160", 3: "15071", 4: "36008"}  # Píñar is not Pinar
    assert len(notes) == 2  # Porto do Son by spelling, Cangas by alias
    with pytest.raises(ValueError, match="not matched"):
        match_codes([Municipality("x", "Madrid", "SOMEWHERE ELSE")], INE)


def test_shares_are_over_valid_votes_and_turnout_over_electorate():
    totals = pd.DataFrame({"unit": ["A"], "electorate": [200], "voters": [100], "invalid": [10], "blank": [5]})
    votes = pd.DataFrame({"unit": ["A", "A"], "party": ["PP", "PSOE"], "votes": [60, 25]})
    t = with_valid(vote_terms(votes, totals, "e26"), "unit", "e26").set_index("lens")
    assert (t.loc["e26:turnout", "num"], t.loc["e26:turnout", "den"]) == (100, 200)
    assert (t.loc["e26:PP", "num"], t.loc["e26:PP", "den"]) == (60, 90)  # 85 for lists + 5 blank


def test_a_party_without_votes_somewhere_still_counts_that_place():
    """Two places, PP only has votes in one: its share of both is 60 / 180, not 60 / 90."""
    totals = pd.DataFrame({"unit": ["A", "B"], "electorate": [200, 200], "voters": [100, 100], "invalid": [10, 10], "blank": [5, 5]})
    votes = pd.DataFrame({"unit": ["A", "A", "B"], "party": ["PP", "PSOE", "PSOE"], "votes": [60, 25, 85]})
    t = with_valid(vote_terms(votes, totals, "e26").assign(unit="ES"), "unit", "e26")
    pp = t[t.lens == "e26:PP"]
    assert pp.num.sum() / pp.den.iloc[0] == pytest.approx(60 / 180)


def test_winner_margin_and_tie():
    wide = pd.DataFrame({"e26:turnout": [0.8, 0.7, 0.6, None], "e26:PP": [0.40, 0.30, 0.3, None],
                         "e26:PSOE": [0.35, 0.30, None, None], "e26:VOX": [0.10, 0.20, 0.5, None]}, index=list("ABCD"))
    out = election_columns(wide, "e26", "26", {"pp26": "PP", "fa26": "FA"})
    assert out.win26.tolist()[:3] == ["PP", "TIE", "VOX"]
    assert out.win26m.round(6).tolist()[:3] == [5.0, 0.0, 20.0]
    assert out.pp26["A"] == pytest.approx(40.0) and out.fa26["A"] == 0.0  # a list that did not stand scores 0 where there is data
    assert pd.isna(out.win26["D"]) and pd.isna(out.pp26["D"]) and pd.isna(out.turnout26["D"])  # no data stays missing


def test_polling_station_files(tmp_path):
    z = tmp_path / "m.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("03022307.DAT", "02202307000002" + "PSC".ljust(50) + "PARTIT".ljust(150) + "000002000002000099\n"
                   + "02202307000099" + "PSOE".ljust(50) + "PARTIDO".ljust(150) + "000099000099000099\n")
        key = lambda mun: "02" + "2023" + "07" + "1" + "09" + "08" + mun + "01" + "001" + " " + "A"  # noqa: E731
        f.writestr("09022307.DAT", key("019") + "0000429" + "0000429" + "0" * 28 + "0000001" + "0000002" + "0000328" + "0" * 14 + "S\n"
                   + key("999") + "0000100" + "0000100" + "0" * 28 + "0000000" + "0000000" + "0000050" + "0" * 14 + "S\n")
        f.writestr("10022307.DAT", key("019") + "000002" + "0000328\n" + key("999") + "000002" + "0000050\n")
    stations, votes, lists = read_mesas_2023(z)
    assert stations.to_dict("records") == [{"sec": "0801901001", "mun": "08019", "electorate": 429, "blank": 1, "invalid": 2, "list_votes": 328}]
    assert votes.votes.tolist() == [328]  # residents abroad (municipality 999) excluded
    assert lists.set_index("list").national["000002"] == "000099"
