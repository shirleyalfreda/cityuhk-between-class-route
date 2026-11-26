"""Optional end-to-end check against a temporary M3 PostgreSQL import.

Set CITYU_TEST_DATABASE_DSN to a disposable database that has been migrated and
imported with database/1.sql and scripts/写入数据脚本.py.
"""

import json
import os

import pytest

from app.config import PROJECT_ROOT, Settings
from app.repository import build_repository
from app.routing import RouteMode
from app.service import RouteService


@pytest.mark.skipif(not os.environ.get("CITYU_TEST_DATABASE_DSN"), reason="no test database configured")
def test_postgres_matches_csv_for_all_demo_cases():
    csv_dataset = build_repository(Settings()).load()
    pg_dataset = build_repository(Settings(
        data_source="postgres", postgres_dsn=os.environ["CITYU_TEST_DATABASE_DSN"]
    )).load()
    assert pg_dataset.venues == csv_dataset.venues
    assert pg_dataset.nodes == csv_dataset.nodes
    assert set(pg_dataset.aliases) == set(csv_dataset.aliases)
    assert set(pg_dataset.edges) == set(csv_dataset.edges)

    csv_service = RouteService(csv_dataset)
    pg_service = RouteService(pg_dataset)
    assert pg_service.health().counts == csv_service.health().counts

    cases = json.loads((PROJECT_ROOT / "data" / "demo_cases.json").read_text(encoding="utf-8"))["cases"]
    for case in cases:
        args = (case["from_venue_id"], case["to_venue_id"], RouteMode.ordinary, case["gap_minutes"])
        csv_result = csv_service.route(*args)
        pg_result = pg_service.route(*args)
        assert (
            pg_result.route_status,
            pg_result.model_time_min_seconds,
            pg_result.model_time_max_seconds,
            pg_result.candidate_node_path,
        ) == (
            csv_result.route_status,
            csv_result.model_time_min_seconds,
            csv_result.model_time_max_seconds,
            csv_result.candidate_node_path,
        ), case["case_id"]
