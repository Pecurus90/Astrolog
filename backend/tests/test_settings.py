"""Le preferenze, il timbro del primo avvio, e cio' che manca per fare le notti.

Il wizard e' una superficie e nascera' col frontend: qui si prova cio' che la superficie usa
-- i passi, un timbro, e un'app che a mani vuote funziona e dice cosa le manca.

test-tolto: test_wizard_three_steps_and_the_stamp -- rinominata: il primo avvio ha un passo in piu'
"""

import pytest

from astrolog.api import settings as settings_api

ASIAGO = {"name": "Asiago", "latitude": 45.8667, "longitude": 11.5167}


# tutte le prove di questo file sono al sito buio: nessun servizio risponde
pytestmark = pytest.mark.usefixtures("offline")


def settings(client_vuoto):
    r = client_vuoto.get("/api/v1/settings")
    assert r.status_code == 200, r.text
    return r.json()


def patch(client_vuoto, **values):
    r = client_vuoto.patch("/api/v1/settings", json={"values": values})
    assert r.status_code == 200, r.text
    return r.json()


def test_settings_user_name(client_vuoto):
    """Il nome resta scritto se lo si scrive, e se non lo si scrive non c'e' un ripiego:
    niente "Utente", niente nome del computer."""
    assert settings(client_vuoto)["values"]["user_name"] is None

    assert patch(client_vuoto, user_name="Marco")["values"]["user_name"] == "Marco"
    assert settings(client_vuoto)["values"]["user_name"] == "Marco"  # e resta scritto

    assert patch(client_vuoto, user_name=None)["values"]["user_name"] is None


def test_the_settings_come_with_their_factory_values(client_vuoto):
    values = settings(client_vuoto)["values"]
    assert values["language"] == "it"
    assert values["sky_service_key"] is None
    assert values["onboarding_done_at"] is None


def test_a_changed_threshold_still_shows_its_factory_value(client_vuoto):
    """Impostazioni > Planner writes "partenza 30°" beside the field and can put it back."""
    out = patch(client_vuoto, planner_alt_deg=40, moon_narrow_days=9)
    assert out["values"]["planner_alt_deg"] == 40
    assert out["factory"]["planner_alt_deg"] == 30
    assert out["factory"]["moon_narrow_days"] == 7
    assert out["factory"]["planner_twilight"] == "astronomical"
    assert "user_name" not in out["factory"]  # no factory value, nothing to put back


def test_an_unknown_setting_or_a_wrong_type_is_refused(client_vuoto):
    """Le chiavi sono un elenco chiuso: si respinge qui, dove si puo' rispondere col motivo."""
    r = client_vuoto.patch("/api/v1/settings", json={"values": {"colore_preferito": "blu"}})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "unknown_setting"

    r = client_vuoto.patch("/api/v1/settings", json={"values": {"user_name": 7}})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "wrong_type"

    assert settings(client_vuoto)["values"]["user_name"] is None  # e non ha scritto niente


def test_theme_and_language_are_closed_choices(client_vuoto):
    """Tema e lingua si salvano e si leggono; fuori dalle scelte del foglio e delle lingue attive
    si respinge. Automatico arriva col passo Tema del Primo avvio (tavola v82)."""
    values = settings(client_vuoto)["values"]
    assert (values["theme_mode"], values["theme_accent"]) == ("scuro", "ambra")

    values = patch(client_vuoto, theme_mode="chiaro", theme_accent="corallo", language="en")[
        "values"
    ]
    assert values["theme_mode"] == "chiaro"
    assert values["theme_accent"] == "corallo"
    assert values["language"] == "en"

    for key, value in (("theme_mode", "notte"), ("theme_accent", "viola"), ("language", "de")):
        r = client_vuoto.patch("/api/v1/settings", json={"values": {key: value}})
        assert r.status_code == 422 and r.json()["detail"]["code"] == "wrong_type", key


def test_research_is_on_until_switched_off(client_vuoto):
    """Impostazioni > Generale: one switch for the whole Ricerca section, 0 or 1 alone."""
    assert settings(client_vuoto)["values"]["research_on"] == 1
    assert patch(client_vuoto, research_on=0)["values"]["research_on"] == 0
    r = client_vuoto.patch("/api/v1/settings", json={"values": {"research_on": 2}})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "wrong_type"


def test_automatic_without_a_site_does_not_know_the_hour(client_vuoto):
    """Automatico si scrive; senza sito ne' calendario il modo di adesso e' «non so» (null), mai
    inventato; con un modo fisso il campo non c'e' (lo dice theme_mode)."""
    assert settings(client_vuoto)["theme_now"] is None
    assert patch(client_vuoto, theme_mode="automatico")["values"]["theme_mode"] == "automatico"
    assert settings(client_vuoto)["theme_now"] is None
    # tavola v82: senza sito Automatico si spegne e dice perche'
    assert settings(client_vuoto)["theme_site"] is None


