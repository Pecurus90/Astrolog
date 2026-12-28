"""Le tabelle pubblicate che completano il catalogo: cosa diventa una voce, cosa resta fuori, e che
i valori nostri non si toccano. Righe finte, scritte come le scrive la fonte."""

import json

import pytest

import catalogo_fonti as fonti
import completa_catalogo as completa


def tabella(*righe):
    """Una risposta di VizieR: intestazione, nomi, unita', trattini, dati."""
    nomi = list(righe[0])
    corpo = ["\t".join(str(r[n]) for n in nomi) for r in righe]
    return "\n".join(["#INFO x", "", "\t".join(nomi), " \t" * len(nomi), "---", *corpo, ""])


def test_sky_positions_keep_the_sign_even_at_zero_degrees():
    assert fonti.degrees("05 34 31", "+22 01") == (83.629167, 22.016667)
    assert fonti.degrees("06 16 30", "-00 30 00") == (94.125, -0.5)


def test_a_compact_group_becomes_an_entry_with_its_size():
    (g,) = fonti.hickson(
        tabella({"HCG": "44", "AngSize": "16.4", "_RA.icrs": "10 18 00.5", "_DE.icrs": "+21 48 44"})
    )
    assert (g["slug"], g["name"], g["type_code"]) == ("hcg-44", "HCG 44", "GALAXY_GROUP")
    assert g["size_major_arcmin"] == 16.4
    assert "magnitude" not in g  # la fonte la da' in rosso, banda che il catalogo non ha


def _astrofili(nome, stato, misura="2.0 x 1.6"):
    return {"Name": nome, "RAJ2000": "00 33 57.40", "DEJ2000": "+74 18 40.00",
            "Size": misura, "Status": stato}  # fmt: skip


def test_only_a_spectrum_makes_a_discovery_more_than_a_candidate():
    voci = fonti.amateur(tabella(*(_astrofili(f"StDr {i}", s) for i, s in enumerate("TLPc", 1))))
    assert [v.get("candidate") for v in voci] == [None, None, True, True]


@pytest.mark.parametrize(
    ("misura", "maggiore", "minore"),
    [("9", 9, None), ("2.0 x 1.6", 2, 1.6), ("0.8x1.1", 1.1, 0.8), ("", None, None)],
)
def test_the_larger_size_is_the_major_axis(misura, maggiore, minore):
    (v,) = fonti.amateur(tabella(_astrofili("Hu Objet 2", "c", misura)))
    assert v["n"] == [["Hu Objet", "2"]]
    assert (v.get("size_major_arcmin"), v.get("size_minor_arcmin")) == (maggiore, minore)


def test_a_discovery_without_a_number_is_left_out():
    assert fonti.amateur(tabella(_astrofili("Mul Pre", "c"))) == []


GREEN = (
    '<SPAN CLASS="TTR">G74.0&minus;8.5<SPAN><DT><B>Optical:</B> Large loop.</DT>'
    '<SPAN CLASS="TTR">G0.0+0.0<SPAN><DT><B>Radio:</B> Shell.</DT>'
    '<SPAN CLASS="TTR">G116.9+0.2<SPAN><DT><B>Optical:</B> Shell.</DT>'
)


def _resto(sigla, nomi="", minore=""):
    return {"SNR": sigla, "RAJ2000": "20 51 00", "DEJ2000": "+30 40", "MajDiam": "230.0",
            "MinDiam": minore, "Names": nomi}  # fmt: skip


def test_a_remnant_enters_only_if_someone_saw_it_in_visible_light():
    visti = fonti.seen_in_light(GREEN)
    assert visti == {"G74.0-8.5", "G116.9+0.2"}
    voci = fonti.remnants(
        tabella(
            _resto("G074.0-08.5", "Cygnus Loop", "160.0"),
            _resto("G000.0+00.0", "Sgr A East"),
            _resto("G116.9+00.2", "CTB 1, (W99), 4C12.3"),
        ),
        visti,
    )
    assert [v["name"] for v in voci] == ["SNR G74.0-8.5", "CTB 1"]
    assert voci[0]["common_name"] == "Cygnus Loop" and voci[0]["size_minor_arcmin"] == 160
    # fra parentesi e' la regione, non il resto
    assert voci[1]["n"] == [["CTB", "1"], ["SNR", "G116.9+0.2"]]
    assert "common_name" not in voci[1] and "size_minor_arcmin" not in voci[1]


