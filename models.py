from dataclasses import dataclass
from enum import Enum
from typing import List, Dict


# Enum class that defines the zones types
class ZoneType(str, Enum):
    normal = "normal"
    blocked = "blocked"
    restricted = "restricted"
    priority = "priority"


# a data class so save the Zone metadata (Nodes)
@dataclass
class Zone:
    name: str
    x: int
    y: int
    is_start: bool
    is_end: bool
    zone_type: ZoneType
    max_drones: int
    color: str | None

    @property
    def movement_cost(self) -> int:
        # return 1 for normal and priority and return 2 for restricted
        # raise error for the blocked zones
        if self.zone_type == ZoneType.blocked:
            raise ValueError(f"Zone '{self.name}' "
                             f"is BLOCKED and cannot be entered.")
        if self.zone_type == ZoneType.restricted:
            return 2
        return 1

    def effective_capacity(self) -> float | int:
        """Return actual capacity, with start/end exception.

        The start and end hubs accept unlimited drones by spec.

        Returns:
            infinity for start/end zones, max_drones otherwise.
        """
        if self.is_start or self.is_end:
            return float('inf')
        return self.max_drones

    # __hash__ is used so we can use the class in sets and dicts in our code
    # for easier acces
    def __hash__(self) -> int:
        return hash(self.name)


# data class to store the connection (Edges)
@dataclass
class Connection:
    zone1: Zone
    zone2: Zone
    max_link_capacity: int = 1


# Data class to save all the previous data for easier acces inside our code
@dataclass(frozen=True)
class Data:
    nb_drones: int
    zones: Dict[str, Zone]
    connections: List[Connection]
