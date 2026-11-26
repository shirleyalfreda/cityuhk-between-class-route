"""Read M3's normalized ``cityu`` schema as the route dataset used by M4.

M3 stores original floor labels, nullable boolean step status and additional
sources in related tables. The projections below convert those values into the
same row shape as the CSV repository without changing M3's schema.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from ..domain import Dataset
from ..parsing import (
    alias_from_row,
    edge_from_row,
    load_sources,
    load_time_model,
    node_from_row,
    venue_from_row,
)


SELECTS = {
    "venues": """
        SELECT v.venue_id, v.building_code, v.room_code_raw,
               v.floor_label_raw AS floor_label, v.venue_name, v.venue_type,
               concat_ws(';', v.primary_source_id,
                   (SELECT string_agg(s.source_id, ';' ORDER BY s.source_id)
                    FROM {schema}.venue_additional_sources AS s WHERE s.venue_id = v.venue_id)) AS source_id,
               v.source_locator, v.verified_on, v.notes
        FROM {schema}.venues AS v
    """,
    "venue_aliases": """
        SELECT building_code, room_code_raw, room_code_canonical,
               venue_id, rule, source_id, notes
        FROM {schema}.venue_aliases
    """,
    "route_nodes": """
        SELECT n.node_id, n.node_name, n.node_type, n.building_code,
               n.floor_label_raw AS floor_label, n.venue_id,
               concat_ws(';', n.primary_source_id,
                   (SELECT string_agg(s.source_id, ';' ORDER BY s.source_id)
                    FROM {schema}.node_additional_sources AS s WHERE s.node_id = n.node_id)) AS source_id,
               n.source_locator, n.evidence_status, n.verified_on, n.notes
        FROM {schema}.route_nodes AS n
    """,
    "route_edges": """
        SELECT e.edge_id, e.from_node_id, e.to_node_id, e.edge_type,
               CASE WHEN e.has_steps IS TRUE THEN 'true'
                    WHEN e.has_steps IS FALSE THEN 'false'
                    ELSE 'unknown' END AS has_steps,
               e.evidence_status,
               concat_ws(';', e.primary_source_id,
                   (SELECT string_agg(s.source_id, ';' ORDER BY s.source_id)
                    FROM {schema}.edge_additional_sources AS s WHERE s.edge_id = e.edge_id)) AS source_id,
               e.source_locator, e.time_min_seconds, e.time_max_seconds,
               e.time_basis, e.verified_on, e.notes
        FROM {schema}.route_edges AS e
    """,
}


class PostgresRouteRepository:
    def __init__(self, dsn: str, schema: str, data_dir: Path):
        self.dsn = dsn
        self.schema = schema or "cityu"
        self.data_dir = Path(data_dir)

    def _rows(self, conn, table: str) -> List[Dict[str, str]]:
        from psycopg import sql

        query = sql.SQL(SELECTS[table]).format(schema=sql.Identifier(self.schema))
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
        except ImportError as exc:  # pragma: no cover - optional dependency
            raise RuntimeError(
                "PostgreSQL support needs psycopg: pip install 'psycopg[binary]>=3.1'"
            ) from exc

        with psycopg.connect(self.dsn) as conn:
            venues = {
                row.venue_id: row
                for row in (venue_from_row(r) for r in self._rows(conn, "venues"))
            }
            aliases = [alias_from_row(r) for r in self._rows(conn, "venue_aliases")]
            nodes = {
                row.node_id: row
                for row in (node_from_row(r) for r in self._rows(conn, "route_nodes"))
            }
            edges = [edge_from_row(r) for r in self._rows(conn, "route_edges")]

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