def _ammasso(nome, tutti, tipo="o"):
    return {"Name": nome, "AllNames": tutti, "Type": tipo, "RA_ICRS": "109.7",
            "DE_ICRS": "-24.95", "dist50": "1000"}  # fmt: skip


def test_clusters_need_an_old_name_and_a_measured_diameter():
    diametri = fonti.diameters(
        tabella(
            {"Cluster": "Berkeley 004", "Diam": "5.0"},
            {"Cluster": "Collinder 140", "Diam": "42.0"},
            {"Cluster": "UBC 3", "Diam": "9.0"},
            {"Cluster": "Stock 1", "Diam": ""},
        )
    )
    assert diametri == {("Berkeley", "4"): 5.0, ("Cr", "140"): 42.0}
    voci = fonti.clusters(
        tabella(
            _ammasso("Berkeley_4", "Berkeley_4,MWSC_9"),
            _ammasso("Theia_3", "Theia_3,Collinder_140"),
            _ammasso("UBC_3", "UBC_3"),  # solo Gaia lo vede
            _ammasso("Stock_1", "Stock_1"),  # nessuno l'ha misurato
            _ammasso("Berkeley_4", "Berkeley_4", "m"),  # stelle in moto comune, non un ammasso
            _ammasso("Palomar_7", "Palomar_7", "g"),
        ),
        diametri,
    )
    assert [v["name"] for v in voci] == ["Berkeley 4", "Cr 140", "Pal 7"]
    assert voci[1]["distance_ly"] == 3262
    assert voci[1]["src"] == {"_": "hunt2024", "size_major_arcmin": "dias2002"}
    assert voci[2]["type_code"] == "GLOBULAR_CLUSTER" and "size_major_arcmin" not in voci[2]


def test_two_numbers_of_one_list_are_two_clusters_and_neither_is_taken():
    diametri = {("NGC", "2383"): 5.0, ("Tr", "6"): 6.0}
    (v,) = fonti.clusters(
        tabella(_ammasso("NGC_2383", "NGC_2383,NGC_2384,Collinder_141,Collinder_142,Trumpler_6")),
        diametri,
    )
    assert v["n"] == [["NGC", "2383"], ["Tr", "6"]]


def test_stellarium_gives_the_first_name_that_is_a_name():
    testo = "\n".join([
        '# CR 1 _("no")',
        'CR   399             _("Brocchi 1")',
        'CR   399             _("Coathanger") # OGSC',
        'CR   399             _("The Snail")',
        'SNRG 039.7-02.0      _("Manatee Nebula") # WP',
        'NGC  1               _("Not asked")',
    ])  # fmt: skip
    assert fonti.common_names(testo) == {
        ("Cr", "399"): "Coathanger",
        ("SNR", "G39.7-2.0"): "Manatee Nebula",
    }


def _planetarie():
    main = tabella(
        {"PNG": "A", "PK": "0+17 1", "_RA.icrs": "10 00 00", "_DE.icrs": "+10 00 00"},
        {"PNG": "B", "PK": "", "_RA.icrs": "12 00 00", "_DE.icrs": "+10 00 00"},
        {"PNG": "C", "PK": "1+01 1", "_RA.icrs": "14 00 00", "_DE.icrs": "+10 00 00"},
    )
    diametri = tabella(
        {"PNG": "A", "l_oDiam": "", "oDiam": "4.6"},
        {"PNG": "B", "l_oDiam": "", "oDiam": "900.0"},
        {"PNG": "C", "l_oDiam": "<", "oDiam": "5.0"},
    )
    return fonti.planetary_sizes(main, diametri)


