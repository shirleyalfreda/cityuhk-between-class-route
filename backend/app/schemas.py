"""API contract (pydantic models). The OpenAPI schema at /docs is generated from these.

Field names for route_status / simulation_assessment / time_status match data/demo_cases.json
so that the M2 snapshot and the live API can be compared directly.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from .routing import RouteMode

ROUTE_STATUS_VALUES = ("candidate_path", "insufficient_data", "same_room")


class VenueOut(BaseModel):
    venue_id: str
    building_code: str
    room_code_raw: str
    floor_label: Optional[str] = None
    venue_name: Optional[str] = None
    display_name: str
    venue_type: Optional[str] = None
    node_id: Optional[str] = Field(None, description="Route node attached to the venue; null means no route evidence.")
    source_id: Optional[str] = None


class VenueListOut(BaseModel):
    count: int
    total: int
    limit: int
    offset: int
    venues: List[VenueOut]


class EndpointOut(BaseModel):
    reference: str = Field(description="The reference string that was resolved.")
    resolved: bool
    resolution: Optional[str] = Field(
        None,
        description="How the reference was resolved: venue_id, building_room, alias, room_only.",
    )
    reason: Optional[str] = Field(
        None,
        description="Why it could not be fully resolved: unknown_venue, ambiguous_room_code, empty_reference, no_route_node.",
    )
    venue: Optional[VenueOut] = None


class LegOut(BaseModel):
    edge_id: str
    from_node_id: str
    from_node_name: Optional[str] = None
    to_node_id: str
    to_node_name: Optional[str] = None
    edge_type: str
    has_steps: str
    evidence_status: str
    time_min_seconds: int = Field(description="Edge lower budget including one lift wait when lift_wait_applied is true.")
    time_max_seconds: int
    lift_wait_applied: bool
    source_id: Optional[str] = None


class OrdinaryAlternativeOut(BaseModel):
    """Shown when a step-free mode finds nothing but an ordinary candidate exists."""

    time_min_seconds: int
    time_max_seconds: int
    edge_count: int
    known_step_legs: int = Field(description="Legs that are stairs/escalators or has_steps=true.")
    unknown_step_legs: int = Field(description="Legs whose step status is unknown.")


class RouteOut(BaseModel):
    route_status: str = Field(description="candidate_path | insufficient_data | same_room")
    mode: str
    step_free_status: str = Field(
        description="not_assessed | unconfirmed_candidate | confirmed"
    )
    reason: Optional[str] = None
    message: str
    from_endpoint: EndpointOut
    to_endpoint: EndpointOut
    candidate_node_ids: List[str] = Field(default_factory=list)
    candidate_node_path: str = Field(default="", description="Semicolon separated node ids, same format as demo_cases.json.")
    legs: List[LegOut] = Field(default_factory=list)
    model_time_min_seconds: Optional[int] = Field(None, description="Lower model bound in seconds; null when unknown.")
    model_time_max_seconds: Optional[int] = Field(None, description="Upper model bound in seconds; null when unknown.")
    buffer_seconds: int
    gap_minutes: Optional[float] = None
    gap_seconds: Optional[int] = None
    simulation_assessment: Optional[str] = Field(
        None,
        description="sufficient_under_assumptions | uncertain_under_assumptions | insufficient_under_assumptions | insufficient_route_evidence",
    )
    time_status: str = Field(description="simulation_only_uncalibrated | unknown")
    model_id: str
    lift_wait_count: int = 0
    ordinary_alternative: Optional[OrdinaryAlternativeOut] = None
    disclaimers: List[str] = Field(default_factory=list)


class BatchPair(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    from_ref: str = Field(alias="from", min_length=1)
    to_ref: str = Field(alias="to", min_length=1)
    gap_minutes: Optional[float] = Field(None, ge=0)


class BatchRouteRequest(BaseModel):
    mode: RouteMode = RouteMode.ordinary
    pairs: List[BatchPair] = Field(min_length=1)


class BatchRouteOut(BaseModel):
    count: int
    results: List[RouteOut]


class BudgetMismatchOut(BaseModel):
    edge_id: str
    edge_type: str
    csv_min_seconds: int
    csv_max_seconds: int
    expected_min_seconds: int
    expected_max_seconds: int
    basis: str


class BudgetAuditOut(BaseModel):
    checked: int
    mismatch_count: int
    mismatches: List[BudgetMismatchOut]


class HealthOut(BaseModel):
    status: str
    model_id: str
    model_version: Optional[str]
    time_status: str
    live_lift_status: Optional[str]
    loaded_from: str
    counts: Dict[str, int]
    budget_audit: BudgetAuditOut
