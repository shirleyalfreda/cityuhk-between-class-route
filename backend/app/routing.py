"""Routing algorithm (M4).

Selection policy (data/time_model.json):

* minimise the assumed upper time budget, then the lower budget, then the number of edges;
* lift ride time and one wait are counted per contiguous lift sequence;
* compound ("other") edges already include one assumed wait, so nothing is added for them;
* unknown steps are never treated as false. Confirmed step-free needs official evidence
  AND has_steps=false on every edge; the candidate mode only excludes known stepped edges.

The search is a Dijkstra over states ``(node_id, arrived_by_lift)`` because the cost of a
lift edge depends on whether the previous edge was also a lift.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass
from enum import Enum
from typing import Dict, Iterable, List, Optional, Tuple

from .domain import Dataset, RouteEdge, TimeModel

LIFT_EDGE_TYPE = "lift"
KNOWN_STEP_TYPES = frozenset({"stairs", "escalator"})
OFFICIAL = "official"
NO_STEPS = "false"
HAS_STEPS = "true"
UNKNOWN_STEPS = "unknown"

SUFFICIENT = "sufficient_under_assumptions"
UNCERTAIN = "uncertain_under_assumptions"
INSUFFICIENT_TIME = "insufficient_under_assumptions"


class RouteMode(str, Enum):
    ordinary = "ordinary"
    step_free_confirmed = "step_free_confirmed"
    step_free_candidate = "step_free_candidate"


ROUTE_MODES: Tuple[str, ...] = tuple(mode.value for mode in RouteMode)


def edge_allowed(edge: RouteEdge, mode: RouteMode) -> bool:
    if mode is RouteMode.ordinary:
        return True
    if mode is RouteMode.step_free_confirmed:
        return edge.has_steps == NO_STEPS and edge.evidence_status == OFFICIAL
    return edge.has_steps != HAS_STEPS and edge.edge_type not in KNOWN_STEP_TYPES


def is_lift(edge: RouteEdge) -> bool:
    return edge.edge_type == LIFT_EDGE_TYPE


def is_known_step(edge: RouteEdge) -> bool:
    return edge.has_steps == HAS_STEPS or edge.edge_type in KNOWN_STEP_TYPES


@dataclass(frozen=True)
class Leg:
    """One traversed edge with the wait (if any) folded into its budget."""

    edge_id: str
    from_node_id: str
    to_node_id: str
    edge_type: str
    has_steps: str
    evidence_status: str
    time_min_seconds: int
    time_max_seconds: int
    lift_wait_applied: bool
    source_id: Optional[str]


@dataclass(frozen=True)
class PathResult:
    node_ids: Tuple[str, ...]
    legs: Tuple[Leg, ...]
    time_min_seconds: int
    time_max_seconds: int
    lift_wait_count: int

    @property
    def edge_ids(self) -> Tuple[str, ...]:
        return tuple(leg.edge_id for leg in self.legs)


def cost_edges(edges: Iterable[RouteEdge], time_model: TimeModel) -> Tuple[List[Leg], int, int, int]:
    """Sum edge budgets along a fixed edge sequence, applying the lift-wait rule."""
    legs: List[Leg] = []
    previous_was_lift = False
    wait_count = 0
    total_min = 0
    total_max = 0
    for edge in edges:
        wait = is_lift(edge) and not previous_was_lift
        leg_min = edge.time_min_seconds + (time_model.lift_wait_min_seconds if wait else 0)
        leg_max = edge.time_max_seconds + (time_model.lift_wait_max_seconds if wait else 0)
        legs.append(
            Leg(
                edge_id=edge.edge_id,
                from_node_id=edge.from_node_id,
                to_node_id=edge.to_node_id,
                edge_type=edge.edge_type,
                has_steps=edge.has_steps,
                evidence_status=edge.evidence_status,
                time_min_seconds=leg_min,
                time_max_seconds=leg_max,
                lift_wait_applied=wait,
                source_id=edge.source_id,
            )
        )
        total_min += leg_min
        total_max += leg_max
        wait_count += int(wait)
        previous_was_lift = is_lift(edge)
    return legs, total_min, total_max, wait_count


def path_from_edges(node_ids: Iterable[str], edges: Iterable[RouteEdge], time_model: TimeModel) -> PathResult:
    legs, total_min, total_max, wait_count = cost_edges(edges, time_model)
    return PathResult(
        node_ids=tuple(node_ids),
        legs=tuple(legs),
        time_min_seconds=total_min,
        time_max_seconds=total_max,
        lift_wait_count=wait_count,
    )


def find_path(
    dataset: Dataset,
    origin: str,
    destination: str,
    mode: RouteMode = RouteMode.ordinary,
    time_model: Optional[TimeModel] = None,
) -> Optional[PathResult]:
    """Return the cheapest candidate path under ``mode`` or None when no path exists."""
    time_model = time_model or dataset.time_model
    if origin not in dataset.nodes or destination not in dataset.nodes:
        return None
    if origin == destination:
        return PathResult((origin,), (), 0, 0, 0)

    start = (origin, False)
    # best[state] = (upper bound, lower bound, hop count)
    best: Dict[Tuple[str, bool], Tuple[int, int, int]] = {start: (0, 0, 0)}
    previous: Dict[Tuple[str, bool], Optional[Tuple[Tuple[str, bool], str]]] = {start: None}
    heap: List[Tuple[int, int, int, int, Tuple[str, bool]]] = [(0, 0, 0, 0, start)]
    settled = set()
    counter = 0

    while heap:
        total_max, total_min, hops, _, state = heapq.heappop(heap)
        if state in settled:
            continue
        settled.add(state)
        node_id, arrived_by_lift = state
        if node_id == destination:
            return _reconstruct(previous, state, time_model, dataset.edge_by_id)

        for edge in dataset.outgoing.get(node_id, ()):
            if not edge_allowed(edge, mode):
                continue
            wait = is_lift(edge) and not arrived_by_lift
            next_max = total_max + edge.time_max_seconds + (time_model.lift_wait_max_seconds if wait else 0)
            next_min = total_min + edge.time_min_seconds + (time_model.lift_wait_min_seconds if wait else 0)
            next_state = (edge.to_node_id, is_lift(edge))
            candidate = (next_max, next_min, hops + 1)
            if next_state not in best or candidate < best[next_state]:
                best[next_state] = candidate
                previous[next_state] = (state, edge.edge_id)
                counter += 1
                heapq.heappush(heap, (next_max, next_min, hops + 1, counter, next_state))
    return None


def _reconstruct(
    previous, state, time_model: TimeModel, edge_by_id: Dict[str, RouteEdge]
) -> PathResult:
    edge_ids: List[str] = []
    node_ids: List[str] = [state[0]]
    current = state
    while previous[current] is not None:
        current, edge_id = previous[current]
        edge_ids.append(edge_id)
        node_ids.append(current[0])
    edge_ids.reverse()
    node_ids.reverse()
    # Re-derive the costs from the final edge sequence so the reported figures can be
    # recomputed independently (tests do exactly that).
    edges = [edge_by_id[edge_id] for edge_id in edge_ids]
    return path_from_edges(node_ids, edges, time_model)


def assess_interval(
    time_min_seconds: int,
    time_max_seconds: int,
    buffer_seconds: int,
    gap_minutes: Optional[float],
) -> Optional[str]:
    """Three-state interval assessment against the gap between two classes (None without a gap)."""
    if gap_minutes is None:
        return None
    gap_seconds = int(round(gap_minutes * 60))
    if time_max_seconds + buffer_seconds <= gap_seconds:
        return SUFFICIENT
    if time_min_seconds + buffer_seconds > gap_seconds:
        return INSUFFICIENT_TIME
    return UNCERTAIN