def test_a_limit_is_not_a_size_and_arcseconds_become_arcminutes():
    assert _planetarie() == [(("PK", "0+17.1"), 0.077, (150, 10)), (None, 15.0, (180, 10))]


# --- i nomi in uso -----------------------------------------------------------------------------


def _stellarium(ra="1.0", dec="2.0", **celle):
    """Una riga del catalogo di Stellarium: le celle per catalogo o per nome della colonna."""
    riga = ["0"] * 45
    riga[1], riga[2] = ra, dec
    riga[fonti.PK_COLUMN] = riga[fonti.PNG_COLUMN] = ""
    for nome, valore in celle.items():
        colonna = fonti.STELLARIUM_COLUMNS.get(nome)
        riga[colonna if colonna is not None else getattr(fonti, nome)] = valore
    return "\t".join(riga)


def test_only_the_cygnus_clouds_come_from_stellarium():
    testo = "\n".join([
        "# DWB",
        "troppo\tcorta",
        _stellarium("300.73", "37.08", DWB="1"),
        _stellarium(NGC="7000"),
        _stellarium(DWB="93", Sh2="109"),
    ])  # fmt: skip
    prima, seconda = fonti.dwb(testo)
    assert (prima["name"], prima["ra"], prima["dec"]) == ("DWB 1", 300.73, 37.08)
    assert (prima["type_code"], "size_major_arcmin" in prima) == ("HII_REGION", False)
    assert seconda["n"] == [["DWB", "93"], ["Sh2", "109"]]


def test_gum_numbers_are_written_out_and_a_piece_of_two_names_neither():
    trovati = fonti.gum(
        tabella(
            {"RCW": "1", "IDs": "NGC2327; HS111,113,114;G2,3"},
            {"RCW": "54", "IDs": "(NGC3503)?(NGC3572)?G34,5,6,7"},
            {"RCW": "57", "IDs": "NGC3603; G38,a,b"},
            {"RCW": "167", "IDs": "(NGC6604); BBW34600; E41; G84,5"},
            {"RCW": "29", "IDs": "G13"},
            {"RCW": "30", "IDs": "G13"},
            {"RCW": "3", "IDs": "HS115"},
        )
    )
    per_rcw = {}
    for (_, numero), (_, rcw) in trovati.items():
        per_rcw.setdefault(rcw, []).append(numero)
    assert per_rcw == {
        "1": ["2", "3"],
        "54": ["34", "35", "36", "37"],
        "57": ["38", "38A", "38B"],
        "167": ["84", "85"],
    }


def _riga(nome, png="221.5+46.3", pk="", ra="10 00 00", dec="+10 00 00"):
    return {"PNG": png, "PK": pk, "Name": nome, "_RA.icrs": ra, "_DE.icrs": dec}


def test_the_name_in_use_is_abells_planetary_and_not_his_cluster():
    letti = fonti.planetary_names(
        tabella(_riga("A 31", "219.1+31.2", "219+31 1"), _riga("EGB 6"), _riga("NGC 7027"),
                _riga("Simeiz 22", "028.0-04.1"), _riga("Anon. 20h02m")),
        {"221.5+46.3": "221+46.1"},
    )  # fmt: skip
    assert letti == [
        (("PN Abell", "31"), ("PK", "219+31.1"), "219+31.", (150, 10)),
        (("EGB", "6"), ("PK", "221+46.1"), "221+46.", (150, 10)),  # il PK lo dice Stellarium
        (("Simeis", "22"), None, "28-04.", (150, 10)),
    ]


def test_stellarium_says_the_pk_of_a_png():
    testo = "\n".join(["#", _stellarium(PNG_COLUMN="1.0+1.0", PK_COLUMN="1+01.1"),
                       _stellarium(PNG_COLUMN="2.0+2.0"), "corta"])  # fmt: skip
    assert fonti.pk_numbers(testo) == {"1.0+1.0": "1+01.1"}


