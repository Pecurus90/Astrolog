"""La lista dei sensori del setup di prova (planner.md, "Il setup"): una riga per geometria, solo
camere astronomiche dedicate, l'uso dichiarato dal produttore, i frame veri ci cadono dentro."""

import io
import json

import pytest

from astrolog.pipeline.scanner import read_header
from astrolog.vocab import sensors
from astrolog.vocab.sensors import Use
from conftest import HEADER_CORPUS, corpus_lines, fits_bytes

SAME = 0.01  # [D planner.md:96: a real frame falls on a row within 1%]


def _close(a: float, b: float) -> bool:
    return abs(a - b) <= SAME * max(a, b)


def _same_geometry(a: sensors.Sensor, b: sensors.Sensor) -> bool:
    return (
        a.pixel_um == b.pixel_um
        and _close(a.width_px, b.width_px)
        and _close(a.height_px, b.height_px)
    )


def test_every_row_is_whole_and_says_its_source():
    rows = sensors.all_sensors()
    assert len(rows) >= 30
    assert len({r.id for r in rows}) == len(rows)
    for r in rows:
        assert r.pixel_um > 0 and r.width_px > 0 and r.height_px > 0, r.id
        assert r.url.startswith("https://"), r.id
        assert r.said, r.id
        assert r.color in {"mono", "color", "both", None}, r.id


def test_one_row_per_geometry():
    rows = sensors.all_sensors()
    for i, a in enumerate(rows):
        for b in rows[i + 1 :]:
            assert not _same_geometry(a, b), (a.id, b.id)


def test_millimetres_are_derived_from_pixels():
    imx571 = next(r for r in sensors.all_sensors() if r.id == "imx571")
    assert imx571.width_mm == pytest.approx(6224 * 3.76 / 1000)
    assert imx571.height_mm == pytest.approx(4168 * 3.76 / 1000)


@pytest.mark.parametrize("name", ["asiair_am3.txt", "asiair_asi2600.txt", "nina.txt"])
def test_a_real_frame_of_an_astronomy_camera_falls_on_a_row(name):
    header = read_header(io.BytesIO(fits_bytes(corpus_lines(name))))
    assert header is not None
    cards = header.cards
    binning = int(cards.get("XBINNING") or 1)
    pixel = float(cards["XPIXSZ"]) / binning
    width, height = int(cards["NAXIS1"]) * binning, int(cards["NAXIS2"]) * binning
    found = [
        r
        for r in sensors.all_sensors()
        if abs(r.pixel_um - pixel) < 0.01
        and _close(r.width_px, width)
        and _close(r.height_px, height)
    ]
    assert found, (name, cards.get("INSTRUME"), pixel, width, height)


def test_the_corpus_holds_only_the_frames_named_here_or_a_reflex():
    """A new real header joins the test above, or is a reflex left out (planner.md:93)."""
    named = {"asiair_am3.txt", "asiair_asi2600.txt", "nina.txt"}
    reflex = {"asiair.txt"}
    assert {p.name for p in HEADER_CORPUS.glob("*.txt")} == named | reflex


def test_groups_open_on_the_use_asked_and_drop_the_empty():
    order = [g.use for g in sensors.groups(Use.SOLAR)]
    assert order == [Use.SOLAR, Use.PLANETARY, Use.DEEP_SKY, Use.OTHER]
    order = [g.use for g in sensors.groups(Use.PLANETARY)]
    assert order == [Use.PLANETARY, Use.SOLAR, Use.DEEP_SKY, Use.OTHER]
    order = [g.use for g in sensors.groups(Use.DEEP_SKY)]
    assert order == [Use.DEEP_SKY, Use.PLANETARY, Use.SOLAR, Use.OTHER]


def test_a_sensor_of_two_uses_sits_in_both_and_the_largest_comes_first():
    by_use = {g.use: [r.id for r in g.sensors] for g in sensors.groups(Use.DEEP_SKY)}
    assert "imx183" in by_use[Use.DEEP_SKY] and "imx183" in by_use[Use.SOLAR]
    assert "imx411" in by_use[Use.OTHER]
    for g in sensors.groups(Use.DEEP_SKY):
        areas = [r.width_mm * r.height_mm for r in g.sensors]
        assert areas == sorted(areas, reverse=True), g.use


