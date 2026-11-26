"""PostgreSQL-backed repository (prepared for M3's schema, not yet verified against a live database).

Expected tables and columns follow data/field_dictionary.md:

    venues(venue_id, building_code, room_code_raw, floor_label, venue_name, venue_type,
           source_id, source_locator, verified_on, notes)
    venue_aliases(building_code, room_code_raw, room_code_canonical, venue_id, rule, source_id, notes)
    route_nodes(node_id, node_name, node_type, building_code, floor_label, venue_id, source_id,
                source_locator, evidence_status, verified_on, notes)
    route_edges(edge_id, from_node_id, to_node_id, edge_type, has_steps, evidence_status, source_id,
                source_locator, time_min_seconds, time_max_seconds, time_basis, verified_on, notes)

If M3's migration uses different names, change ``TABLES`` / the column tuples in parsing.py.
time_model.json and sources.yaml stay file based because the time model is the configuration authority.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from ..domain import Dataset
from ..parsing import (
    ALIAS_COLUMNS,
    EDGE_COLUMNS,
    NODE_COLUMNS,
    VENUE_COLUMNS,
    alias_from_row,
    edge_from_row,
    load_sources,
    load_time_model,
    node_from_row,
    venue_from_row,
)


class PostgresRouteRepository:
    def __init__(self, dsn: str, schema: str, data_dir: Path):
        self.dsn = dsn
        self.schema = schema or "public"
        self.data_dir = Path(data_dir)

    def _rows(self, conn, table: str, columns) -> List[Dict[str, str]]:
        import psycopg
        from psycopg import sql

        query = sql.SQL("SELECT {} FROM {}.{}").format(
            sql.SQL(", ").join(sql.Identifier(column) for column in columns),
            sql.Identifier(self.schema),
            sql.Identifier(table),
        )
        with conn.cursor() as cursor:
            cursor.execute(query)
            names = [description.name for description in cursor.description]
            return [
                {name: ("" if value is None else str(value).strip()) for name, value in zip(names, row)}
                for row in cursor.fetchall()
            ]

    def load(self) -> Dataset:
        try:
            import psycopg
        except ImportError as exc:  # pragma: no cover - depends on optional dependency
            raise RuntimeError(
                "PostgreSQL support needs psycopg: pip install 'psycopg[binary]>=3.1'"
            ) from exc

        with psycopg.connect(self.dsn) as conn:
            venues = {
                row.venue_id: row
                for row in (venue_from_row(r) for r in self._rows(conn, "venues", VENUE_COLUMNS))
            }
            aliases = [alias_from_row(r) for r in self._rows(conn, "venue_aliases", ALIAS_COLUMNS)]
            nodes = {
                row.node_id: row
                for row in (node_from_row(r) for r in self._rows(conn, "route_nodes", NODE_COLUMNS))
            }
            edges = [edge_from_row(r) for r in self._rows(conn, "route_edges", EDGE_COLUMNS)]

        time_model = load_time_model(self.data_dir)
        return Dataset(
            venues=venues,
            aliases=aliases,
            nodes=nodes,
            edges=edges,
            time_model=time_model,
            sources=load_sources(self.data_dir),
            loaded_from=f"postgres:{self.schema}",
            data_version=time_model.version,
        )