def test_a_name_in_use_goes_before_a_pk_and_after_anything_else():
    voci = [
        nostra("PK 5+05.1", 150.0, 10.4, tipo="PLANETARY_NEBULA"),  # lontana, ma e' il suo numero
        nostra("LBN 633", 160.0, 10.0, "PK 6+06.1", tipo="NEBULA"),
        nostra("PK 7+07.1", 170.0, 10.001, tipo="STAR", kind="other"),  # per posto
        nostra("PK 8+08.2", 180.0, 10.02, tipo="PLANETARY_NEBULA"),  # la stessa casella
        nostra("PK 9+09.1", 190.0, 10.05, tipo="PLANETARY_NEBULA"),  # la casella, ma troppo in la'
        nostra("NGC 1", 200.0, 10.0),  # un ammasso allo stesso posto
        nostra("PK 1+01.1", 210.0, 10.3, tipo="PLANETARY_NEBULA"),  # il numero e' un altro
    ]
    conto = completa.name_planetaries(
        voci,
        [
            (("He", "2-1"), ("PK", "5+05.1"), "5+05.", (150.0, 10.0)),
            (("Simeis", "22"), ("PK", "6+06.1"), "6+06.", (160.0, 10.0)),
            (("DeHt", "5"), None, "0+00.", (170.0, 10.0)),
            (("EGB", "6"), None, "8+08.", (180.0, 10.0)),
            (("EGB", "7"), None, "9+09.", (190.0, 10.0)),
            (("EGB", "8"), None, "0+00.", (200.0, 10.0)),
            (("EGB", "9"), ("PK", "1+01.2"), "0+00.", (210.0, 10.0)),
            (("He", "2-1"), None, "8+08.", (180.0, 10.0)),  # un nome, una voce
            (("Jn", "1"), ("PK", "5+05.1"), "5+05.", (150.0, 9.0)),  # troppo lontana
        ],
    )
    assert [v["name"] for v in voci] == [
        "He 2-1", "LBN 633", "DeHt 5", "EGB 6", "PK 9+09.1", "NGC 1", "PK 1+01.1",
    ]  # fmt: skip
    assert voci[0]["n"] == [["He", "2-1"], ["PK", "5+05.1"]]
    assert voci[0]["src"]["name"] == "acker1992" and voci[0]["slug"] == "pk-5+05.1"
    assert voci[1]["n"] == [["LBN", "633"], ["PK", "6+06.1"], ["Simeis", "22"]]
    assert (voci[2]["type_code"], voci[2]["kind"]) == ("PLANETARY_NEBULA", "planetary")
    assert conto == {
        "acker1992: named": 4,
        "acker1992: name not used": 5,
        "acker1992: star to nebula": 1,
    }


def test_gum_goes_on_the_rcw_entry_only_once():
    voci = [nostra("RCW 1", 1.0, 1.0), nostra("RCW 2", 2.0, 2.0, "Gum 9")]
    nomi = {("Gum", "3"): ("RCW", "1"), ("Gum", "9"): ("RCW", "1"), ("Gum", "8"): ("RCW", "77")}
    assert completa.name_gum(voci, nomi) == {"rodgers1960: named": 1}
    assert voci[0]["n"] == [["RCW", "1"], ["Gum", "3"]]


def test_the_ones_read_by_hand_carry_every_name():
    voci = {v["name"]: v for v in fonti.by_hand()}
    elica = voci["DWB 111"]
    assert elica["n"] == [["DWB", "111"], ["Simeis", "57"], ["DWB", "118"], ["DWB", "119"]]
    assert elica["common_name"] == "Propeller Nebula" and elica["size_major_arcmin"] == 20
    assert sum(n.startswith("Mandel-Wilson") for n in voci) == 9
    assert voci["Gum 12"].get("size_major_arcmin") is None
    assert all(None not in v["n"] and v["type_code"] in completa.KINDS for v in voci.values())


def test_a_remnant_takes_the_vermilion_river_number():
    (v,) = fonti.remnants(tabella(_resto("G166.0+04.3", "VRO 42.05.01")), {"G166.0+4.3"})
    assert v["n"] == [["VRO", "42.05.01"], ["SNR", "G166.0+4.3"]]


# --- unire al catalogo -------------------------------------------------------------------------


