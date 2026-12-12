"""The kinds of instrument: the words of the `instruments.kind` CHECK, in its order."""

from enum import StrEnum


# One member per kind: a rule elsewhere names it instead of repeating the string.
class InstrumentKind(StrEnum):
    """The kind of piece of gear: optics, camera, mount, reducer, wheel, guiding, focuser,
    spacer."""

    OPTICS = "optics"
    CAMERA = "camera"
    MOUNT = "mount"
    REDUCER = "reducer"
    FILTER_WHEEL = "filter_wheel"
    GUIDE_SCOPE = "guide_scope"
    GUIDE_CAMERA = "guide_camera"
    FOCUSER = "focuser"
    OAG = "oag"
    SPACER = "spacer"


# The kinds a rig is made of: its key (`optics|camera|focal`), and the pieces its frames reach.
RIG_KINDS = (InstrumentKind.OPTICS, InstrumentKind.CAMERA)


# The words of the `instruments.optical_design` CHECK (ADR 0021).
class OpticalDesign(StrEnum):
    """The design of an optics: refractor, Newtonian, SCT, RC, Maksutov, camera lens, or other."""

    REFRACTOR = "refractor"
    NEWTONIAN = "newtonian"
    SCT = "sct"
    RC = "rc"
    MAKSUTOV = "maksutov"
    CAMERA_LENS = "camera_lens"
    OTHER = "other"


# The words of the `filter_size` CHECKs, wheel and filter alike (ADR 0021).
class FilterSize(StrEnum):
    """A filter's size: 1.25 inch, 31 mm, 36 mm, 2 inch, or 50 mm square."""

    INCH_1_25 = "1.25in"
    MM_31 = "31mm"
    MM_36 = "36mm"
    INCH_2 = "2in"
    MM_50_SQUARE = "50mm_square"
