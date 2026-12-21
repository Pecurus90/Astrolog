"""Un modello dell'API copiato da una dataclass del dominio ne porta gli stessi campi: un campo
aggiunto da una parte sola non arriva alla pagina, o la pagina lo aspetta e non c'e'."""

import dataclasses

import pytest
from pydantic import BaseModel

from astrolog import place
from astrolog.api import (
    models_night_plan,
    models_planner,
    models_planner_frame,
    models_projects,
    models_review_groups,
    models_selection,
    models_site,
    models_year,
)
from astrolog.selection import rules
from astrolog.spine import (
    frame_proofs,
    night_block,
    night_setup,
    planner_list,
    planner_object,
    planner_search,
    planner_setups,
    project_panels,
    year,
)

# (modello, dataclass, campi della dataclass che il modello lascia fuori)
TWINS: list[tuple[type[BaseModel], type, frozenset[str]]] = [
    (models_planner.SkyWhere, planner_object.Where, frozenset()),
    (models_planner.SkyTrackPoint, planner_object.TrackPoint, frozenset()),
    (models_planner.ListShot, planner_list.Shot, frozenset()),
    # the magnitude only sorts the hits
    (models_planner.NameRow, planner_search.NameHit, frozenset({"magnitude"})),
    (models_site.PlaceOut, place.Place, frozenset()),
    (models_year.YearMonthOut, year.Month, frozenset()),
    (models_year.YearFilterOut, year.FilterShare, frozenset()),
    (models_year.YearFilterRowOut, year.FilterRow, frozenset()),
    (models_year.YearOut, year.Year, frozenset()),
    (models_selection.ExpressionOut, rules.Written, frozenset()),
    (models_review_groups.FrameRig, frame_proofs.FrameRig, frozenset()),
    (models_projects.Framing, project_panels.Framing, frozenset()),
    (models_planner_frame.SamplingOut, planner_setups.Sampling, frozenset()),
    (models_planner_frame.TrialIn, planner_setups.Trial, frozenset()),
    (models_night_plan.Why, night_block.Why, frozenset()),
    (models_night_plan.Conflict, night_block.Conflict, frozenset()),
    (models_night_plan.Totals, night_block.Totals, frozenset()),
    # the rows changed tonight reach the page as `Block.rounds_changed`
    (models_night_plan.Band, night_block.Band, frozenset({"changed"})),
    (models_night_plan.PluginBand, night_block.Band, frozenset({"changed"})),
    (models_night_plan.NightSetupIn, night_setup.NightSetup, frozenset()),
]


@pytest.mark.parametrize(
    ("model", "twin", "left_out"), TWINS, ids=[model.__name__ for model, _, _ in TWINS]
)
def test_the_model_has_the_fields_of_its_dataclass(
    model: type[BaseModel], twin: type, left_out: frozenset[str]
) -> None:
    fields = {field.name for field in dataclasses.fields(twin)}
    assert left_out <= fields
    assert set(model.model_fields) == fields - left_out
