"""The count every page gives a group of frames: how many, their time, how many say no time."""

from pydantic import BaseModel, Field


class Counted(BaseModel):
    """Frames, their time and the untimed ones, counted by the same rule on every page."""

    frames: int = Field(description="How many frames, rewritten copies excluded.")
    integration_s: float = Field(
        description="The sum of the frames' time, in seconds; on screen it reads in hours."
    )
    untimed: int = Field(
        description="How many of those frames do not say how long they lasted: they do not count "
        "as zero."
    )
