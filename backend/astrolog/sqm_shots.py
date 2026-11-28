"""Which shots sky brightness is for (ADR 0022 point 8), alone: the stage and the site's sky read
it, and the stage rewrites the site's sky."""

# Mono behind L, colour behind no filter or a broad one; a filter answered later changes the set.
# c the card, p the spelling; your filter by its band (`filters.passband`, from its bands).
SQM_SHOTS = (
    "((c.bayer = 1 AND (c.filter IS NULL OR p.standard IN ('l', 'uvir', 'none')"
    "   OR EXISTS (SELECT 1 FROM filters AS fi WHERE fi.name = p.filter_name"
    "   AND fi.passband IN ('L', 'OSC_UVIR'))))"
    " OR (ifnull(c.bayer, 0) = 0 AND (p.standard = 'l'"
    "   OR EXISTS (SELECT 1 FROM filters AS fi WHERE fi.name = p.filter_name"
    "   AND fi.passband = 'L'))))"
)