def nostra(nome, ra, dec, *altre, tipo="OPEN_CLUSTER", **campi):
    n = [nome.split(), *(a.split() for a in altre)]
    return {"slug": nome.lower().replace(" ", "-"), "name": nome, "ra": ra, "dec": dec,
            "type_code": tipo, "n": n, "src": {"_": "openngc"}, **campi}  # fmt: skip


def nuova(nomi, ra, dec, **campi):
    return fonti.entry(nomi, (ra, dec), "OPEN_CLUSTER", "hunt2024", **campi)


def _unisci(vecchie, trovate):
    return completa.add(vecchie, trovate, lambda ra, dec: "Ori")


def test_a_known_cluster_takes_the_new_number_and_keeps_its_values():
    m11 = nostra("M 11", 282.77, -6.27, "NGC 6705", size_major_arcmin=9.0)
    trovato = nuova(
        [("NGC", "6705"), ("Cr", "391")], 282.76, -6.28, size=(32.0, None), distance_ly=7000
    )
    (v,), conto = _unisci([m11], [trovato])
    assert v["n"] == [["M", "11"], ["NGC", "6705"], ["Cr", "391"]]
    assert v["size_major_arcmin"] == 9.0
    assert v["distance_ly"] == 7000 and v["src"]["distance_ly"] == "hunt2024"
    assert conto == {"hunt2024: joined": 1}
    assert m11["n"] == [["M", "11"], ["NGC", "6705"]]  # l'ingresso non cambia


def test_a_minor_axis_never_joins_another_ones_major():
    v = nostra("NGC 1", 10.0, 10.0, size_major_arcmin=9.0)
    (v,), _ = _unisci([v], [nuova([("NGC", "1")], 10.0, 10.0, size=(20.0, 12.0))])
    assert "size_minor_arcmin" not in v


def test_the_same_number_in_another_place_is_not_the_same_object():
    voci, conto = _unisci(
        [nostra("NGC 2184", 90.0, -3.5, size_major_arcmin=6.6)],
        [nuova([("NGC", "2184")], 92.0, -3.5)],
    )
    assert len(voci) == 1 and conto == {"hunt2024: name taken elsewhere": 1}


def test_a_list_that_numbers_them_apart_keeps_two_objects():
    prima = nuova([("NGC", "2451A"), ("Cr", "161")], 115.8, -38.3)
    seconda = nuova([("NGC", "2451B"), ("Cr", "161")], 116.1, -37.9)
    voci, _ = _unisci([], [prima, seconda])
    assert [v["n"] for v in voci] == [[["NGC", "2451A"], ["Cr", "161"]], [["NGC", "2451B"]]]
    assert voci[0]["kind"] == "star_cluster" and voci[0]["constellation"] == "Ori"


def test_a_remnant_green_calls_with_our_name_is_ours():
    crab = nostra("M 1", 83.63, 22.01, tipo="SUPERNOVA_REMNANT")
    resto = fonti.entry([("SNR", "G184.6-5.8")], (83.62, 22.02), "SUPERNOVA_REMNANT", "green2024")
    (v,), _ = _unisci([crab], [resto])
    assert v["n"] == [["M", "1"], ["SNR", "G184.6-5.8"]]


def test_sizes_fill_only_the_gaps():
    voci = [
        nostra("PK 0+17.1", 150.01, 10.0, tipo="PLANETARY_NEBULA"),  # per numero
        nostra("PK 5+05.1", 180.001, 10.0, tipo="UNKNOWN"),  # per posto: la fonte non ha il numero
        nostra("PK 6+06.1", 180.0, 10.1, tipo="PLANETARY_NEBULA"),  # vicina, ma un'altra
        nostra("PK 7+07.1", 180.0, 10.0, tipo="STAR"),
        nostra("PK 8+08.1", 180.0, 10.0, tipo="PLANETARY_NEBULA", size_major_arcmin=1.0),
        nostra("NGC 7193", 330.0, 10.8),
    ]
    conto = completa.fill_sizes(voci, _planetarie(), {("NGC", "7193"): 13.0})
    assert [v.get("size_major_arcmin") for v in voci] == [0.077, 15.0, None, None, 1.0, 13.0]
    assert voci[5]["src"]["size_major_arcmin"] == "dias2002"
    assert conto == {"acker1992: size filled": 2, "dias2002: size filled": 1}


