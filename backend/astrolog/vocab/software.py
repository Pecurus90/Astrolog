"""The program names live in `pipeline/software.py` (step 40.7): the scan writes the rewrite mark
with them. Kept here for the spine's readers until the cut (40.11)."""

from ..pipeline.software import (
    SOFTWARE_PATTERNS,
    Software,
    normalize_software,
    telescope_is_mount,
)

__all__ = ["SOFTWARE_PATTERNS", "Software", "normalize_software", "telescope_is_mount"]