def test_an_unreadable_file_is_an_empty_list(tmp_path):
    bad = tmp_path / "sensors.json"
    bad.write_text("{", encoding="utf-8")
    assert sensors.read(bad) == ()
    bad.write_text(json.dumps({"sensors": [{"id": "x"}]}), encoding="utf-8")
    assert sensors.read(bad) == ()


def test_a_file_is_read_whole_largest_first(tmp_path):
    """Nightly 48778550796: `all_sensors` e' in cache, `read` non era mai provato sul serio."""
    riga = {"id": "piccolo", "name": "IMX 1", "pixel_um": 2, "width_px": "100", "height_px": 80,
            "color": "mono", "uses": ["other", "solar"], "url": "https://a",
            "said": "dice"}  # fmt: skip
    grande = {**riga, "id": "grande", "pixel_um": 4, "uses": ["other"], "color": None}
    file = tmp_path / "sensors.json"
    file.write_text(json.dumps({"sensors": [riga, grande]}), encoding="utf-8")
    letti = sensors.read(file)
    assert [s.id for s in letti] == ["grande", "piccolo"]
    assert letti[1] == sensors.Sensor(
        "piccolo", "IMX 1", 2.0, 100, 80, "mono", (Use.SOLAR,), "https://a", "dice"
    )
    assert letti[0].uses == () and letti[0].color is None
    assert sensors.read() == sensors.all_sensors()


def test_every_light_has_its_source_and_every_sensor_listed_has_its_light():
    righe = json.loads(sensors.FILE.read_text(encoding="utf-8"))["light"]
    for nome, riga in righe.items():
        assert riga["url"].startswith("https://"), nome
        luce = sensors.Light(riga["adc_bits"], riga["qe_pct"], riga["full_well_e"])
        assert luce != sensors.Light(), nome
        assert sensors.light_of(nome, None, None, None) == luce
        assert luce.adc_bits in {None, 10, 12, 14, 16} and 0 < (luce.qe_pct or 50) <= 100, nome
        assert (luce.full_well_e or 5000) >= 5000, nome
    assert "IMX662" not in righe and "IMX485" not in righe  # nessuna pagina letta ne parla


L = sensors.Light


@pytest.mark.parametrize(
    "scritto, geometria, luce",
    [
        ("imx571", (None, None, None), L(16, 91, 50000)),
        ("Sony IMX533 mono", (3.76, 6248, 4176), L(14, 91, 50000)),  # il nome vince
        ("Sony, non so", (3.76, 6248, 4176), L()),
        (None, (3.76, 6248, 4176), L(16, 91, 50000)),
        ("", (3.79, 6248, 4176), L(16, 91, 50000)),
        (None, (3.85, 6248, 4176), L()),
        (None, (3.76, 6400, 4176), L()),
        (None, (3.76, 6248, 4300), L()),
        (None, (4.63, 4144, 2822), L(14, 75, 63700)),  # l'IMX492 in bin 2 non conta
        (None, (5.86, 1920, 1200), L(12, 77, 32000)),
        (None, (2.9, 3840, 2160), L()),  # IMX585 o IMX485: del secondo non si sa
        (None, (3.75, 1280, 960), L(12)),  # IMX225 e AR0130 hanno in comune i bit
        ("IMX464 IMX664", (None, None, None), L(12, 91, 12000)),  # il caso che satura prima
        (None, (None, 6248, 4176), L()),
        (None, (3.76, None, 4176), L()),
        (None, (3.76, 6248, None), L()),
        (None, (None, None, None), L()),
    ],
)
def test_the_light_of_a_camera_is_its_sensor_s(scritto, geometria, luce):
    assert sensors.light_of(scritto, *geometria) == luce


def test_an_unreadable_light_is_none_for_all(tmp_path):
    rotto = tmp_path / "sensors.json"
    for testo in ("{", '{"sensors": []}', '{"light": []}', '{"light": {"X": {"adc_bits": 12}}}'):
        rotto.write_text(testo, encoding="utf-8")
        assert sensors.read_light(rotto) == {}
    assert sensors.read_light(tmp_path / "manca.json") == {}


def test_a_use_without_its_own_order_opens_on_deep_sky():
    altri = [g.use for g in sensors.groups(Use.OTHER)]
    assert altri == [g.use for g in sensors.groups(Use.DEEP_SKY)]
