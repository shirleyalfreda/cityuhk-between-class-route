"""Repository that reads the M2 handover CSV files from the data directory."""

from __future__ import annotations

from pathlib import Path

from ..domain import Dataset
from ..parsing import (
    alias_from_row,
    edge_from_row,
    load_sources,
    load_time_model,
    node_from_row,
    read_csv_rows,
    venue_from_row,
)


class CsvRouteRepository:
    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)

    def load(self) -> Dataset:
        data_dir = self.data_dir
        required = ["venues.csv", "venue_aliases.csv", "route_nodes.csv", "route_edges.csv", "time_model.json"]
        missing = [name for name in required if not (data_dir / name).is_file()]
        if missing:
            raise FileNotFoundError(f"ROUTE_DATA_DIR {data_dir} is missing: {', '.join(missing)}")

        venues = {row.venue_id: row for row in (venue_from_row(r) for r in read_csv_rows(data_dir / "venues.csv"))}
        aliases = [alias_from_row(r) for r in read_csv_rows(data_dir / "venue_aliases.csv")]
        nodes = {row.node_id: row for row in (node_from_row(r) for r in read_csv_rows(data_dir / "route_nodes.csv"))}
        edges = [edge_from_row(r) for r in read_csv_rows(data_dir / "route_edges.csv")]
        time_model = load_time_model(data_dir)

        return Dataset(
            venues=venues,
            aliases=aliases,
            nodes=nodes,
            edges=edges,
            time_model=time_model,
            sources=load_sources(data_dir),
            loaded_from=f"csv:{data_dir}",
            data_version=time_model.version,
        )
