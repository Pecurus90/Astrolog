"""The program names live in `pipeline/software.py`: the scan writes the rewrite mark with them.
The spine reads them here, its one declared door to them (ADR 0030)."""

from ..pipeline.software import (
    SOFTWARE_PATTERNS,
    Software,
    normalize_software,
    telescope_is_mount,
)

__all__ = ["SOFTWARE_PATTERNS", "Software", "normalize_software", "telescope_is_mount"]
