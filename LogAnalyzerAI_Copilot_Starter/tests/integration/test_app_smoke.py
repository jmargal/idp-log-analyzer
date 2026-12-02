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


def test_openapi_acts_as_detailed_user_manual(client: TestClient) -> None:
    spec = client.get("/openapi.json").json()

    assert "## Manual de uso" in spec["info"]["description"]
    assert {tag["name"] for tag in spec["tags"]} == {
        "Inicio y previsualización",
        "Análisis guardados",
        "Cuentas y sesión",
        "Bibliotecas privadas",
    }
    for path, operations in spec["paths"].items():
        for method, operation in operations.items():
            assert operation["summary"], (path, method)
            assert len(operation["description"].strip()) >= 80, (path, method)
            response_code = next(
                code for code in ("200", "201", "204") if code in operation["responses"]
            )
            assert "X-Request-ID" in operation["responses"][response_code]["headers"]

    multipart = spec["paths"]["/preview/logs"]["post"]["requestBody"]["content"][
        "multipart/form-data"
    ]
    assert "Hasta 2 MiB" in multipart["schema"]["properties"]["log_file"]["description"]
    assert spec["components"]["securitySchemes"]["ProteccionCsrf"]["name"] == "X-CSRF-Token"
    assert spec["components"]["schemas"]["ErrorResponse"]["example"]["error"]["code"]


def test_public_routes_are_business_api_or_authorized_preview(client: TestClient) -> None:
    paths = client.get("/openapi.json").json().get("paths", {})

    preview_paths = {path for path in paths if not path.startswith(f"{API_PREFIX}/")}
    assert preview_paths == {"/preview/logs"}
    assert set(paths["/preview/logs"]) == {"post"}


def test_responses_include_request_id_header(client: TestClient) -> None:
    response = client.get("/openapi.json")

    assert UUID(response.headers["X-Request-ID"]).version == 4
