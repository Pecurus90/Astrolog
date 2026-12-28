"""Quale, fra gli oggetti nel campo, e' il soggetto.

Il fatto da cui parte tutto, misurato in `old/` su bersagli veri: **il candidato piu' vicino al
centro e' quello sbagliato**. Puntando dentro M 31 il piu' vicino e' M 32; sulla Rosetta e'
Ced 76; su M 101 e' la regione HII NGC 5447. Il soggetto e' l'oggetto grande e luminoso che
**contiene** il puntamento.

I casi qui sotto usano i valori **veri** del catalogo impacchettato, non numeri inventati: sono
proprio quelli che hanno imposto la formula, e se i pesi si spostano questi test lo dicono.
"""

from dataclasses import replace

import pytest

from astrolog.catalog import NearEntry
from astrolog.spine import identify_score as score


def nel_cono(*, name, sep_deg=0.0, size_major_arcmin=None, magnitude=None):
    """Una voce come la consegna `lookup.in_cone`: i campi che il punteggio non legge sono finti."""
    return NearEntry(
        slug=name.lower().replace(" ", "-"),
        name=name,
        common_name=None,
        ra_deg=0.0,
        dec_deg=0.0,
        constellation="And",
        type_code="GALAXY",
        kinds_json=None,
        size_major_arcmin=size_major_arcmin,
        size_minor_arcmin=None,
        position_angle_deg=None,
        magnitude=magnitude,
        magnitude_band=None,
        surface_brightness=None,
        distance_ly=None,
        opacity=None,
        sep_deg=sep_deg,
    )


# Valori letti dal catalogo impacchettato. Il commento accanto e' cio' che il caso prova.
M31 = nel_cono(name="M 31", sep_deg=0.4039, size_major_arcmin=177.83, magnitude=3.44)
M32 = nel_cono(name="M 32", sep_deg=0.0030, size_major_arcmin=7.74, magnitude=8.13)
M101 = nel_cono(name="M 101", sep_deg=0.1291, size_major_arcmin=23.99, magnitude=7.9)
NGC5447 = nel_cono(name="NGC 5447", sep_deg=0.0, size_major_arcmin=None, magnitude=None)
ROSETTA = nel_cono(name="NGC 2237", sep_deg=0.0723, size_major_arcmin=80.0, magnitude=9.0)
CED76 = nel_cono(name="Ced 76", sep_deg=0.0, size_major_arcmin=None, magnitude=None)


# --- il fatto duro: il piu' vicino e' quello sbagliato ---------------------------------------


@pytest.mark.parametrize(
    ("soggetto", "vicino", "fov", "caso"),
    [
        (M31, M32, 1.8, "dentro M 31 il piu' vicino e' M 32, una galassia nana"),
        (M101, NGC5447, 0.6, "su M 101 il piu' vicino e' NGC 5447, una sua regione HII"),
        (ROSETTA, CED76, 1.0, "sulla Rosetta il piu' vicino e' Ced 76, una nebulosetta"),
    ],
)
def test_the_subject_is_the_one_that_contains_the_pointing(soggetto, vicino, fov, caso):
    """Sono i tre casi veri che hanno imposto il punteggio. Prendere il primo della lista per
    scarto crescente darebbe la risposta sbagliata in tutti e tre."""
    assert vicino.sep_deg < soggetto.sep_deg, f"{caso}: il vicino non e' il piu' vicino"
    assert score.score_candidate(soggetto, fov) > score.score_candidate(vicino, fov), caso


def test_a_bright_one_at_the_edge_loses_to_a_faint_one_centred():
    """Il difetto strutturale che la formula corregge: un premio di luminosita' indipendente
    dalla geometria fa vincere l'oggetto brillante che nella foto quasi non c'e'."""
    bordo = nel_cono(name="Ced 27", sep_deg=1.17, size_major_arcmin=None, magnitude=5.27)
    centrata = nel_cono(name="LBN 777", sep_deg=0.22, size_major_arcmin=20.0, magnitude=None)
    assert score.score_candidate(centrata, 1.3) > score.score_candidate(bordo, 1.3)


