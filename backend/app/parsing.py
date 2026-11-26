"""Row parsing helpers shared by the CSV repository and the PostgreSQL repository."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Dict, List, Optional

from .domain import (
    DataIntegrityError,
    RouteEdge,
    RouteNode,
    TimeModel,
    Venue,
    VenueAlias,
    normalize_room_code,
)

VENUE_COLUMNS = (
    "venue_id", "building_code", "room_code_raw", "floor_label", "venue_name", "venue_type",
    "source_id", "source_locator", "verified_on", "notes",
)
ALIAS_COLUMNS = (
    "building_code", "room_code_raw", "room_code_canonical", "venue_id", "rule", "source_id", "notes",
)
NODE_COLUMNS = (
    "node_id", "node_name", "node_type", "building_code", "floor_label", "venue_id", "source_id",
    "source_locator", "evidence_status", "verified_on", "notes",
)
EDGE_COLUMNS = (
    "edge_id", "from_node_id", "to_node_id", "edge_type", "has_steps", "evidence_status", "source_id",
    "source_locator", "time_min_seconds", "time_max_seconds", "time_basis", "verified_on", "notes",
)


def read_csv_rows(path: Path) -> List[Dict[str, str]]:
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return [
            {key.strip(): (value.strip() if isinstance(value, str) else value or "") for key, value in row.items() if key is not None}
            for row in reader
        ]


def read_json_file(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _required(row: Dict[str, str], column: str, where: str) -> str:
    value = (row.get(column) or "").strip()
    if not value:
        raise DataIntegrityError(f"{where}: missing required column {column}")
    return value


def _optional(row: Dict[str, str], column: str) -> Optional[str]:
    value = row.get(column)
    if value is None:
        return None
    value = str(value).strip()
    return value or None


def _integer(row: Dict[str, str], column: str, where: str) -> int:
    try:
        return int(_required(row, column, where))
    except ValueError as exc:
        raise DataIntegrityError(f"{where}: {column} is not an integer") from exc


def venue_from_row(row: Dict[str, str], where: str = "venues") -> Venue:
    return Venue(
        venue_id=_required(row, "venue_id", where),
        building_code=_required(row, "building_code", where).upper(),
        room_code_raw=_required(row, "room_code_raw", where),
        floor_label=_optional(row, "floor_label"),
        venue_name=_optional(row, "venue_name"),
        venue_type=_optional(row, "venue_type"),
        source_id=_optional(row, "source_id"),
        source_locator=_optional(row, "source_locator"),
        verified_on=_optional(row, "verified_on"),
        notes=_optional(row, "notes"),
    )


def alias_from_row(row: Dict[str, str], where: str = "venue_aliases") -> VenueAlias:
    raw = _required(row, "room_code_raw", where)
    canonical = _optional(row, "room_code_canonical") or normalize_room_code(raw)
    return VenueAlias(
        building_code=_required(row, "building_code", where).upper(),
        room_code_raw=raw,
        room_code_canonical=canonical,
        venue_id=_required(row, "venue_id", where),
        rule=_optional(row, "rule"),
        source_id=_optional(row, "source_id"),
        notes=_optional(row, "notes"),
    )


def node_from_row(row: Dict[str, str], where: str = "route_nodes") -> RouteNode:
    return RouteNode(
        node_id=_required(row, "node_id", where),
        node_name=_optional(row, "node_name"),
        node_type=_optional(row, "node_type"),
        building_code=(_optional(row, "building_code") or "").upper() or None,
        floor_label=_optional(row, "floor_label"),
        venue_id=_optional(row, "venue_id"),
        source_id=_optional(row, "source_id"),
        source_locator=_optional(row, "source_locator"),
        evidence_status=(_optional(row, "evidence_status") or "").lower() or None,
        verified_on=_optional(row, "verified_on"),
        notes=_optional(row, "notes"),
    )


def edge_from_row(row: Dict[str, str], where: str = "route_edges") -> RouteEdge:
    edge_id = _required(row, "edge_id", where)
    where = f"{where}[{edge_id}]"
    return RouteEdge(
        edge_id=edge_id,
        from_node_id=_required(row, "from_node_id", where),
        to_node_id=_required(row, "to_node_id", where),
        edge_type=_required(row, "edge_type", where).lower(),
        has_steps=_required(row, "has_steps", where).lower(),
        evidence_status=_required(row, "evidence_status", where).lower(),
        source_id=_optional(row, "source_id"),
        source_locator=_optional(row, "source_locator"),
        time_min_seconds=_integer(row, "time_min_seconds", where),
        time_max_seconds=_integer(row, "time_max_seconds", where),
        time_basis=_optional(row, "time_basis"),
        verified_on=_optional(row, "verified_on"),
        notes=_optional(row, "notes"),
    )


def load_time_model(data_dir: Path) -> TimeModel:
    return TimeModel.from_dict(read_json_file(Path(data_dir) / "time_model.json"))


def load_sources(data_dir: Path) -> List[dict]:
    """sources.yaml is JSON-compatible YAML; keep going with an empty register if it is unreadable."""
    try:
        payload = read_json_file(Path(data_dir) / "sources.yaml")
    except (OSError, ValueError):
        return []
    if isinstance(payload, dict):
        return list(payload.get("sources") or [])
    return []


def unique(values: Iterable[str], label: str) -> None:
    seen = set()
    for value in values:
        if value in seen:
            raise DataIntegrityError(f"duplicate {label} {value}")
        seen.add(value)
