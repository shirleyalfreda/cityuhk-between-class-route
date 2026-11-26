"""Runtime settings for the routing service.

All values can be overridden with environment variables so that M1 can deploy the
same code against the CSV handover files today and against M3's PostgreSQL later.

    ROUTE_DATA_DIR          directory holding the M2 handover files (default: <repo>/data)
    ROUTE_DATA_SOURCE       "csv" (default) or "postgres"
    ROUTE_POSTGRES_DSN      libpq DSN, only used when ROUTE_DATA_SOURCE=postgres
    ROUTE_POSTGRES_SCHEMA   M3 schema holding venues / venue_aliases / route_nodes / route_edges (default: cityu)
    CORS_ALLOW_ORIGINS      comma separated origins for the M5 React dev server (default "*")
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"

VALID_DATA_SOURCES = ("csv", "postgres")


@dataclass(frozen=True)
class Settings:
    data_dir: Path = DEFAULT_DATA_DIR
    data_source: str = "csv"
    postgres_dsn: Optional[str] = None
    postgres_schema: str = "cityu"
    cors_allow_origins: str = "*"

    @classmethod
    def from_env(cls, env: Optional[Mapping[str, str]] = None) -> "Settings":
        env = os.environ if env is None else env
        data_dir = Path(env.get("ROUTE_DATA_DIR") or DEFAULT_DATA_DIR).resolve()
        data_source = (env.get("ROUTE_DATA_SOURCE") or "csv").strip().lower()
        if data_source not in VALID_DATA_SOURCES:
            raise ValueError(
                f"ROUTE_DATA_SOURCE must be one of {VALID_DATA_SOURCES}, got {data_source!r}"
            )
        return cls(
            data_dir=data_dir,
            data_source=data_source,
            postgres_dsn=env.get("ROUTE_POSTGRES_DSN") or None,
            postgres_schema=(env.get("ROUTE_POSTGRES_SCHEMA") or "cityu").strip() or "cityu",
            cors_allow_origins=env.get("CORS_ALLOW_ORIGINS") or "*",
        )

    @property
    def cors_origins(self):
        origins = [o.strip() for o in self.cors_allow_origins.split(",") if o.strip()]
        return origins or ["*"]