def test_the_brightness_prize_shrinks_with_the_distance_from_the_centre():
    """**La magnitudine e' moltiplicata per la centratura, non sommata**, ed e' la regola
    centrale della formula: un premio di luminosita' che non guarda la geometria fa vincere
    l'oggetto brillante che nella foto quasi non c'e'. Qui si prova sul premio stesso, perche'
    un confronto fra due candidati resta vero anche con la somma e non tiene ferma la regola."""
    voce = nel_cono(name="Ced 27", size_major_arcmin=None)
    # al bordo la centratura vale zero, quindi la magnitudine non deve valere NIENTE: averla o
    # non averla dev'essere lo stesso punteggio. Sommandola, al bordo ne resterebbe tutta.
    al_bordo = replace(voce, sep_deg=1.3)
    assert score.score_candidate(replace(al_bordo, magnitude=5.27), 1.3) == pytest.approx(
        score.score_candidate(replace(al_bordo, magnitude=None), 1.3), abs=1e-9
    )
    # al centro invece vale tutta
    al_centro = replace(voce, sep_deg=0.0)
    premio = score.score_candidate(replace(al_centro, magnitude=5.27), 1.3) - score.score_candidate(
        replace(al_centro, magnitude=None), 1.3
    )
    assert premio == pytest.approx(score.W_MAGNITUDE * score._magnitude_term(5.27), abs=1e-9)


def test_the_centring_bonus_is_worth_something():
    """Il peso della centratura non e' decorativo: azzerarlo cambia chi vince. Fra due
    candidati identici, quello centrato deve staccare quello al bordo **anche** senza
    magnitudine, e la differenza deve valere quanto il peso dichiarato."""
    muto = nel_cono(name="Ced 27", size_major_arcmin=None, magnitude=None)
    centro = score.score_candidate(replace(muto, sep_deg=0.0), 1.0)
    bordo = score.score_candidate(replace(muto, sep_deg=1.0), 1.0)
    assert centro - bordo == pytest.approx(score.W_CONTAINMENT + score.W_CENTERING, abs=1e-9)
    assert score.W_CENTERING > 0


# --- il metro con cui si distinguono i candidati ----------------------------------------------


def test_the_ranking_metre_is_the_object_radius_not_a_fixed_degree():
    """Il metro e' il **raggio dell'oggetto**: un oggetto grande resta "contenente" a scarti
    maggiori, uno piccolo no. Quando era la tolleranza di accettazione valeva esattamente un
    grado per il 95% del catalogo, e il contenimento era identico per una galassia di 2 primi e
    una nebulosa di 50 -- la "separazione scalata sulla dimensione" non avveniva."""
    assert score.ranking_scale_deg(177.83) == pytest.approx(1.4819, abs=1e-3)  # M 31: il suo raggio
    assert score.ranking_scale_deg(7.74) == pytest.approx(0.0645, abs=1e-3)  # M 32: il suo
    assert score.ranking_scale_deg(600.0) == score.SCALE_CAP_DEG  # oltre il tetto
    assert score.ranking_scale_deg(None) == score.SEP_FLOOR_DEG  # ignota: il pavimento
    assert score.ranking_scale_deg(0.5) == score.SEP_FLOOR_DEG  # sotto il pavimento


def test_brightness_outweighs_containment():
    """Il commento dei pesi dichiara che **la magnitudine pesa un filo piu' del contenimento**,
    perche' e' il segnale che ribalta il clutter debole -- le nebulosette senza magnitudine, piu'
    vicine ma minori. E' una relazione fra due pesi, non un valore: si tiene ferma cosi'."""
    assert score.W_MAGNITUDE > score.W_CONTAINMENT


