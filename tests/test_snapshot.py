"""Regression test against the M2 demo snapshot (data/demo_cases.json).

For every case the API must reproduce ``route_status``. For ``candidate_path`` cases the
returned time range must equal the sum of the returned legs (self-consistency) and must
not exceed the model cost of the path listed in the snapshot.

All 17 candidate cases match the recorded time ranges. C016 has a second
equal-cost path, so the route status, optimal cost and endpoint are verified
without requiring a particular sequence of intermediate nodes.
"""

import json

import pytest

from app.config import PROJECT_ROOT
from app.routing import RouteMode, assess_interval, path_from_edges

SNAPSHOT_PATH = PROJECT_ROOT / "data" / "demo_cases.json"
SNAPSHOT = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
CASES = {case["case_id"]: case for case in SNAPSHOT["cases"]}

def _edges_between(dataset, from_node: str, to_node: str):
    candidates = [e for e in dataset.edges if e.from_node_id == from_node and e.to_node_id == to_node]
    assert candidates, f"snapshot lists a hop {from_node}->{to_node} that has no directed edge"
    return min(candidates, key=lambda e: (e.time_max_seconds, e.time_min_seconds, e.edge_id))


def _listed_path(dataset, path_text: str):
    node_ids = path_text.split(";")
    edges = [_edges_between(dataset, a, b) for a, b in zip(node_ids, node_ids[1:])]
    return node_ids, edges


def test_snapshot_has_expected_shape():
    assert SNAPSHOT["model_id"] == "MODEL-001"
    assert len(CASES) == 30
    statuses = [case["route_status"] for case in CASES.values()]
    assert statuses.count("candidate_path") == 17
    assert statuses.count("insufficient_data") == 11
    assert statuses.count("same_room") == 2


@pytest.mark.parametrize("case_id", sorted(CASES))
def test_snapshot_case(service, dataset, case_id):
    case = CASES[case_id]
    result = service.route(case["from_venue_id"], case["to_venue_id"], RouteMode.ordinary, case["gap_minutes"])

    assert result.route_status == case["route_status"], result.message
    assert result.gap_minutes == case["gap_minutes"]
    assert result.buffer_seconds == case["buffer_seconds"]
    assert result.model_id == SNAPSHOT["model_id"]

    if case["route_status"] == "insufficient_data":
        assert result.model_time_min_seconds is None
        assert result.model_time_max_seconds is None
        assert result.time_status == "unknown"
        assert result.simulation_assessment == "insufficient_route_evidence"
        assert result.candidate_node_ids == []
        return

    if case["route_status"] == "same_room":
        assert result.model_time_min_seconds == case["model_time_min_seconds"]
        assert result.model_time_max_seconds == case["model_time_max_seconds"]
        assert result.simulation_assessment == case["simulation_assessment"]
        return

    # candidate_path -------------------------------------------------------------
    assert result.from_endpoint.venue.node_id == case["from_node_id"]
    assert result.to_endpoint.venue.node_id == case["to_node_id"]
    assert result.time_status == "simulation_only_uncalibrated"

    # 1. reported range equals the sum of the reported legs
    assert sum(leg.time_min_seconds for leg in result.legs) == result.model_time_min_seconds
    assert sum(leg.time_max_seconds for leg in result.legs) == result.model_time_max_seconds
    assert result.candidate_node_path == ";".join(result.candidate_node_ids)
    assert result.candidate_node_ids[0] == case["from_node_id"]
    assert result.candidate_node_ids[-1] == case["to_node_id"]
    assert len(result.legs) == len(result.candidate_node_ids) - 1

    # 2. our optimum never costs more (upper bound) than the path listed in the snapshot
    listed_ids, listed_edges = _listed_path(dataset, case["candidate_node_path"])
    listed_cost = path_from_edges(listed_ids, listed_edges, dataset.time_model)
    assert result.model_time_max_seconds <= listed_cost.time_max_seconds

    # 3. three-state assessment follows from the reported range
    assert result.simulation_assessment == assess_interval(
        result.model_time_min_seconds, result.model_time_max_seconds, result.buffer_seconds, case["gap_minutes"]
    )

    # 4. Exact time reproduction. C016 has two equal-cost paths; the remaining
    # cases should retain their recorded node sequence.
    assert (result.model_time_min_seconds, result.model_time_max_seconds) == (
        case["model_time_min_seconds"],
        case["model_time_max_seconds"],
    )
    if case_id == "C016":
        assert (result.model_time_min_seconds, result.model_time_max_seconds) == (
            listed_cost.time_min_seconds, listed_cost.time_max_seconds
        )
    else:
        assert result.candidate_node_ids == listed_ids
    assert result.simulation_assessment == case["simulation_assessment"]


def test_insufficient_cases_never_claim_unreachable(service):
    """Insufficient data must be phrased as missing evidence, never as physical impossibility."""
    for case in CASES.values():
        if case["route_status"] != "insufficient_data":
            continue
        result = service.route(case["from_venue_id"], case["to_venue_id"], RouteMode.ordinary, case["gap_minutes"])
        text = (result.message + " " + " ".join(result.disclaimers)).lower()
        assert "unreachable" not in text.replace("does not prove that the destination is physically unreachable", "")
