"""Algorithm unit tests on small synthetic graphs (no dependency on the real CSV data)."""

import pytest

from app.domain import Dataset, RouteEdge, RouteNode, TimeModel
from app.routing import (
    INSUFFICIENT_TIME,
    SUFFICIENT,
    UNCERTAIN,
    RouteMode,
    assess_interval,
    edge_allowed,
    find_path,
    path_from_edges,
)

TEST_MODEL = TimeModel(
    model_id="TEST-MODEL",
    version=None,
    status="test",
    safety_buffer_seconds=120,
    lift_wait_min_seconds=30,
    lift_wait_max_seconds=180,
    lift_wait_rule="one wait per contiguous lift sequence",
    edge_rules={},
    lift_seconds_per_floor=(5, 20),
    live_lift_status=None,
    limitations=(),
)


def _node(node_id: str, floor: str = "Floor 1") -> RouteNode:
    return RouteNode(
        node_id=node_id,
        node_name=node_id,
        node_type="test",
        building_code="LI",
        floor_label=floor,
        venue_id=None,
        source_id=None,
        source_locator=None,
        evidence_status="inferred",
        verified_on=None,
        notes=None,
    )


def _edge(
    edge_id: str,
    from_node: str,
    to_node: str,
    edge_type: str = "corridor",
    has_steps: str = "unknown",
    evidence: str = "inferred",
    tmin: int = 15,
    tmax: int = 90,
    source_id: str = "SRC-T",
) -> RouteEdge:
    return RouteEdge(
        edge_id=edge_id,
        from_node_id=from_node,
        to_node_id=to_node,
        edge_type=edge_type,
        has_steps=has_steps,
        evidence_status=evidence,
        source_id=source_id,
        source_locator=None,
        time_min_seconds=tmin,
        time_max_seconds=tmax,
        time_basis="test",
        verified_on=None,
        notes=None,
    )


def _dataset(nodes, edges) -> Dataset:
    return Dataset(
        venues={},
        aliases=[],
        nodes={node.node_id: node for node in nodes},
        edges=list(edges),
        time_model=TEST_MODEL,
        sources=[],
        loaded_from="test",
    )


# --------------------------------------------------------------------- lift wait rule
def test_lift_wait_is_added_once_per_contiguous_sequence():
    dataset = _dataset(
        [_node("A"), _node("B", "Floor 2"), _node("C", "Floor 3"), _node("D", "Floor 3")],
        [
            _edge("E1", "A", "B", edge_type="lift", tmin=5, tmax=20),
            _edge("E2", "B", "C", edge_type="lift", tmin=5, tmax=20),
            _edge("E3", "C", "D", edge_type="corridor"),
        ],
    )
    path = find_path(dataset, "A", "D", RouteMode.ordinary)
    assert path is not None
    assert path.node_ids == ("A", "B", "C", "D")
    assert path.lift_wait_count == 1
    assert path.time_min_seconds == 5 + 5 + 15 + 30
    assert path.time_max_seconds == 20 + 20 + 90 + 180
    assert [leg.lift_wait_applied for leg in path.legs] == [True, False, False]


def test_a_corridor_between_lifts_starts_a_new_lift_sequence():
    dataset = _dataset(
        [_node("A"), _node("B", "Floor 2"), _node("C", "Floor 2"), _node("D", "Floor 3")],
        [
            _edge("E1", "A", "B", edge_type="lift", tmin=5, tmax=20),
            _edge("E2", "B", "C", edge_type="corridor"),
            _edge("E3", "C", "D", edge_type="lift", tmin=5, tmax=20),
        ],
    )
    path = find_path(dataset, "A", "D")
    assert path is not None
    assert path.lift_wait_count == 2
    assert path.time_min_seconds == 5 + 15 + 5 + 2 * 30
    assert path.time_max_seconds == 20 + 90 + 20 + 2 * 180


def test_compound_other_edge_gets_no_extra_wait():
    dataset = _dataset(
        [_node("A"), _node("B")],
        [_edge("E1", "A", "B", edge_type="other", has_steps="true", tmin=120, tmax=600)],
    )
    path = find_path(dataset, "A", "B")
    assert path is not None
    assert path.lift_wait_count == 0
    assert (path.time_min_seconds, path.time_max_seconds) == (120, 600)


# --------------------------------------------------------------------- selection policy
def test_selects_lowest_upper_bound_even_with_more_edges():
    # Upper branch: lift + lift (+ one wait) = 20 + 20 + 180 = 220 upper, 40 lower.
    # Lower branch: corridor + corridor = 180 upper, 30 lower.
    dataset = _dataset(
        [_node("A"), _node("B1", "Floor 2"), _node("B2"), _node("C")],
        [
            _edge("U1", "A", "B1", edge_type="lift", tmin=5, tmax=20),
            _edge("U2", "B1", "C", edge_type="lift", tmin=5, tmax=20),
            _edge("L1", "A", "B2", edge_type="corridor"),
            _edge("L2", "B2", "C", edge_type="corridor"),
        ],
    )
    path = find_path(dataset, "A", "C")
    assert path is not None
    assert path.node_ids == ("A", "B2", "C")
    assert (path.time_min_seconds, path.time_max_seconds) == (30, 180)


