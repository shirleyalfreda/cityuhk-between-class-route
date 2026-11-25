"""Core domain objects shared by the repository, routing and API layers.

Field names mirror data/field_dictionary.md so that CSV rows and database rows map 1:1.
has_steps keeps the three textual values true / false / unknown; unknown is never
converted to false.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

BUILDING_CODES: Tuple[str, ...] = ("YEUNG", "LI", "LAU", "CMC", "BOC")
HAS_STEPS_VALUES = ("true", "false", "unknown")
EVIDENCE_STATUS_VALUES = ("official", "inferred", "not_step_free")

_WORD_FLOORS = {
    "first": 1,
    "second": 2,
    "third": 3,
    "fourth": 4,
    "fifth": 5,
    "sixth": 6,
    "seventh": 7,
    "eighth": 8,
    "ninth": 9,
    "tenth": 10,
}


class DataIntegrityError(ValueError):
    """Raised when the imported handover data violates a documented invariant."""


def normalize_room_code(raw: Optional[str]) -> str:
    """Trim and turn a leading ``LT-`` into ``LT``; everything else is preserved."""
    code = (raw or "").strip()
    if code[:3].upper() == "LT-":
        code = "LT" + code[3:]
    return code


def floor_number(label: Optional[str]) -> Optional[int]:
    """Return an ordinal floor number for numeric floor labels, else None.

    Symbolic floors (UG, G, M, ...) have no evidenced ordinal mapping and must not be guessed.
    """
    text = (label or "").strip().lower()
    if not text:
        return None
    match = re.match(r"^floor\s+(\d+)", text)
    if match:
        return int(match.group(1))
    match = re.match(r"^(\d+)\s*(?:/|th|st|nd|rd\b|\bf)", text)
    if match:
        return int(match.group(1))
    match = re.match(r"^([a-z]+)\s+floor$", text)
    if match and match.group(1) in _WORD_FLOORS:
        return _WORD_FLOORS[match.group(1)]
    return None


def _text(value) -> Optional[str]:
    if value is None:
        return None
    value = str(value).strip()
    return value or None


@dataclass(frozen=True)
class Venue:
    venue_id: str
    building_code: str
    room_code_raw: str
    floor_label: Optional[str]
    venue_name: Optional[str]
    venue_type: Optional[str]
    source_id: Optional[str]
    source_locator: Optional[str]
    verified_on: Optional[str]
    notes: Optional[str]

    @property
    def display_name(self) -> str:
        if self.venue_name:
            return self.venue_name
        return f"{self.building_code} {self.room_code_raw}"


@dataclass(frozen=True)
class VenueAlias:
    building_code: str
    room_code_raw: str
    room_code_canonical: str
    venue_id: str
    rule: Optional[str]
    source_id: Optional[str]
    notes: Optional[str]


@dataclass(frozen=True)
class RouteNode:
    node_id: str
    node_name: Optional[str]
    node_type: Optional[str]
    building_code: Optional[str]
    floor_label: Optional[str]
    venue_id: Optional[str]
    source_id: Optional[str]
    source_locator: Optional[str]
    evidence_status: Optional[str]
    verified_on: Optional[str]
    notes: Optional[str]

    @property
    def label(self) -> str:
        return self.node_name or self.node_id


@dataclass(frozen=True)
class RouteEdge:
    edge_id: str
    from_node_id: str
    to_node_id: str
    edge_type: str
    has_steps: str
    evidence_status: str
    source_id: Optional[str]
    source_locator: Optional[str]
    time_min_seconds: int
    time_max_seconds: int
    time_basis: Optional[str]
    verified_on: Optional[str]
    notes: Optional[str]

    @property
    def is_lift(self) -> bool:
        return self.edge_type == "lift"


@dataclass(frozen=True)
class TimeModel:
    model_id: str
    version: Optional[str]
    status: Optional[str]
    safety_buffer_seconds: int
    lift_wait_min_seconds: int
    lift_wait_max_seconds: int
    lift_wait_rule: Optional[str]
    edge_rules: Dict[str, dict]
    lift_seconds_per_floor: Tuple[int, int]
    live_lift_status: Optional[str]
    limitations: Tuple[str, ...]

    @classmethod
    def from_dict(cls, data: dict) -> "TimeModel":
        per_floor = data.get("lift_seconds_per_floor") or [5, 20]
        return cls(
            model_id=data["model_id"],
            version=data.get("version"),
            status=data.get("status"),
            safety_buffer_seconds=int(data.get("safety_buffer_seconds", 120)),
            lift_wait_min_seconds=int(data.get("lift_wait_min_seconds", 30)),
            lift_wait_max_seconds=int(data.get("lift_wait_max_seconds", 180)),
            lift_wait_rule=data.get("lift_wait_rule"),
            edge_rules=dict(data.get("edge_rules") or {}),
            lift_seconds_per_floor=(int(per_floor[0]), int(per_floor[1])),
            live_lift_status=(data.get("routing_policy") or {}).get("live_lift_status"),
            limitations=tuple(data.get("limitations") or ()),
        )

    def rule_for(self, edge_type: str) -> Optional[Tuple[int, int]]:
        rule = self.edge_rules.get(edge_type)
        if not rule:
            return None
        return int(rule["min_seconds"]), int(rule["max_seconds"])


@dataclass
class Dataset:
    """In-memory snapshot of the handover data plus the lookup indexes used by routing."""

    venues: Dict[str, Venue]
    aliases: List[VenueAlias]
    nodes: Dict[str, RouteNode]
    edges: List[RouteEdge]
    time_model: TimeModel
    sources: List[dict]
    loaded_from: str
    data_version: Optional[str] = None

    edge_by_id: Dict[str, RouteEdge] = field(init=False, default_factory=dict)
    node_by_venue: Dict[str, str] = field(init=False, default_factory=dict)
    outgoing: Dict[str, List[RouteEdge]] = field(init=False, default_factory=dict)
    venue_by_building_room: Dict[Tuple[str, str], str] = field(init=False, default_factory=dict)
    alias_index: Dict[Tuple[str, str], str] = field(init=False, default_factory=dict)

    def __post_init__(self) -> None:
        for venue_id, venue in self.venues.items():
            if venue.venue_id != venue_id:
                raise DataIntegrityError(f"venue key {venue_id} does not match venue_id {venue.venue_id}")
            self.venue_by_building_room[(venue.building_code.upper(), venue.room_code_raw.upper())] = venue_id

        for alias in self.aliases:
            if alias.venue_id not in self.venues:
                raise DataIntegrityError(f"alias {alias.building_code} {alias.room_code_raw} points to unknown venue {alias.venue_id}")
            self.alias_index[(alias.building_code.upper(), alias.room_code_canonical.upper())] = alias.venue_id

        for node_id, node in self.nodes.items():
            if node.node_id != node_id:
                raise DataIntegrityError(f"node key {node_id} does not match node_id {node.node_id}")
            if node.venue_id:
                if node.venue_id not in self.venues:
                    raise DataIntegrityError(f"{node_id} references unknown venue {node.venue_id}")
                if node.venue_id in self.node_by_venue:
                    raise DataIntegrityError(f"venue {node.venue_id} is mapped by two nodes: {self.node_by_venue[node.venue_id]} and {node_id}")
                self.node_by_venue[node.venue_id] = node_id

        for edge in self.edges:
            if edge.edge_id in self.edge_by_id:
                raise DataIntegrityError(f"duplicate edge_id {edge.edge_id}")
            if edge.from_node_id not in self.nodes or edge.to_node_id not in self.nodes:
                raise DataIntegrityError(f"{edge.edge_id} references an unknown node")
            if edge.has_steps not in HAS_STEPS_VALUES:
                raise DataIntegrityError(f"{edge.edge_id} has invalid has_steps value {edge.has_steps!r}")
            if edge.time_min_seconds < 0 or edge.time_max_seconds < edge.time_min_seconds:
                raise DataIntegrityError(f"{edge.edge_id} has an invalid time budget")
            self.edge_by_id[edge.edge_id] = edge
            self.outgoing.setdefault(edge.from_node_id, []).append(edge)

        for edges in self.outgoing.values():
            edges.sort(key=lambda e: e.edge_id)

    @property
    def venue_count(self) -> int:
        return len(self.venues)

    @property
    def node_count(self) -> int:
        return len(self.nodes)

    @property
    def edge_count(self) -> int:
        return len(self.edges)
