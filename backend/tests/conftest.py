"""Shared set-up for the tests: pytest finds this file by itself."""

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app


@pytest.fixture
def app():
    """A fresh app for each test, so one test's fakes can't leak into another."""
    return create_app()


@pytest.fixture
def client(app):
    """A pretend browser that calls the app's routes without starting a server."""
    return TestClient(app)
