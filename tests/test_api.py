"""API tests through the FastAPI TestClient against the real handover dataset."""

import pytest

from app.config import Settings
from app.repository import build_repository
from app.service import RouteService

# Fixtures taken from data/demo_cases.json (snapshot of the M2 handover).
VENUE_LI_1503 = "VEN-0071"  # NODE-0074
VENUE_LI_1507 = "VEN-0072"  # NODE-0083
VENUE_NO_NODE = "VEN-0096"  # venue without a route node


def test_health_reports_counts_and_model(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["model_id"] == "MODEL-001"
    assert body["time_status"] == "simulation_only_uncalibrated"
    assert "live_lift_status" in body
    assert body["counts"]["venues"] == 133
    assert body["counts"]["nodes"] == 106
    assert body["counts"]["edges"] == 205
    assert body["budget_audit"]["checked"] > 0
    assert body["budget_audit"]["mismatch_count"] == len(body["budget_audit"]["mismatches"])


def test_list_venues_supports_text_search_and_building_filter(client):
    body = client.get("/api/venues", params={"q": "1503"}).json()
    assert body["total"] >= 1
    assert any(v["venue_id"] == VENUE_LI_1503 for v in body["venues"])

    body = client.get("/api/venues", params={"building": "li", "limit": 5}).json()
    assert 1 <= body["count"] <= 5
    assert all(v["building_code"] == "LI" for v in body["venues"])


def test_exact_reference_ranks_first_in_search(client):
    body = client.get("/api/venues", params={"q": "LI-1503"}).json()
    assert body["venues"][0]["venue_id"] == VENUE_LI_1503


@pytest.mark.parametrize(
    "room,nearby_theatre",
    [
        ("YEUNG B4302", "YEUNG LT7"),
        ("YEUNG G4302", "YEUNG LT11"),
        ("YEUNG Y4302", "YEUNG LT3"),
    ],
)
def test_documented_yeung_classroom_vicinities_remain_unconfirmed(client, room, nearby_theatre):
    venue = client.get(f"/api/venues/{room}").json()
    assert venue["node_id"] is not None

    ordinary = client.get(
        "/api/route",
        params={"from": room, "to": nearby_theatre, "mode": "ordinary", "gap_minutes": 10},
    ).json()
    assert ordinary["route_status"] == "candidate_path"
    assert ordinary["model_time_min_seconds"] == 30
    assert ordinary["model_time_max_seconds"] == 180
    assert all(leg["has_steps"] == "unknown" for leg in ordinary["legs"])
    assert "SRC-026" in ordinary["legs"][0]["source_id"]

    confirmed = client.get(
        "/api/route",
        params={"from": room, "to": nearby_theatre, "mode": "step_free_confirmed", "gap_minutes": 10},
    ).json()
    assert confirmed["route_status"] == "insufficient_data"
    assert confirmed["model_time_min_seconds"] is None


@pytest.mark.parametrize(
    "room,nearby_venue,source_id",
    [
        ("YEUNG B4702", "YEUNG LT8", "SRC-026"),
        ("YEUNG G4702", "YEUNG LT12", "SRC-026"),
        ("YEUNG P4302", "YEUNG LT15", "SRC-026"),
        ("YEUNG P4701", "YEUNG LT16", "SRC-026"),
        ("YEUNG Y4702", "YEUNG LT4", "SRC-026"),
        ("YEUNG P4703", "YEUNG LT16", "SRC-028"),
        ("YEUNG P4704", "YEUNG LT16", "SRC-028"),
        ("YEUNG P1402", "YEUNG LT18", "SRC-029"),
        ("YEUNG P1615", "YEUNG LT18", "SRC-029"),
        ("LI 2510", "LI 1507", "SRC-030"),
        ("LI 3610", "LI 3505", "SRC-006"),
        ("LI 6603", "LI 3610", "SRC-031"),
    ],
)
def test_new_documented_vicinities_have_only_ordinary_candidate_routes(client, room, nearby_venue, source_id):
    venue = client.get(f"/api/venues/{room}").json()
    assert venue["node_id"] is not None

    ordinary = client.get(
        "/api/route", params={"from": room, "to": nearby_venue, "mode": "ordinary"}
    ).json()
    assert ordinary["route_status"] == "candidate_path"
    assert ordinary["model_time_min_seconds"] > 0
    assert ordinary["model_time_max_seconds"] >= ordinary["model_time_min_seconds"]
    assert source_id in ordinary["legs"][0]["source_id"]
    assert ordinary["legs"][0]["has_steps"] == "unknown"

    confirmed = client.get(
        "/api/route", params={"from": room, "to": nearby_venue, "mode": "step_free_confirmed"}
    ).json()
    assert confirmed["route_status"] == "insufficient_data"
    assert confirmed["model_time_min_seconds"] is None


@pytest.mark.parametrize("reference", ["VEN-0071", "LI-1503", "LI 1503", "li-1503"])
def test_get_venue_accepts_ids_and_building_room_text(client, reference):
    body = client.get(f"/api/venues/{reference}").json()
    assert body["venue_id"] == VENUE_LI_1503
    assert body["node_id"] == "NODE-0074"


def test_get_venue_returns_404_for_unknown_reference(client):
    response = client.get("/api/venues/ZZZ-9999")
    assert response.status_code == 404
    assert response.json()["detail"]["reason"] in {"unknown_venue", "ambiguous_room_code"}


def test_route_candidate_path_matches_snapshot_c024(client):
    body = client.get(
        "/api/route",
        params={"from": VENUE_LI_1503, "to": VENUE_LI_1507, "mode": "ordinary", "gap_minutes": 10},
    ).json()
    assert body["route_status"] == "candidate_path"
    assert body["candidate_node_ids"] == ["NODE-0074", "NODE-0035", "NODE-0083"]
    assert body["candidate_node_path"] == "NODE-0074;NODE-0035;NODE-0083"
    assert body["model_time_min_seconds"] == 30
    assert body["model_time_max_seconds"] == 180
    assert body["buffer_seconds"] == 120
    assert body["gap_seconds"] == 600
    assert body["simulation_assessment"] == "sufficient_under_assumptions"
    assert body["time_status"] == "simulation_only_uncalibrated"
    assert body["step_free_status"] == "not_assessed"
    assert len(body["legs"]) == 2
    assert body["legs"][0]["edge_id"] == "EDGE-0142"
    assert body["legs"][0]["has_steps"] in {"unknown", "true", "false"}
    assert body["disclaimers"]


def test_route_accepts_text_references(client):
    body = client.get("/api/route", params={"from": "LI-1503", "to": "LI-1507"}).json()
    assert body["route_status"] == "candidate_path"
    assert body["from_endpoint"]["resolution"] in {"building_room", "alias"}
    assert body["gap_minutes"] is None and body["simulation_assessment"] is None


def test_same_venue_returns_same_room_with_zero_movement(client):
    body = client.get("/api/route", params={"from": VENUE_LI_1503, "to": VENUE_LI_1503, "gap_minutes": 10}).json()
    assert body["route_status"] == "same_room"
    assert body["model_time_min_seconds"] == 0
    assert body["model_time_max_seconds"] == 0
    assert body["buffer_seconds"] == 120
    assert body["simulation_assessment"] == "sufficient_under_assumptions"
    assert body["legs"] == []


def test_insufficient_data_never_reports_zero_minutes(client):
    body = client.get("/api/route", params={"from": VENUE_LI_1503, "to": VENUE_NO_NODE}).json()
    assert body["route_status"] == "insufficient_data"
    assert body["reason"] == "no_route_node_for_to_venue"
    assert body["model_time_min_seconds"] is None
    assert body["model_time_max_seconds"] is None
    assert body["time_status"] == "unknown"
    assert body["simulation_assessment"] == "insufficient_route_evidence"


def test_unknown_venue_is_reported_per_endpoint(client):
    body = client.get("/api/route", params={"from": "NOWHERE-1", "to": VENUE_LI_1503}).json()
    assert body["route_status"] == "insufficient_data"
    assert body["from_endpoint"]["resolved"] is False
    assert body["from_endpoint"]["reason"] == "unknown_venue"
    assert body["reason"] == "unknown_from_venue"
    assert body["to_endpoint"]["venue"]["venue_id"] == VENUE_LI_1503


def test_confirmed_step_free_mode_reports_insufficient_with_ordinary_alternative(client):
    body = client.get(
        "/api/route",
        params={"from": VENUE_LI_1503, "to": VENUE_LI_1507, "mode": "step_free_confirmed"},
    ).json()
    assert body["route_status"] == "insufficient_data"
    assert body["reason"] == "no_path_under_mode"
    assert body["model_time_max_seconds"] is None
    assert body["ordinary_alternative"]["time_max_seconds"] == 180
    assert body["ordinary_alternative"]["edge_count"] == 2


def test_candidate_mode_is_labelled_unconfirmed(client):
    body = client.get(
        "/api/route",
        params={"from": VENUE_LI_1503, "to": VENUE_LI_1507, "mode": "step_free_candidate"},
    ).json()
    if body["route_status"] == "candidate_path":
        assert body["step_free_status"] == "unconfirmed_candidate"
        assert all(leg["has_steps"] != "true" for leg in body["legs"])
        assert any("not a confirmed step-free" in text for text in body["disclaimers"])
    else:
        assert body["reason"] == "no_path_under_mode"
        assert body["model_time_max_seconds"] is None


def test_invalid_mode_is_rejected(client):
    assert client.get("/api/route", params={"from": VENUE_LI_1503, "to": VENUE_LI_1507, "mode": "fast"}).status_code == 422


def test_missing_required_reference_is_rejected(client):
    assert client.get("/api/route", params={"from": VENUE_LI_1503}).status_code == 422
    assert client.get("/api/route", params={"from": VENUE_LI_1503, "to": "", }).status_code == 422


def test_negative_gap_is_rejected(client):
    response = client.get("/api/route", params={"from": VENUE_LI_1503, "to": VENUE_LI_1507, "gap_minutes": -1})
    assert response.status_code == 422


def test_batch_routes(client):
    response = client.post(
        "/api/routes/batch",
        json={
            "mode": "ordinary",
            "pairs": [
                {"from": VENUE_LI_1503, "to": VENUE_LI_1507, "gap_minutes": 10},
                {"from": VENUE_LI_1503, "to": VENUE_NO_NODE, "gap_minutes": 10},
            ],
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2
    assert body["results"][0]["route_status"] == "candidate_path"
    assert body["results"][1]["route_status"] == "insufficient_data"


def test_batch_rejects_empty_pair_list(client):
    assert client.post("/api/routes/batch", json={"pairs": []}).status_code == 422


def test_openapi_document_is_available(client):
    schema = client.get("/openapi.json").json()
    assert "/api/route" in schema["paths"]
    parameters = schema["paths"]["/api/route"]["get"]["parameters"]
    mode_schema = next(parameter["schema"] for parameter in parameters if parameter["name"] == "mode")
    if "$ref" in mode_schema:
        mode_schema = schema["components"]["schemas"][mode_schema["$ref"].split("/")[-1]]
    enum = mode_schema["enum"]
    assert set(enum) == {"ordinary", "step_free_confirmed", "step_free_candidate"}


def test_service_can_be_built_from_default_settings():
    service = RouteService(build_repository(Settings()).load(), Settings())
    assert service.dataset.venue_count == 133
    assert service.health().status == "ok"