def test_a_refused_write_leaves_the_good_keys_alone(client_vuoto):
    """Una scrittura o passa intera o non passa: meta' preferenze scritte sarebbe peggio.

    Due modi di essere respinta, e il secondo e' quello che conta: la chiave sconosciuta si
    ferma prima di scrivere, il tipo sbagliato si scopre a scrittura gia' cominciata -- e li'
    la chiave buona che l'ha preceduta deve tornare indietro."""
    r = client_vuoto.patch("/api/v1/settings", json={"values": {"user_name": "Marco", "boh": "x"}})
    assert r.status_code == 422
    assert settings(client_vuoto)["values"]["user_name"] is None

    r = client_vuoto.patch("/api/v1/settings", json={"values": {"language": "en", "user_name": 7}})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "wrong_type"
    assert settings(client_vuoto)["values"]["language"] == "it"  # la buona e' tornata indietro


@pytest.mark.parametrize(
    ("chiave", "segue"),
    [
        ("user_name", []),
        ("moon_good_pct", ["_moon_rule_changed"]),
        ("moon_above_deg", ["_moon_rule_changed", "project_ahead.follow"]),
        ("planner_alt_deg", ["forecast_follows", "project_ahead.follow"]),
        ("weather_model", ["project_tonight.refresh"]),
        ("nina_dither_every", ["download_times.follow"]),
        ("language", ["body_names.follow_language", "object_candidates.write"]),
    ],
)
def test_each_key_rewrites_what_it_judged_and_nothing_else(monkeypatch, chiave, segue):
    """Chi segue ogni chiave, con la connessione di chi scrive e la sera di casa dove serve."""
    conn, fatti = object(), []
    monkeypatch.setattr(settings_api, "home_tonight", lambda c: ("stasera", c))
    for nome in (
        "_moon_rule_changed", "forecast_follows", "project_ahead.follow",
        "project_tonight.refresh", "download_times.follow", "body_names.follow_language",
        "object_candidates.write",
    ):  # fmt: skip
        monkeypatch.setattr(
            f"astrolog.api.settings.{nome}", lambda *a, nome=nome: fatti.append((nome, *a))
        )
    settings_api._what_follows(conn, {chiave: 1}.keys())
    con_la_sera = {"project_ahead.follow", "project_tonight.refresh"}
    sera = (("stasera", conn),)
    assert fatti == [(n, conn, *(sera if n in con_la_sera else ())) for n in segue]


def test_no_site_no_nights_and_it_says_so(client_vuoto):
    """A mani vuote l'app funziona -- cataloga e cerca -- ma le notti non nascono, e lo DICE
    con un motivo invece di inventarsi un sito."""
    # si guarda il sito e non l'elenco intero: li' dentro finisce tutto cio' che manca, e
    # nella suite manca sempre anche il solver (`conftest.dentro_il_recinto`)
    assert "no_active_site" in settings(client_vuoto)["missing"]

    client_vuoto.post("/api/v1/sites", json=ASIAGO)
    assert "no_active_site" not in settings(client_vuoto)["missing"]


def test_sites_without_a_home_one_are_not_enough(client_vuoto):
    """Le notti nascono nel fuso del sito predefinito. Se si cancella proprio quello, restano dei
    siti ma nessuno e' predefinito: l'app lo chiede invece di eleggerne uno da sola."""
    casa = client_vuoto.post("/api/v1/sites", json=ASIAGO).json()
    monte = client_vuoto.post(
        "/api/v1/sites", json={**ASIAGO, "name": "Monte Grappa", "longitude": 11.80}
    ).json()
    assert casa["is_default"] is True and monte["is_default"] is False

    client_vuoto.delete(f"/api/v1/sites/{casa['id']}")
    assert "no_active_site" in settings(client_vuoto)["missing"]

    client_vuoto.post(f"/api/v1/sites/{monte['id']}/default")
    assert "no_active_site" not in settings(client_vuoto)["missing"]


def test_wizard_steps_and_the_stamp(client_vuoto, tmp_path):
    """I passi -- come mi chiamo, da dove osservo, dove stanno i file, la chiave Meteoblue -- e poi
    il timbro.
    Il timbro e' una data scritta, non un'euristica: "sembra vuoto" tornerebbe vero mesi
    dopo, dopo un azzeramento, e il wizard ricomparirebbe da solo."""
    prima = settings(client_vuoto)
    assert prima["wizard_done"] is False and "no_active_site" in prima["missing"]

    patch(client_vuoto, user_name="Marco")
    assert client_vuoto.post("/api/v1/sites", json=ASIAGO).status_code == 201
    cartella = tmp_path / "archivio"
    cartella.mkdir()
    r = client_vuoto.post("/api/v1/folders", json={"root_path": str(cartella)})
    assert r.status_code == 201, r.text

    dopo = client_vuoto.post("/api/v1/settings/wizard-done")
    assert dopo.status_code == 200
    timbro = dopo.json()["values"]["onboarding_done_at"]
    assert timbro and dopo.json()["wizard_done"] is True

    # riaprirlo dalle Impostazioni non riscrive il timbro: la prima volta e' una sola
    assert (
        client_vuoto.post("/api/v1/settings/wizard-done").json()["values"]["onboarding_done_at"]
        == timbro
    )


def test_skipping_the_wizard_stamps_it_just_the_same(client_vuoto):
    """Chi lo salta non se lo ritrova domani: saltare e completare scrivono lo stesso timbro.
    E l'app resta usabile: dice solo che senza un sito le notti non nascono."""
    assert client_vuoto.post("/api/v1/settings/wizard-done").status_code == 200
    stato = settings(client_vuoto)
    assert stato["wizard_done"] is True
    assert "no_active_site" in stato["missing"]
