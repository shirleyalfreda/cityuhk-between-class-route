"""FastAPI entry point for the M4 routing service.

Run locally from the repository root:

    uvicorn backend.app.main:app --reload

or from the backend directory:

    uvicorn app.main:app --reload

Interactive docs: http://127.0.0.1:8000/docs
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import List, Optional, Tuple

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .config import Settings
from .routing import RouteMode
from .schemas import (
    BatchRouteOut,
    BatchRouteRequest,
    HealthOut,
    RouteOut,
    VenueListOut,
    VenueOut,
)
from .service import RouteService

API_PREFIX = "/api"
MAX_BATCH_PAIRS = 200

DESCRIPTION = """
Between-class route estimation for CityUHK (group project, member M4).

* `GET /api/route` returns one of `candidate_path`, `insufficient_data` or `same_room`.
* Times are **uncalibrated model ranges** (`model_time_min_seconds` … `model_time_max_seconds`),
  plus a separate `buffer_seconds`; they are null when the route is unknown.
* Modes: `ordinary`, `step_free_confirmed` (official evidence + has_steps=false on every edge),
  `step_free_candidate` (excludes known stepped edges only; still unconfirmed).
* References for `from` / `to` accept a venue id (`VEN-0071`) or building + room text (`LI-1503`, `LAU 15-231`).
"""


def build_service(settings: Optional[Settings] = None) -> RouteService:
    from .repository import build_repository

    settings = settings or Settings.from_env()
    return RouteService(build_repository(settings).load(), settings)


def create_app(service: Optional[RouteService] = None, settings: Optional[Settings] = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if getattr(app.state, "service", None) is None:
            app.state.service = build_service(settings)
        yield

    app = FastAPI(
        title="CityUHK Between-Class Route API",
        description=DESCRIPTION,
        version=__version__,
        lifespan=lifespan,
    )
    resolved = settings or Settings.from_env()
    origins = [origin.strip() for origin in resolved.cors_allow_origins.split(",") if origin.strip()] or ["*"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials="*" not in origins,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )
    app.state.service = service

    def service_for(request: Request) -> RouteService:
        instance = getattr(request.app.state, "service", None)
        if instance is None:
            raise HTTPException(status_code=503, detail="Service data is not loaded yet.")
        return instance

    @app.get(f"{API_PREFIX}/health", response_model=HealthOut, tags=["system"])
    def health(request: Request) -> HealthOut:
        """Dataset counts, model identity and the CSV-vs-time_model budget audit."""
        return service_for(request).health()

    @app.get(f"{API_PREFIX}/venues", response_model=VenueListOut, tags=["venues"])
    def list_venues(
        request: Request,
        q: Optional[str] = Query(None, description="Case-insensitive substring on venue id, building, room or name; 'LI-1503' resolves exactly first."),
        building: Optional[str] = Query(None, description="Exact building code filter, e.g. LI, YEUNG, LAU, CMC, BOC."),
        limit: int = Query(50, ge=1, le=200),
        offset: int = Query(0, ge=0),
    ) -> VenueListOut:
        return service_for(request).search_venues(q, building, limit, offset)

    @app.get(f"{API_PREFIX}/venues/{{reference}}", response_model=VenueOut, tags=["venues"])
    def get_venue(reference: str, request: Request) -> VenueOut:
        """Resolve one venue by id or building+room text; 404 when it is not in the catalogue."""
        endpoint = service_for(request).resolve(reference)
        if endpoint.venue is None:
            raise HTTPException(status_code=404, detail={"reference": reference, "reason": endpoint.reason})
        return endpoint.venue

    @app.get(f"{API_PREFIX}/route", response_model=RouteOut, tags=["routing"])
    def get_route(
        request: Request,
        from_ref: str = Query(..., alias="from", min_length=1, description="Venue id or building+room text."),
        to_ref: str = Query(..., alias="to", min_length=1, description="Venue id or building+room text."),
        mode: RouteMode = Query(RouteMode.ordinary, description="ordinary | step_free_confirmed | step_free_candidate"),
        gap_minutes: Optional[float] = Query(None, ge=0, description="Minutes between the end of one class and the start of the next; enables simulation_assessment."),
    ) -> RouteOut:
        """Estimate a between-class route. Unresolvable venues or missing paths return `insufficient_data` (HTTP 200) with null times."""
        return service_for(request).route(from_ref, to_ref, mode, gap_minutes)

    @app.post(f"{API_PREFIX}/routes/batch", response_model=BatchRouteOut, tags=["routing"])
    def batch_routes(payload: BatchRouteRequest, request: Request) -> BatchRouteOut:
        """Evaluate several venue pairs with one mode (used by the front end to preview a timetable)."""
        if len(payload.pairs) > MAX_BATCH_PAIRS:
            raise HTTPException(status_code=413, detail=f"At most {MAX_BATCH_PAIRS} pairs per request.")
        pairs: List[Tuple[str, str, Optional[float]]] = [
            (pair.from_ref, pair.to_ref, pair.gap_minutes) for pair in payload.pairs
        ]
        results = service_for(request).batch(pairs, payload.mode)
        return BatchRouteOut(count=len(results), results=results)

    return app


app = create_app()
