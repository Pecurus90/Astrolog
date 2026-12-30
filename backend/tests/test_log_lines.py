"""A line of the log (`log.JsonLines`): what an event carries lands in the JSON as it is."""

import json
import logging
import pathlib
import sys

from astrolog.log import JsonLines


def _record(**extra):
    record = logging.LogRecord("astrolog.scan", logging.WARNING, "f.py", 1, "%s \u00e8 l\u00ec",
                               ("Citt\u00e0",), None)  # fmt: skip
    record.created = 1_798_600_000.25
    record.__dict__.update(extra)
    return record


def test_a_line_has_the_instant_the_level_who_speaks_and_the_fields_of_the_event():
    line = JsonLines().format(_record(where=pathlib.PurePosixPath("/a"), n=3, _inside=1))
    assert line == (
        '{"t": "2026-12-30T03:06:40.250+00:00", "level": "WARNING", "logger": "astrolog.scan",'
        ' "msg": "Citt\u00e0 \u00e8 l\u00ec", "where": "/a", "n": 3}'
    )


def test_an_error_carries_its_traceback():
    try:
        raise ValueError("boh")
    except ValueError:
        record = _record(exc_info=sys.exc_info())
    row = json.loads(JsonLines().format(record))
    assert row["exc"].startswith("Traceback")
    assert row["exc"].endswith("ValueError: boh")