def test_the_floor_is_the_solver_error_not_the_goto_one():
    """`old/` aveva due pavimenti perche' il 94,5% dei suoi frame non era risolto e le
    coordinate venivano dal GoTo. Qui `identify` gira **dopo** il solver: il pavimento e'
    l'errore del solver, e il gradino GoTo non si porta."""
    assert score.SEP_FLOOR_DEG == 0.05


# --- la centratura -----------------------------------------------------------------------------


def test_a_mosaic_panel_does_not_lose_its_own_subject():
    """Un oggetto piu' grande del pannello ha il centro **fuori** dal pannello. Normalizzando
    sul solo campo prendeva centratura zero, e con essa perdeva tutto il premio di luminosita':
    il soggetto del mosaico veniva svuotato proprio nei suoi frame."""
    magro = score.centering_term(0.55, 0.40, None)
    pieno = score.centering_term(0.55, 0.40, 150.0)
    assert magro == 0.0 and pieno == pytest.approx(0.67, abs=0.02)


def test_without_a_field_the_centring_is_neutral_and_does_not_add_up():
    """Senza campo non si puo' dire se un oggetto e' centrato: il termine vale 0,5, neutro. Ma
    **non entra come addendo**, perche' la stessa costante per tutti non cambia l'ordine e
    invece comprime i rapporti -- e la guardia dell'ambiguita' ragiona su un rapporto."""
    assert score.centering_term(1.0, None, 10.0) == 0.5
    senza = score.score_candidate(M31, None)
    con = score.score_candidate(M31, 1.8)
    assert senza < con  # l'addendo entra solo col campo noto

    # e senza campo l'addendo non c'e' proprio: il punteggio e' fatto solo dei quattro termini
    # che non guardano il campo. Se entrasse, ognuno prenderebbe lo stesso 0,6 in piu'.
    a_mano = (
        score.W_CONTAINMENT * (1.0 - min(1.0, M31.sep_deg / score.ranking_scale_deg(177.83)))
        + score.W_MAGNITUDE * score._magnitude_term(3.44) * 0.5
        + score.W_SIZE * score._size_term(177.83)
        + score.W_CATALOG * score.catalog_priority("M 31")
    )
    assert senza == pytest.approx(a_mano, abs=1e-9)


# --- la priorita' di catalogo -------------------------------------------------------------------


def test_the_magnitude_term_stays_inside_its_floor_and_ceiling():
    """Il termine e' tagliato fra 3 e 12, e il taglio non e' cosmetico: **13.185 voci su
    22.080** stanno oltre la magnitudine 12 (si arriva a 24,9). Senza, il termine va negativo.
    E sotto il pavimento ci sono 23 voci, fra cui M 45 a 1,2."""
    assert score._magnitude_term(24.9) == 0.0  # il piu' debole del catalogo, non negativo
    assert score._magnitude_term(1.2) == score._magnitude_term(3.0)  # M 45: sotto il pavimento
    assert score._magnitude_term(3.0) == 1.0


def test_a_missing_magnitude_is_zero_and_the_double_cluster_pays_for_it():
    """**6.711 voci su 22.080** non hanno magnitudine, quasi tutte nebulose. Neutra (0,5) le
    alzava: M 101 prendeva il nome di NGC 5447 in silenzio. Il costo, misurato (ADR 0038, Marco
    25/11): C 14 senza magnitudine vince nel mezzo, ma a 0,15 gradi verso h Persei perde."""
    assert score._magnitude_term(None) == 0.0
    debole = nel_cono(name="LDN 1", sep_deg=0.1, size_major_arcmin=10.0, magnitude=24.9)
    assert score.score_candidate(debole, 1.0) == score.score_candidate(
        replace(debole, magnitude=None), 1.0
    )

    def doppio_contro_pezzo(dal_centro):
        doppio = nel_cono(name="C 14", sep_deg=dal_centro, size_major_arcmin=50.0)
        pezzo = nel_cono(
            name="NGC 869", sep_deg=0.2307 - dal_centro, size_major_arcmin=14.4, magnitude=3.7
        )
        return score.score_candidate(doppio, 1.0) - score.score_candidate(pezzo, 1.0)

    assert doppio_contro_pezzo(0.0) > 0
    assert doppio_contro_pezzo(0.15) < 0


