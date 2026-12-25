"""Every list the Ricerca keeps whole, by its key: what the routes serve and the hourly round reads
again."""

from . import binaries, exoplanets, variables
from .lists import Listed

# What the routes and the round go through.
LISTS: dict[str, Listed] = {x.key: x for x in (binaries.LIST, exoplanets.LIST, variables.LIST)}
