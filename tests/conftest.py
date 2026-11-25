"""Shared fixtures: the real handover dataset, a RouteService and a TestClient."""

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.repository import build_repository
from app.service import RouteService


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings()


@pytest.fixture(scope="session")
def dataset(settings):
    return build_repository(settings).load()


@pytest.fixture(scope="session")
def service(dataset, settings) -> RouteService:
    return RouteService(dataset, settings)


@pytest.fixture(scope="session")
def client(service):
    app = create_app(service=service)
    with TestClient(app) as test_client:
        yield test_client