def test_a_tiny_object_never_scores_worse_than_one_with_no_size():
    """Il gemello della prova qui sopra, sull'altro termine tagliato. **4.673 voci su 22.080**
    misurano meno di un primo (la piu' piccola 0,005'), e **31** stanno oltre i 316'. Senza il
    pavimento il termine va negativo e un oggetto minuscolo finisce sotto uno che la dimensione
    non ce l'ha; senza il tetto esce dallo 0..1 che l'intestazione dichiara."""
    assert score._size_term(0.005) == 0.0  # la piu' piccola del catalogo, non negativa
    assert score._size_term(None) == 0.0
    assert score._size_term(1560.0) == 1.0  # la piu' grande: dentro il tetto
    assert 0.0 < score._size_term(30.0) < 1.0

    minuscolo = nel_cono(name="LDN 1", sep_deg=0.1, size_major_arcmin=0.005, magnitude=8.0)
    muto = nel_cono(name="LDN 2", sep_deg=0.1, size_major_arcmin=None, magnitude=8.0)
    assert score.score_candidate(minuscolo, 1.0) >= score.score_candidate(muto, 1.0)


def test_every_tier_of_the_catalogue_table_is_worth_what_it_says():
    """La tabella non e' decorativa: sono cinque gradini, e a parita' di geometria decidono
    loro. Provarli uno per uno e' l'unico modo di accorgersi se uno slitta."""
    assert score.catalog_priority("M 31") == 1.0
    assert score.catalog_priority("C 49") == 0.9
    assert score.catalog_priority("NGC 224") == 0.7
    assert score.catalog_priority("IC 434") == 0.55
    assert score.catalog_priority("Sh2 155") == 0.4
    oscuri = ("LBN 452", "LDN 935", "vdB 141", "Ced 76", "B 33", "Abell 1", "RCW 49")
    sei = ("PK 205+14.1", "WR 136", "Arp 244", "Mel 111", "HCG 92", "Cl 399",
           "SNR G74.0-8.5", "Cr 399", "CTB 1", "Berkeley 4", "StDr 1", "StDr Objet 1",
           "PuWe 1", "PN Abell 31", "DWB 111", "Gum 12", "Simeis 57", "Mandel-Wilson 5",
           "VRO 42.05.01")  # fmt: skip
    for oscuro in oscuri + sei:
        assert score.catalog_priority(oscuro) == 0.3, oscuro


def test_every_catalogue_the_parser_reads_has_its_tier():
    """Il default e' per i nomi che `parse` non legge: un catalogo che legge non ci finisce,
    o ne aggiungerne uno lo manderebbe sotto Ced in silenzio (#15)."""
    from astrolog.catalog import designation

    assert set(score.CATALOG_PRIORITY) == designation.CODES


def test_the_search_radius_covers_the_whole_ranking_metre():
    """Le due costanti vivono in moduli diversi e devono restare uguali: se il cono fosse piu'
    stretto del metro del punteggio, un oggetto che "contiene" il puntamento resterebbe fuori
    dalla ricerca e il punteggio non lo vedrebbe mai. Nessun conto lo direbbe: il candidato
    semplicemente non arriva."""
    from astrolog.spine import identify_geometry as geometry

    assert geometry.MIN_SEARCH_RADIUS_DEG >= score.SCALE_CAP_DEG