def test_the_tables_are_asked_once(tmp_path, monkeypatch):
    """Il servizio e' pubblico: la seconda volta si legge dal disco."""
    chieste = []

    class Risposta:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def read(self):
            return b"x"

    def apri(richiesta, timeout):
        chieste.append(richiesta.full_url)
        return Risposta()

    monkeypatch.setattr(completa.urllib.request, "urlopen", apri)
    monkeypatch.setattr(completa.time, "sleep", lambda _s: None)
    prima = completa.tables(tmp_path, "https://mirror.example")
    assert prima["optical"] == "\n".join("x" * len(completa.GREEN_PAGES))
    quante = len(chieste)
    assert chieste[0].startswith("https://mirror.example/viz-bin/asu-tsv?-source=VII%2F213")
    assert completa.tables(tmp_path, "https://mirror.example") == prima
    assert len(chieste) == quante


def test_the_whole_round_marks_names_and_corrects(tmp_path, monkeypatch):
    correzioni = tmp_path / "correzioni.json"
    correzioni.write_text(
        json.dumps({"correzioni": [{"catalogo": "Cr", "designazione": "399", "campo": "common_name",
                                    "da": "Coathangar", "a": "Coathanger"}]}),
        encoding="utf-8",
    )  # fmt: skip
    monkeypatch.setattr(completa.shipped, "CORREZIONI", correzioni)
    planetaria = {"PNG": "214.9+07.8", "PK": "214+07 1", "Name": "A 20",
                  "_RA.icrs": "7 22 57.7", "_DE.icrs": "+01 45 33"}  # fmt: skip
    vuota = {"planetary": tabella(planetaria),
             "rcw": tabella({"RCW": "5", "IDs": "NGC2359; HS116; G4"}),
             "stellarium": _stellarium(PNG_COLUMN="214.9+07.8", PK_COLUMN="214+07.1"),
             "planetary-diameters": tabella({"PNG": "", "l_oDiam": "", "oDiam": ""})}  # fmt: skip
    testi = {
        **vuota,
        "diameters": tabella({"Cluster": "Berkeley 4", "Diam": "5.0"}),
        "hickson": tabella(
            {"HCG": "1", "AngSize": "2.9", "_RA.icrs": "0 26 0", "_DE.icrs": "+25 43 5"}
        ),
        "remnants": tabella(_resto("G074.0-08.5", "Cygnus Loop")),
        "optical": GREEN,
        "clusters": tabella(_ammasso("Berkeley_4", "Berkeley_4")),
        "amateur-seen": tabella(_astrofili("StDr 1", "T")),
        "amateur-waiting": tabella(_astrofili("Pre 71", "c")),
        "names": 'CR   399             _("Coathangar")',
    }
    nostre = [
        nostra("PK 214+07.1", 110.74, 1.76, tipo="PLANETARY_NEBULA", kind="planetary"),
        nostra("NGC 2359", 109.6, -13.2, "RCW 5", kind="emission"),
    ]
    for v in nostre:
        v["constellation"] = "Mon"
    voci, conto = completa.complete(nostre, testi, lambda ra, dec: "Cyg")
    nomi = {v["name"]: v for v in voci}
    assert nomi["PN Abell 20"]["slug"] == "pk-214+07.1"
    assert nomi["NGC 2359"]["n"][-1] == ["Gum", "4"]
    assert (conto["acker1992: named"], conto["rodgers1960: named"]) == (1, 1)
    assert {"HCG 1", "SNR G74.0-8.5", "Berkeley 4", "StDr 1", "Pre 71", "SDSO 1"} <= set(nomi)
    assert nomi["Cr 399"]["common_name"] == "Coathanger"
    assert [v["slug"] for v in voci] == sorted(v["slug"] for v in voci)
    assert all(v["kind"] and v["constellation"] for v in voci)
