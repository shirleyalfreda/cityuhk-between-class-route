"""Application service: venue resolution, route orchestration and health/audit reporting.

Return rules (data/README.md "运行结果应怎样显示"):
1. ordinary mode with a continuous candidate path -> candidate_path, "estimate under assumptions";
2. no location / no path -> insufficient_data with null times (never 0, never "unreachable");
3. same venue id -> same_room with 0 movement time, the buffer is kept separately;
4. confirmed step-free needs official evidence + has_steps=false on every edge.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from .config import Settings
from .domain import (
    BUILDING_CODES,
    Dataset,
    RouteEdge,
    TimeModel,
    Venue,
    floor_number,
    normalize_room_code,
)
from .graph import build_graph
from .routing import (
    HAS_STEPS,
    UNKNOWN_STEPS,
    RouteMode,
    assess_interval,
    find_path,
)
from .schemas import (
    BudgetAuditOut,
    BudgetMismatchOut,
    EndpointOut,
    HealthOut,
    LegOut,
    OrdinaryAlternativeOut,
    RouteOut,
    VenueListOut,
    VenueOut,
)

DISCLAIMER_MODEL = (
    "Travel times are uncalibrated model estimates (MODEL-001); they are not measurements, "
    "confidence intervals or a guarantee that you will arrive on time."
)
DISCLAIMER_CANDIDATE = (
    "Candidate route from documentary evidence; connectivity, doorways and present access "
    "restrictions are not fully confirmed."
)
DISCLAIMER_STEP_FREE_CANDIDATE = (
    "Known stepped segments were excluded, but edges with unknown step status remain; "
    "this is not a confirmed step-free or accessible route."
)
DISCLAIMER_STEP_FREE_CONFIRMED = (
    "Every edge on this path has official evidence and has_steps=false."
)
DISCLAIMER_INSUFFICIENT = (
    "Available evidence does not establish a route; this does not prove that the destination "
    "is physically unreachable."
)
DISCLAIMER_SAME_ROOM = (
    "Same venue identifier, so movement time is zero. This is a scheduling result, not a "
    "verified accessible route."
)
DISCLAIMER_LIVE_LIFT = "No live lift status is available; lift waiting is an assumed range."

REASON_MESSAGES: Dict[str, str] = {
    "unknown_from_venue": "The origin reference could not be matched to a catalogue venue.",
    "unknown_to_venue": "The destination reference could not be matched to a catalogue venue.",
    "no_route_node_for_from_venue": "The origin venue has no route node in the candidate network.",
    "no_route_node_for_to_venue": "The destination venue has no route node in the candidate network.",
    "no_path_under_mode": "No continuous path satisfies the selected mode; see ordinary_alternative.",
    "no_path_in_graph": "No continuous candidate path exists between these nodes in any mode.",
}

def _split_building(reference: str) -> Tuple[Optional[str], str]:
    """Split a reference such as 'LI-1503', 'LI 1503' or 'LAU15-231' into (building, room)."""
    text = reference.strip()
    upper = text.upper()
    for code in sorted(BUILDING_CODES, key=len, reverse=True):
        if upper == code:
            return code, ""
        if upper.startswith(code) and (len(upper) == len(code) or not upper[len(code)].isalpha()):
            return code, text[len(code):].strip(" -_")
    return None, text


class RouteService:
    def __init__(self, dataset: Dataset, settings: Optional[Settings] = None):
        self.settings = settings or Settings()
        self.dataset = dataset
        self.graph = build_graph(dataset)
        self._budget_audit: Optional[BudgetAuditOut] = None

    # ------------------------------------------------------------------ health
    def health(self) -> HealthOut:
        model = self.dataset.time_model
        return HealthOut(
            status="ok",
            model_id=model.model_id,
            model_version=model.version,
            time_status="simulation_only_uncalibrated",
            live_lift_status=model.live_lift_status,
            loaded_from=self.dataset.loaded_from,
            counts={
                "venues": len(self.dataset.venues),
                "aliases": len(self.dataset.aliases),
                "nodes": len(self.dataset.nodes),
                "edges": len(self.dataset.edges),
                "sources": len(self.dataset.sources),
            },
            budget_audit=self.budget_audit(),
        )

    def budget_audit(self) -> BudgetAuditOut:
        """Compare materialised CSV edge budgets with time_model.json rules (README: parameters and budgets must stay in sync)."""
        if self._budget_audit is None:
            model = self.dataset.time_model
            checked = 0
            mismatches: List[BudgetMismatchOut] = []
            for edge in self.dataset.edges:
                expected, basis = self._expected_budget(edge, model)
                if expected is None:
                    continue
                checked += 1
                if (edge.time_min_seconds, edge.time_max_seconds) != expected:
                    mismatches.append(
                        BudgetMismatchOut(
                            edge_id=edge.edge_id,
                            edge_type=edge.edge_type,
                            csv_min_seconds=edge.time_min_seconds,
                            csv_max_seconds=edge.time_max_seconds,
                            expected_min_seconds=expected[0],
                            expected_max_seconds=expected[1],
                            basis=basis,
                        )
                    )
            self._budget_audit = BudgetAuditOut(
                checked=checked, mismatch_count=len(mismatches), mismatches=mismatches
            )
        return self._budget_audit

    def _expected_budget(self, edge: RouteEdge, model: TimeModel) -> Tuple[Optional[Tuple[int, int]], str]:
        if edge.is_lift:
            origin = self.dataset.nodes[edge.from_node_id]
            destination = self.dataset.nodes[edge.to_node_id]
            origin_floor = floor_number(origin.floor_label)
            destination_floor = floor_number(destination.floor_label)
            if origin_floor is None or destination_floor is None:
                return None, "symbolic floor label"
            floors = max(1, abs(destination_floor - origin_floor))
            return (
                floors * model.lift_seconds_per_floor[0],
                floors * model.lift_seconds_per_floor[1],
            ), f"{floors} floor(s) x lift_seconds_per_floor"
        rule = model.rule_for(edge.edge_type)
        if rule is None:
            return None, "no rule for edge_type"
        return rule, f"edge_rules.{edge.edge_type}"

    # ------------------------------------------------------------------ venues
    def venue_out(self, venue: Venue) -> VenueOut:
        return VenueOut(
            venue_id=venue.venue_id,
            building_code=venue.building_code,
            room_code_raw=venue.room_code_raw,
            floor_label=venue.floor_label,
            venue_name=venue.venue_name,
            display_name=venue.display_name,
            venue_type=venue.venue_type,
            node_id=self.dataset.node_by_venue.get(venue.venue_id),
            source_id=venue.source_id,
        )

    def search_venues(
        self,
        query: Optional[str] = None,
        building: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> VenueListOut:
        venues = list(self.dataset.venues.values())
        if building:
            wanted = building.strip().upper()
            venues = [v for v in venues if v.building_code.upper() == wanted]
        if query:
            needle = query.strip().upper()
            resolved_venue = self.resolve(query).venue
            venue_from_ref = (
                self.dataset.venues.get(resolved_venue.venue_id)
                if resolved_venue is not None else None
            )

            def matches(venue: Venue) -> bool:
                haystacks = (
                    venue.venue_id.upper(),
                    venue.building_code.upper(),
                    venue.room_code_raw.upper(),
                    venue.display_name.upper(),
                    f"{venue.building_code}{venue.room_code_raw}".upper(),
                )
                return any(needle in haystack for haystack in haystacks)

            matching_venues = [v for v in venues if matches(v)]
            # A valid building-room reference (for example LI-1503) may not be
            # a literal substring of the display name (LI 1503). Keep the
            # resolved venue in search results without bypassing the building
            # filter applied above.
            if venue_from_ref is not None and venue_from_ref in venues:
                if venue_from_ref not in matching_venues:
                    matching_venues.append(venue_from_ref)
            venues = matching_venues
            if venue_from_ref is not None and venue_from_ref in venues:
                venues.remove(venue_from_ref)
                venues.sort(key=lambda v: v.venue_id)
                venues.insert(0, venue_from_ref)
            else:
                venues.sort(key=lambda v: v.venue_id)
        else:
            venues.sort(key=lambda v: v.venue_id)
        return VenueListOut(
            count=len(venues[offset: offset + limit]),
            total=len(venues),
            limit=limit,
            offset=offset,
            venues=[self.venue_out(v) for v in venues[offset: offset + limit]],
        )

    def resolve(self, reference: str) -> EndpointOut:
        """Resolve a venue id, 'BUILDING room' text, an alias or a unique room number."""
        text = (reference or "").strip()
        if not text:
            return EndpointOut(reference=reference, resolved=False, reason="empty_reference")
        dataset = self.dataset

        venue: Optional[Venue] = None
        how: Optional[str] = None
        reason: Optional[str] = None

        venue = dataset.venues.get(text.upper())
        if venue is not None:
            how = "venue_id"
        else:
            building, room = _split_building(text)
            canonical = normalize_room_code(room)
            if building is not None:
                venue_id = dataset.alias_index.get((building, canonical.upper()))
                if venue_id:
                    venue = dataset.venues[venue_id]
                    how = "alias"
                else:
                    venue_id = dataset.venue_by_building_room.get((building, canonical.upper())) or dataset.venue_by_building_room.get((building, room.upper()))
                    if venue_id:
                        venue = dataset.venues[venue_id]
                        how = "building_room"
            else:
                matches = [
                    v for v in dataset.venues.values()
                    if v.room_code_raw.upper() == canonical.upper()
                ]
                if len(matches) == 1:
                    venue = matches[0]
                    how = "room_only"
                elif len(matches) > 1:
                    reason = "ambiguous_room_code"

        if venue is None:
            return EndpointOut(
                reference=text, resolved=False, reason=reason or "unknown_venue"
            )

        node_id = dataset.node_by_venue.get(venue.venue_id)
        if node_id is None:
            reason = "no_route_node"
        return EndpointOut(
            reference=text,
            resolved=node_id is not None,
            resolution=how,
            reason=reason,
            venue=self.venue_out(venue),
        )

    # ------------------------------------------------------------------ routes
    def route(
        self,
        from_ref: str,
        to_ref: str,
        mode: RouteMode = RouteMode.ordinary,
        gap_minutes: Optional[float] = None,
    ) -> RouteOut:
        mode = RouteMode(mode)
        dataset = self.dataset
        model = dataset.time_model
        origin = self.resolve(from_ref)
        destination = self.resolve(to_ref)
        gap_seconds = None if gap_minutes is None else int(round(gap_minutes * 60))

        result = RouteOut(
            route_status="insufficient_data",
            mode=mode.value,
            step_free_status="not_assessed",
            message="",
            from_endpoint=origin,
            to_endpoint=destination,
            model_time_min_seconds=None,
            model_time_max_seconds=None,
            buffer_seconds=model.safety_buffer_seconds,
            gap_minutes=gap_minutes,
            gap_seconds=gap_seconds,
            simulation_assessment="insufficient_route_evidence",
            time_status="unknown",
            model_id=model.model_id,
            disclaimers=[DISCLAIMER_MODEL, DISCLAIMER_LIVE_LIFT, DISCLAIMER_INSUFFICIENT],
        )

        if origin.venue is None:
            return self._insufficient(result, "unknown_from_venue")
        if destination.venue is None:
            return self._insufficient(result, "unknown_to_venue")

        if origin.venue.venue_id == destination.venue.venue_id:
            result.route_status = "same_room"
            result.step_free_status = "not_applicable"
            result.message = "Origin and destination share the same venue identifier; movement time is zero."
            result.model_time_min_seconds = 0
            result.model_time_max_seconds = 0
            result.candidate_node_ids = [origin.venue.node_id] if origin.venue.node_id else []
            result.candidate_node_path = origin.venue.node_id or ""
            result.time_status = "simulation_only_uncalibrated"
            result.simulation_assessment = assess_interval(0, 0, model.safety_buffer_seconds, gap_minutes)
            result.disclaimers = [DISCLAIMER_MODEL, DISCLAIMER_SAME_ROOM]
            return result

        if origin.venue.node_id is None:
            return self._insufficient(result, "no_route_node_for_from_venue")
        if destination.venue.node_id is None:
            return self._insufficient(result, "no_route_node_for_to_venue")

        path = find_path(dataset, origin.venue.node_id, destination.venue.node_id, mode, model)
        if path is None:
            ordinary = find_path(dataset, origin.venue.node_id, destination.venue.node_id, RouteMode.ordinary, model)
            if ordinary is None:
                return self._insufficient(result, "no_path_in_graph")
            result.ordinary_alternative = self._alternative_summary(ordinary.legs)
            return self._insufficient(result, "no_path_under_mode")

        result.route_status = "candidate_path"
        result.candidate_node_ids = list(path.node_ids)
        result.candidate_node_path = ";".join(path.node_ids)
        result.legs = [self._leg_out(leg) for leg in path.legs]
        result.model_time_min_seconds = path.time_min_seconds
        result.model_time_max_seconds = path.time_max_seconds
        result.lift_wait_count = path.lift_wait_count
        result.time_status = "simulation_only_uncalibrated"
        result.simulation_assessment = assess_interval(
            path.time_min_seconds, path.time_max_seconds, model.safety_buffer_seconds, gap_minutes
        )

        unknown_legs = sum(1 for leg in path.legs if leg.has_steps == UNKNOWN_STEPS)
        if mode is RouteMode.ordinary:
            result.step_free_status = "not_assessed"
            result.message = (
                "Candidate route found; connections and access status are not fully confirmed. "
                f"Time is an assumed estimate; {unknown_legs} of {len(path.legs)} legs have unknown step status."
            )
            result.disclaimers = [DISCLAIMER_MODEL, DISCLAIMER_CANDIDATE, DISCLAIMER_LIVE_LIFT]
        elif mode is RouteMode.step_free_candidate:
            result.step_free_status = "unconfirmed_candidate"
            result.message = (
                "Candidate route excluding known stepped segments; unknown-step edges remain, "
                "so step-free access is not confirmed."
            )
            result.disclaimers = [DISCLAIMER_MODEL, DISCLAIMER_STEP_FREE_CANDIDATE, DISCLAIMER_LIVE_LIFT]
        else:
            result.step_free_status = "confirmed"
            result.message = "Confirmed step-free candidate: every edge has official evidence and has_steps=false."
            result.disclaimers = [DISCLAIMER_STEP_FREE_CONFIRMED, DISCLAIMER_LIVE_LIFT]
        return result

    def batch(
        self, pairs: List[Tuple[str, str, Optional[float]]], mode: RouteMode = RouteMode.ordinary
    ) -> List[RouteOut]:
        return [self.route(from_ref, to_ref, mode, gap) for from_ref, to_ref, gap in pairs]

    # ------------------------------------------------------------------ helpers
    def _leg_out(self, leg) -> LegOut:
        return LegOut(
            edge_id=leg.edge_id,
            from_node_id=leg.from_node_id,
            from_node_name=self.dataset.nodes[leg.from_node_id].label,
            to_node_id=leg.to_node_id,
            to_node_name=self.dataset.nodes[leg.to_node_id].label,
            edge_type=leg.edge_type,
            has_steps=leg.has_steps,
            evidence_status=leg.evidence_status,
            time_min_seconds=leg.time_min_seconds,
            time_max_seconds=leg.time_max_seconds,
            lift_wait_applied=leg.lift_wait_applied,
            source_id=leg.source_id,
        )

    def _alternative_summary(self, legs) -> OrdinaryAlternativeOut:
        return OrdinaryAlternativeOut(
            time_min_seconds=sum(leg.time_min_seconds for leg in legs),
            time_max_seconds=sum(leg.time_max_seconds for leg in legs),
            edge_count=len(legs),
            known_step_legs=sum(1 for leg in legs if leg.has_steps == HAS_STEPS or leg.edge_type in ("stairs", "escalator")),
            unknown_step_legs=sum(1 for leg in legs if leg.has_steps == UNKNOWN_STEPS),
        )

    def _insufficient(self, result: RouteOut, reason: str) -> RouteOut:
        result.reason = reason
        result.message = REASON_MESSAGES.get(reason, reason)
        result.simulation_assessment = "insufficient_route_evidence"
        result.time_status = "unknown"
        result.disclaimers = [DISCLAIMER_MODEL, DISCLAIMER_INSUFFICIENT, DISCLAIMER_LIVE_LIFT]
        return result