def test_the_two_answers_to_is_it_in_the_photo_use_the_same_metre():
    """L'altra coppia che vive in moduli diversi e deve restare unita: `overlaps_frame` decide
    chi resta in gara, `centering_term` quanto premio prende, e tutti e due misurano con
    `campo + raggio dell'oggetto`. Se una delle due formule cambia si separano **in silenzio**:
    un candidato scartato dal filtro avrebbe ancora preso centratura, o uno tenuto in gara
    entrerebbe con premio zero e con lui a zero il premio di luminosita', che si moltiplica.

    Dove il raggio non si sa la regola non vale, ed e' voluto: li' `overlaps_frame` si astiene
    apposta -- non si scarta un candidato per un dato che manca a noi."""
    from astrolog.spine import identify_geometry as geometry

    for fov in (0.05, 0.2, 0.694, 3.0):
        for size in (0.5, 7.74, 177.83, 400.0):
            metro = fov + size / 2.0 / 60.0
            for sep in (0.0, metro / 2.0, metro * 0.999, metro * 1.001, metro + 1.0):
                in_gara = geometry.overlaps_frame(sep, size, fov)
                premio = score.centering_term(sep, fov, size)
                assert in_gara is (premio > 0.0), f"fov={fov} size={size} sep={sep}"
            # il bordo esatto: si resta in gara, ma di centratura non ne resta piu'
            assert geometry.overlaps_frame(metro, size, fov) is True
            assert score.centering_term(metro, fov, size) == 0.0


def test_the_catalogue_a_designation_comes_from_counts():
    """Messier e Caldwell sono cataloghi di oggetti che si fotografano; LBN e Ced raccolgono
    anche nebulosette che nessuno cerca. A parita' di geometria, il catalogo curato vince."""
    assert score.catalog_priority("M 31") > score.catalog_priority("NGC 224")
    assert score.catalog_priority("NGC 224") > score.catalog_priority("Ced 76")
    # il valore, non la costante: con un default alto un nome che non si legge pareggerebbe Messier
    assert score.catalog_priority("roba a caso") == 0.2
    assert score.catalog_priority("NGC 224") > score.CATALOG_PRIORITY_DEFAULT


# --- quando non si puo' decidere ------------------------------------------------------------


def test_two_separate_objects_with_close_scores_are_ambiguous():
    """M 81 e M 82 stanno a 0,61 gradi e in un campo largo ci stanno tutte e due: quale sia il
    soggetto lo sa solo chi ha scattato. Qui l'app non tira a indovinare, chiede."""
    m81 = nel_cono(name="M 81", sep_deg=0.30, size_major_arcmin=21.63, magnitude=6.92)
    m82 = nel_cono(name="M 82", sep_deg=0.32, size_major_arcmin=10.99, magnitude=8.3)
    assert score.is_ambiguous(m81, m82, separation_deg=0.6148) is True


def test_the_same_subject_written_twice_is_not_ambiguous():
    """L'ammasso della Rosetta (C 50) e la sua nebulosa (NGC 2237) distano 0,28 gradi: sono lo
    stesso soggetto descritto due volte, non due bersagli che contendono. Chiedere qui sarebbe
    far lavorare l'utente per niente."""
    nebulosa = nel_cono(name="NGC 2237", sep_deg=0.05, size_major_arcmin=80.0, magnitude=9.0)
    # la voce si chiama `NGC 2239`: `C 50` e' una sua sigla, non il suo nome, e la priorita'
    # di catalogo legge proprio quel campo
    ammasso = nel_cono(name="NGC 2239", sep_deg=0.30, size_major_arcmin=9.3, magnitude=4.8)
    assert score.is_ambiguous(nebulosa, ammasso, separation_deg=0.2744) is False


def test_a_companion_inside_its_host_is_not_a_rival():
    """M 32 e' una nana **dentro** M 31: nei frame di M 31 c'e' sempre, e chiedere ogni volta
    quale delle due sia il soggetto sarebbe rumore. Dista 0,4039 gradi, cioe' quattro millesimi
    oltre la soglia fissa che aveva `old/`: e' il caso che ha fatto sostituire quella soglia col
    raggio, che risponde alla stessa domanda e viene dal catalogo."""
    assert score.is_ambiguous(M31, M32, separation_deg=0.4039) is False
    assert score.AMBIGUOUS_SEPARATION_DEG < 0.4039  # la soglia fissa l'avrebbe mandato a conferma


