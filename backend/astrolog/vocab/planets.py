"""How much a transiting planet wants to be shot, in ExoClock's words."""

# How much it wants a planet, most first.
EXOCLOCK = ("alert", "high", "medium", "low")  # [C ExoClock, Database, Priorities]
# A planet of the NASA archive ExoClock does not follow.
UNFOLLOWED = "unfollowed"
# Every priority, in the proposals' order.
PRIORITIES = (*EXOCLOCK, UNFOLLOWED)