def test_tie_on_upper_bound_falls_back_to_lower_bound():
    dataset = _dataset(
        [_node("A"), _node("B1"), _node("B2"), _node("C")],
        [
            _edge("E1", "A", "B1", tmin=15, tmax=60),
            _edge("E2", "B1", "C", tmin=15, tmax=60),
            _edge("E3", "A", "B2", tmin=20, tmax=60),
            _edge("E4", "B2", "C", tmin=20, tmax=60),
        ],
    )
    path = find_path(dataset, "A", "C")
    assert path is not None
    assert path.node_ids == ("A", "B1", "C")
    assert (path.time_min_seconds, path.time_max_seconds) == (30, 120)


# --------------------------------------------------------------------- modes
def test_confirmed_step_free_requires_official_evidence_and_has_steps_false():
    unknown = _edge("E1", "A", "B")
    inferred_false = _edge("E2", "A", "B", has_steps="false", evidence="inferred")
    official_false = _edge("E3", "A", "B", has_steps="false", evidence="official")
    official_true = _edge("E4", "A", "B", has_steps="true", evidence="official")

    assert edge_allowed(unknown, RouteMode.step_free_confirmed) is False
    assert edge_allowed(inferred_false, RouteMode.step_free_confirmed) is False
    assert edge_allowed(official_false, RouteMode.step_free_confirmed) is True
    assert edge_allowed(official_true, RouteMode.step_free_confirmed) is False
    for edge in (unknown, inferred_false, official_false, official_true):
        assert edge_allowed(edge, RouteMode.ordinary) is True


def test_candidate_mode_excludes_known_steps_but_keeps_unknown():
    dataset = _dataset(
        [_node("A"), _node("B"), _node("C")],
        [
            _edge("STAIRS", "A", "B", edge_type="stairs", has_steps="true"),
            _edge("ESCALATOR", "A", "B", edge_type="escalator", has_steps="true"),
            _edge("UNKNOWN", "A", "C", edge_type="corridor", has_steps="unknown"),
            _edge("OTHER", "C", "B", edge_type="other", has_steps="unknown", tmin=120, tmax=600),
        ],
    )
    assert find_path(dataset, "A", "B", RouteMode.step_free_candidate).node_ids == ("A", "C", "B")
    assert find_path(dataset, "A", "B", RouteMode.step_free_confirmed) is None
    assert find_path(dataset, "A", "B", RouteMode.ordinary).node_ids == ("A", "B")


def test_directed_edges_are_not_traversed_backwards():
    dataset = _dataset([_node("A"), _node("B")], [_edge("E1", "A", "B")])
    assert find_path(dataset, "B", "A") is None


def test_no_path_returns_none():
    dataset = _dataset([_node("A"), _node("B"), _node("C")], [_edge("E1", "A", "B"), _edge("E2", "C", "B")])
    assert find_path(dataset, "A", "C") is None


def test_same_origin_and_destination_is_an_empty_path():
    dataset = _dataset([_node("A")], [])
    path = find_path(dataset, "A", "A")
    assert path is not None
    assert path.node_ids == ("A",) and path.legs == () and path.time_max_seconds == 0


def test_unknown_node_returns_none():
    dataset = _dataset([_node("A")], [])
    assert find_path(dataset, "A", "Z") is None


# --------------------------------------------------------------------- path costing & assessment
def test_path_from_edges_recomputes_costs_from_edge_ids():
    dataset = _dataset(
        [_node("A"), _node("B"), _node("C")],
        [_edge("E1", "A", "B", edge_type="lift", tmin=5, tmax=20), _edge("E2", "B", "C")],
    )
    path = path_from_edges(["A", "B", "C"], [dataset.edge_by_id["E1"], dataset.edge_by_id["E2"]], TEST_MODEL)
    assert (path.time_min_seconds, path.time_max_seconds, path.lift_wait_count) == (50, 290, 1)


@pytest.mark.parametrize(
    "time_min,time_max,buffer,gap,expected",
    [
        (0, 0, 120, 2, SUFFICIENT),  # 0 + 120 <= 120
        (60, 120, 120, 4, SUFFICIENT),  # 240 <= 240
        (60, 180, 120, 4, UNCERTAIN),  # 300 > 240 but 180 <= 240
        (121, 180, 120, 4, INSUFFICIENT_TIME),  # 241 > 240
        (0, 600, 120, 10, UNCERTAIN),  # 720 > 600, 120 <= 600
    ],
)
def test_assess_interval_three_states(time_min, time_max, buffer, gap, expected):
    assert assess_interval(time_min, time_max, buffer, gap) == expected


def test_assess_interval_without_gap_is_none():
    assert assess_interval(0, 600, 120, None) is None