def test_a_host_bigger_than_its_guest_is_not_a_rival_either():
    """Il caso di sopra al contrario, e viene da frame veri: 40 frame di NGC 7023 (l'Iris) hanno
    nel campo LDN 1174, la nube oscura che l'avvolge. E' **il primo a stare dentro il secondo**
    -- 0,1001 gradi fra i centri contro un raggio di 0,3059 -- e guardare solo il raggio del
    primo (0,0833) mandava a conferma tutte e quaranta. La domanda giusta e' "uno contiene
    l'altro?", e non ha un verso privilegiato."""
    iris = nel_cono(name="NGC 7023", sep_deg=0.0008, size_major_arcmin=10.0, magnitude=6.8)
    nube = nel_cono(name="LDN 1174", sep_deg=0.0996, size_major_arcmin=36.71, magnitude=None)
    assert score.is_ambiguous(iris, nube, separation_deg=0.1001, fov_radius_deg=0.806) is False


def test_a_nested_pair_with_near_equal_scores_is_asked_once():
    """ADR 0038 (Marco): quando uno sta dentro l'altro e il secondo vale almeno 0,9 volte il primo,
    chi abbia scattato quale soggetto non lo dice il cielo: 37 dei 41 disaccordi dell'archivio
    erano annidati e scelti in silenzio. Voci costruite: conta il rapporto, non chi sono."""
    ospite = nel_cono(name="NGC 1", sep_deg=0.02, size_major_arcmin=60.0, magnitude=7.0)
    pari = nel_cono(name="NGC 2", sep_deg=0.05, size_major_arcmin=50.0, magnitude=7.0)
    rapporto = score.score_candidate(pari, 0.8) / score.score_candidate(ospite, 0.8)
    assert score.NESTED_SCORE_RATIO <= rapporto < 1.0
    assert score.is_ambiguous(ospite, pari, separation_deg=0.06, fov_radius_deg=0.8) is True


def test_a_nested_pair_under_the_nested_ratio_stays_silent():
    """Sotto 0,9 il primo domina: il pezzo dentro il soggetto non e' un rivale, anche se fra due
    oggetti distinti (soglia 0,6) lo sarebbe. Senza questa soglia ogni campo con un pezzo
    chiederebbe."""
    ospite = nel_cono(name="M 1", sep_deg=0.02, size_major_arcmin=60.0, magnitude=5.0)
    pezzo = nel_cono(name="NGC 2", sep_deg=0.05, size_major_arcmin=20.0, magnitude=7.0)
    rapporto = score.score_candidate(pezzo, 0.8) / score.score_candidate(ospite, 0.8)
    assert score.AMBIGUOUS_SCORE_RATIO <= rapporto < score.NESTED_SCORE_RATIO
    assert score.is_ambiguous(ospite, pezzo, separation_deg=0.06, fov_radius_deg=0.8) is False


def test_a_nested_second_worth_exactly_the_ratio_contends(monkeypatch):
    """Almeno 0,9 comprende 0,9: un secondo che vale esattamente quella frazione del primo
    chiede. I punteggi si fissano a 1,0 e 0,9, perche' due voci vere non ci cadono sopra al bit."""
    ospite = nel_cono(name="NGC 1", sep_deg=0.02, size_major_arcmin=60.0, magnitude=7.0)
    pari = nel_cono(name="NGC 2", sep_deg=0.05, size_major_arcmin=50.0, magnitude=7.0)
    fissi = {"NGC 1": 1.0, "NGC 2": score.NESTED_SCORE_RATIO}
    monkeypatch.setattr(score, "score_candidate", lambda entry, _fov=None: fissi[entry.name])
    assert score.is_ambiguous(ospite, pari, separation_deg=0.06, fov_radius_deg=0.8) is True


def test_without_a_second_or_its_distance_there_is_nothing_to_ask():
    """Un candidato solo non contende con nessuno, e senza la distanza fra i due non si sa se uno
    stia dentro l'altro: in tutti e due i casi non si chiede."""
    assert score.is_ambiguous(M31, None, separation_deg=0.4039) is False
    assert score.is_ambiguous(M31, M32, separation_deg=None) is False


