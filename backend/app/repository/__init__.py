"""Repositories: where the service reads venues, nodes, edges and the time model from.

``build_repository(settings)`` returns the CSV-backed repository by default, or the
PostgreSQL-backed one when ``ROUTE_DATA_SOURCE=postgres``. Both produce the same
``Dataset`` object, so routing and the API never depend on the storage engine.
"""

from __future__ import annotations

from typing import Protocol

from ..config import Settings
from ..domain import Dataset

__all__ = ["RouteRepository", "CsvRouteRepository", "PostgresRouteRepository", "build_repository"]


class RouteRepository(Protocol):
    def load(self) -> Dataset:
        ...


def build_repository(settings: Settings) -> RouteRepository:
    if settings.data_source == "postgres":
        if not settings.postgres_dsn:
            raise ValueError("ROUTE_POSTGRES_DSN is required when ROUTE_DATA_SOURCE=postgres")
        from .postgres_repository import PostgresRouteRepository

        return PostgresRouteRepository(settings.postgres_dsn, settings.postgres_schema, settings.data_dir)
    from .csv_repository import CsvRouteRepository

    return CsvRouteRepository(settings.data_dir)
