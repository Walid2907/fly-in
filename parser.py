from typing import Dict, List, Any, Optional
from models import ZoneType, Zone, Connection, Data
from Errors import MapError


class Map_parser:
    """
    Parses a map definition file into zones,
    connections, and drone config.
    """
    def __init__(self, file_name: str):
        self.file_name = file_name

    def extract_metadata(self, value: str, line_num: int) -> tuple[str, dict]:
        """
        Split a value string into its base content and
        metadata dict from an optional [...] block.
        """
        metadata: Dict[str, Any] = {}

        if "[" in value:
            base, attrs = value.split("[", 1)
            if "[" in attrs or attrs.count("]") > 1:
                raise MapError(f"Line {line_num}: Only single [...] "
                               f"brackets are allowed")

            if not attrs.endswith("]"):
                raise MapError(f"Line {line_num}: Unclosed metadata bracket")

            attrs = attrs.removesuffix("]").strip()
            metadata = self.parse_metadata(attrs, line_num)
        else:
            base = value.strip()

        return base.strip(), metadata

    def parse_metadata(self, attrs_str: str, line_num: int) -> Dict[str, Any]:
        """
        Parse a space-separated string of key=value pairs into a dict,
        casting digits to int.
        """
        attrs_dict: Dict[str, Any] = {}
        for var in attrs_str.split():
            if "=" not in var:
                raise MapError(f"Line {line_num}: Invalid metadat syntax")
            key, value = var.split("=", 1)
            if value.isdigit():
                attrs_dict[key] = int(value)
            else:
                attrs_dict[key] = value
        return attrs_dict

    def parse_zone(self, hub_type: str, value: str, line_num: int) -> Zone:
        """Parse a hub line ('name x y [metadata]') into a Zone object."""
        metadata: Dict[str, Any] = {}
        is_start = False
        is_end = False
        if hub_type == "start_hub":
            is_start = True
        elif hub_type == "end_hub":
            is_end = True

        zone, metadata = self.extract_metadata(value, line_num)
        invalid_keys = set(metadata.keys()) - {"zone", "color", "max_drones"}
        if invalid_keys:
            raise MapError(f"Line {line_num}: Invalid "
                           f"zone metadata keys: {invalid_keys}")

        zone_info = zone.strip().split()
        if len(zone_info) != 3:
            raise MapError(f"Line {line_num}: "
                           f"Expected 'name x y', got '{value.strip()}'")

        zone_name, xs, ys = zone_info
        if "-" in zone_name:
            raise MapError(f"Line {line_num}: Zone name "
                           f"'{zone_name}' cannot contain dashes")
        try:
            x, y = int(xs), int(ys)
        except ValueError:
            raise MapError(f"Line {line_num}: Coordinates must be integers")

        try:
            zone_type = ZoneType(str(metadata.get("zone", "normal")))
        except ValueError:
            raise MapError(f"Line {line_num}: Invalid zone type "
                           f"'{str(metadata.get('zone', 'normal'))}'. "
                           f"Must be one of {[e.value for e in ZoneType]}")

        max_drones = metadata.get("max_drones", 1)
        if not isinstance(max_drones, int) or max_drones < 0:
            raise MapError(f"Line {line_num}: "
                           f"max_drones must be a non negative intger")
        if max_drones == 0:
            if is_start or is_end:
                raise MapError(f"Line {line_num}: Start and "
                               f"End hubs cannot be blocked (max_drones=0)")
            zone_type = ZoneType("blocked")

        if metadata.get("color", None) is not None:
            color = str(metadata.get("color", None))
        else:
            color = None

        return Zone(
            name=zone_name,
            x=x,
            y=y,
            is_start=is_start,
            is_end=is_end,
            zone_type=zone_type,
            max_drones=max_drones,
            color=color
        )

    # parsing the connection part
    def parse_connection(self, value: str,
                         line_num: int) -> tuple[str, str, int]:
        """
        Parse a connection line ('zone1-zone2 [metadata]')
        into two zone names and link capacity.
        """
        # to store the metadata as key: value
        metadata: Dict[str, Any] = {}
        zones, metadata = self.extract_metadata(value, line_num)
        invalid_keys = set(metadata.keys()) - {"max_link_capacity"}
        if invalid_keys:
            raise MapError(f"Line {line_num}: Invalid "
                           f"connection metadata keys: {invalid_keys}")
        if "-" not in zones:
            raise MapError(f"Line {line_num}: "
                           f"Connection must be 'zone1-zone2', got '{value}'")
        # simple parse add the metadata parse first
        zone1, zone2 = zones.split("-", 1)
        zone1, zone2 = zone1.strip(), zone2.strip()

        if not zone1 or not zone2:
            raise MapError(f"Line {line_num}: Connection has empty zone name")
        max_link_capacity = metadata.get("max_link_capacity", 1)
        if not isinstance(max_link_capacity, int) or max_link_capacity < 1:
            raise MapError(f"Line {line_num}: "
                           f"max_link_capacity must be a positive integer")
        if zone1 == zone2:
            raise MapError(f"Line {line_num}: Zone '{zone1}' "
                           f"cannot be connected to itself")

        return zone1, zone2, max_link_capacity

    # main parsing manager
    def parser(self) -> Data:
        """
        Read the map file and return a Data object with all
        zones, connections, and drone count.
        """
        zones: Dict[str, Zone] = {}
        coords = set()
        connections: List[Connection] = []
        nb_drones: Optional[int] = None
        seen_connections: set[frozenset] = set()
        start_count = 0
        end_count = 0
        with (open(self.file_name, "r", encoding="utf-8") as file):
            for line_num, line in enumerate(file, start=1):
                line = line.split("#", 1)[0].strip()
                if not line:
                    continue

                if ":" not in line:
                    raise MapError(f"Line {line_num}: Expected 'key:value'")

                key, value = line.split(":", 1)
                key = key.strip().lower()
                value = value.strip()

                if key == "nb_drones":
                    if not value.isdigit() or int(value) < 1:
                        raise MapError(f"Line {line_num}: "
                                       f"nb_drones must be a positive integer")
                    nb_drones = int(value)

                elif key == "connection":
                    zone1, zone2, max_link_capacity = (
                        self.parse_connection(value, line_num)
                    )
                    for zone_name in (zone1, zone2):
                        if zone_name not in zones:
                            raise MapError(f"Zone unknown "
                                           f"'{zone_name}' in Line {line_num}")
                    conn_key = frozenset([zone1, zone2])
                    if conn_key in seen_connections:
                        raise MapError(f"Line {line_num}: "
                                       f"Duplicate connection "
                                       f"'{zone1}-{zone2}'")
                    seen_connections.add(conn_key)
                    connections.append(Connection(
                            zone1=zones[zone1],
                            zone2=zones[zone2],
                            max_link_capacity=max_link_capacity,
                        ))
                elif key in ("hub", "start_hub", "end_hub"):
                    zone = self.parse_zone(key, value, line_num)
                    if (zone.x, zone.y) in coords:
                        raise MapError(f"Line {line_num}: Duplicated "
                                       f"coordinates ({zone.x}, {zone.y})")
                    coords.add((zone.x, zone.y))

                    if zone.name in zones:
                        raise MapError(f"Line {line_num}: "
                                       f"Duplicated zone name '{zone.name}'")

                    if key == "start_hub":
                        start_count += 1
                        if start_count > 1:
                            raise MapError(f"Line {line_num}: "
                                           f"Multiples start zone")

                    elif key == "end_hub":
                        end_count += 1
                        if end_count > 1:
                            raise MapError(f"Line {line_num}: "
                                           f"Multiples end zone")

                    zones[zone.name] = zone
                else:
                    raise MapError(f"Line {line_num}: "
                                   f"unknown key '{key}'")

        if nb_drones is None:
            raise MapError("Missing 'nb_drones' definition")
        if start_count == 0:
            raise MapError("Missing 'start_hub' definition")
        if end_count == 0:
            raise MapError("Missing 'end_hub' definition")

        return Data(nb_drones=nb_drones, zones=zones, connections=connections)