def test_containment_far_from_the_frame_is_not_containment():
    """Il contenimento geometrico da solo dichiarerebbe "lo stesso soggetto" cose che stanno a
    gradi di distanza: nel catalogo vero **44 coppie**, e fra queste NGC 1977 (il Running Man)
    contro M 42, che sono due bersagli distinti che nessuno confonde. Un oggetto grande contiene
    tutto cio' che gli cade dentro, e "gli appartiene" e' un'altra
    domanda -- quella sta fra le idee (`docs/idee.md`).

    Percio' il contenimento vale solo se i due sono vicini **rispetto all'inquadratura**, e il
    metro viene dalla foto invece che da una soglia: NGC 1977 dista 0,5454 gradi da M 42 e la
    foto ha raggio 0,2043, quindi si chiede. Senza campo noto non si pretende: `overlaps_frame`
    fa lo stesso, non si scarta per un dato che manca a noi."""
    running = nel_cono(name="NGC 1977", sep_deg=0.0, size_major_arcmin=10.2, magnitude=None)
    m42 = nel_cono(name="M 42", sep_deg=0.5453, size_major_arcmin=90.0, magnitude=4.0)
    assert score.is_ambiguous(running, m42, separation_deg=0.5454, fov_radius_deg=0.2043) is True
    # la stessa coppia in una foto larga abbastanza da contenerli tutti e due: uno dentro l'altro,
    # M 42 in testa, e il Running Man vale 0,874 di lui, sotto la soglia degli annidati
    assert score.is_ambiguous(m42, running, separation_deg=0.5454, fov_radius_deg=1.5) is False


def test_without_a_size_the_old_fixed_threshold_still_answers():
    """Se non si sa la dimensione di **nessuno dei due**, il raggio non si puo' calcolare: si
    ricade sulla soglia fissa invece di lasciar passare tutto."""
    # due voci senza dimensione, a pari scarto dal puntamento: quanto distino **fra loro**
    # dipende da che angolo stanno, e con questi scarti va da 0,01 a 0,91 gradi
    uno = nel_cono(name="Ced 76", sep_deg=0.45, size_major_arcmin=None, magnitude=None)
    # un catalogo minore: a pari punteggio due annidati si chiedono comunque (ADR 0038)
    altro = nel_cono(name="PK 77", sep_deg=0.46, size_major_arcmin=None, magnitude=None)
    rapporto = score.score_candidate(altro) / score.score_candidate(uno)
    assert score.AMBIGUOUS_SCORE_RATIO <= rapporto < score.NESTED_SCORE_RATIO
    assert score.is_ambiguous(uno, altro, separation_deg=0.9) is True  # due oggetti: si chiede
    assert score.is_ambiguous(uno, altro, separation_deg=0.2) is False  # a ridosso: uno solo
    # e la soglia fissa non e' una scorciatoia per saltare l'inquadratura: gli stessi due, in
    # una foto piu' stretta della loro distanza, tornano a essere due. Sono 6.254 voci su
    # 22.080 a non avere dimensione, ed e' il clutter che affolla proprio i campi stretti.
    assert score.is_ambiguous(uno, altro, separation_deg=0.2, fov_radius_deg=0.05) is True


def test_the_winner_is_weighed_with_the_frame_it_is_centred_in():
    """Il rapporto confronta due punteggi presi **con la stessa inquadratura**. Il primo, ben
    centrato in un campo noto, guadagna il termine di centratura: pesarlo senza campo lo
    abbasserebbe da 4,28 a 2,54, e un secondo da 1,85 diventerebbe un rivale da chiedere.
    Voci costruite: conta solo la geometria, non chi sono."""
    centrato = nel_cono(name="NGC 1", sep_deg=0.01, size_major_arcmin=24.0, magnitude=4.8)
    discosto = nel_cono(name="NGC 2", sep_deg=0.4, size_major_arcmin=10.0, magnitude=9.0)
    assert score.is_ambiguous(centrato, discosto, separation_deg=0.4, fov_radius_deg=0.8) is False


