"""Smoke M0: la app arranca, publica Swagger/OpenAPI y no expone rutas ajenas al contrato."""

from uuid import UUID

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import API_PREFIX


def test_module_level_app_is_importable() -> None:
    from app.main import app

    assert isinstance(app, FastAPI)


def test_openapi_is_served(client: TestClient) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert response.json()["info"]["title"] == "LogAnalyzer AI"


def test_swagger_ui_is_served(client: TestClient) -> None:
    response = client.get("/docs")

    assert response.status_code == 200
    assert "swagger" in response.text.lower()


def test_public_routes_are_business_api_or_authorized_preview(client: TestClient) -> None:
    paths = client.get("/openapi.json").json().get("paths", {})

    preview_paths = {path for path in paths if not path.startswith(f"{API_PREFIX}/")}
    assert preview_paths == {"/preview/logs"}
    assert set(paths["/preview/logs"]) == {"post"}


def test_responses_include_request_id_header(client: TestClient) -> None:
    response = client.get("/openapi.json")

    assert UUID(response.headers["X-Request-ID"]).version == 4
