"""Builds the Recompose back end.

Run it from the backend folder:
    uv run fastapi dev src/backend/main.py
"""

from fastapi import FastAPI

from backend.routers import area, places, plan, route, venues


def create_app() -> FastAPI:
    """Build the app and plug in each group of routes."""
    app = FastAPI(title="Recompose")
    app.include_router(area.router)
    app.include_router(places.router)
    app.include_router(plan.router)
    app.include_router(route.router)
    app.include_router(venues.router)
    return app


app = create_app()