def test_one_candidate_alone_is_never_ambiguous():
    assert score.is_ambiguous(M31, None, separation_deg=None) is False


def test_a_rival_whose_distance_is_unknown_does_not_contend():
    """Senza la distanza fra i due non si sa se uno sta dentro l'altro: non si chiede, anche a
    punteggio pari."""
    gemello = nel_cono(name="NGC 1", sep_deg=0.3, size_major_arcmin=10.0, magnitude=9.0)
    assert score.is_ambiguous(gemello, gemello, separation_deg=None) is False


def test_a_score_exactly_at_the_ratio_contends(monkeypatch):
    """La soglia e' "almeno": un secondo che vale esattamente il rapporto del primo si chiede."""
    gemello = nel_cono(name="NGC 1", sep_deg=0.3, size_major_arcmin=10.0, magnitude=9.0)
    # rapporto a 1: due gemelli lontani stanno proprio sulla soglia
    monkeypatch.setattr(score, "AMBIGUOUS_SCORE_RATIO", 1.0)
    assert score.is_ambiguous(gemello, gemello, separation_deg=5.0) is True


@pytest.mark.parametrize(
    ("grande", "piccolo", "fra_loro", "campo", "stesso"),
    [
        (12.0, None, 0.1, None, True),  # proprio sul raggio del piu' grande (0,1 gradi)
        (30.0, None, 0.2, 0.2, True),  # proprio sul bordo del campo
        (None, None, 0.4, None, False),  # senza misure, la soglia fissa non e' compresa
        (0.6, None, 0.3, None, False),  # 0,6' e' una misura vera, non "senza misura"
    ],
)
def test_the_same_subject_bounds_are_inclusive_where_written(
    grande, piccolo, fra_loro, campo, stesso
):
    """Nightly 48778550796: nessuna prova stava sui bordi di `_is_inside`."""
    a = nel_cono(name="NGC 1", size_major_arcmin=grande)
    b = nel_cono(name="NGC 2", size_major_arcmin=piccolo)
    assert score._is_inside(a, b, fra_loro, campo) is stesso


def test_a_field_of_zero_is_an_unknown_field():
    m31 = nel_cono(name="M 31", sep_deg=0.1, size_major_arcmin=177.83, magnitude=3.44)
    assert score.centering_term(0.1, 0.0, 177.83) == 0.5
    assert score.score_candidate(m31, 0.0) == score.score_candidate(m31, None)


def test_a_competitive_score_is_needed_and_not_just_two_distinct_objects():
    """L'ambiguita' vuole **tutte e due** le condizioni. Due oggetti ben separati ma con
    punteggi lontani non sono un dubbio: il primo ha vinto, e chiedere sarebbe far lavorare
    l'utente per niente. E' la soglia sul rapporto a dirlo, e senza di lei ogni campo affollato
    finirebbe a conferma."""
    grosso = nel_cono(name="M 31", sep_deg=0.0, size_major_arcmin=177.83, magnitude=3.44)
    minuscolo = nel_cono(name="LDN 1", sep_deg=1.5, size_major_arcmin=2.0, magnitude=None)
    assert score.is_ambiguous(grosso, minuscolo, separation_deg=1.5, fov_radius_deg=2.0) is False

    rapporto = score.score_candidate(minuscolo, 2.0) / score.score_candidate(grosso, 2.0)
    assert rapporto < score.AMBIGUOUS_SCORE_RATIO  # e' proprio la soglia a decidere, qui

    quasi_pari = nel_cono(name="NGC 224", sep_deg=0.1, size_major_arcmin=150.0, magnitude=3.6)
    assert score.is_ambiguous(grosso, quasi_pari, separation_deg=1.5, fov_radius_deg=2.0) is True
