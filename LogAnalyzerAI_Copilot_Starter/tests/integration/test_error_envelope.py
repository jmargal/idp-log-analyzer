"""Envoltura homogénea de errores (anexo §8.3, §17) sobre rutas solo de test."""

from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.errors import AppError, ErrorCode


@pytest.fixture
def app_with_test_routes(app: FastAPI) -> FastAPI:
    @app.get("/_test/app-error")
    def raise_app_error() -> None:
        raise AppError(ErrorCode.ANALYSIS_NOT_FOUND)

    @app.get("/_test/validation")
    def needs_int(page: int) -> int:
        return page

    @app.get("/_test/boom")
    def boom() -> None:
        raise RuntimeError("password=sk-secreto-123 /tmp/ruta/interna")

    return app


@pytest.fixture
def test_client(app_with_test_routes: FastAPI) -> TestClient:
    return TestClient(app_with_test_routes, raise_server_exceptions=False)


def _assert_envelope(body: dict[str, object], header_request_id: str) -> dict[str, object]:
    assert set(body) == {"error"}
    error = body["error"]
    assert isinstance(error, dict)
    assert set(error) == {"code", "message", "details", "request_id"}
    assert error["request_id"] == header_request_id
    assert UUID(str(error["request_id"])).version == 4
    return error


def test_app_error_uses_contract_envelope(test_client: TestClient) -> None:
    response = test_client.get("/_test/app-error")

    assert response.status_code == 404
    error = _assert_envelope(response.json(), response.headers["X-Request-ID"])
    assert error["code"] == "ANALYSIS_NOT_FOUND"
    assert error["details"] == {}


def test_validation_error_is_wrapped_without_echoing_input(test_client: TestClient) -> None:
    response = test_client.get("/_test/validation", params={"page": "no-es-numero"})

    assert response.status_code == 422
    error = _assert_envelope(response.json(), response.headers["X-Request-ID"])
    assert error["code"] == "INVALID_FIELD"
    assert error["details"] == {"fields": ["query.page"]}
    assert "no-es-numero" not in response.text


def test_unexpected_error_hides_internals(test_client: TestClient) -> None:
    response = test_client.get("/_test/boom")

    assert response.status_code == 500
    error = _assert_envelope(response.json(), response.headers["X-Request-ID"])
    assert error["code"] == "INTERNAL_ERROR"
    for leaked in ("sk-secreto", "password", "/tmp/ruta", "RuntimeError", "Traceback"):
        assert leaked not in response.text


def test_unknown_route_uses_envelope(test_client: TestClient) -> None:
    response = test_client.get("/api/v1/no-existe")

    assert response.status_code == 404
    error = _assert_envelope(response.json(), response.headers["X-Request-ID"])
    assert error["code"] == "ROUTE_NOT_FOUND"


def test_wrong_method_uses_envelope_and_keeps_allow_header(test_client: TestClient) -> None:
    response = test_client.post("/_test/app-error")

    assert response.status_code == 405
    error = _assert_envelope(response.json(), response.headers["X-Request-ID"])
    assert error["code"] == "METHOD_NOT_ALLOWED"
    assert "GET" in response.headers["Allow"]


def test_request_ids_are_unique_per_request(test_client: TestClient) -> None:
    first = test_client.get("/_test/app-error").json()["error"]["request_id"]
    second = test_client.get("/_test/app-error").json()["error"]["request_id"]

    assert first != second


def test_client_supplied_request_id_is_ignored(test_client: TestClient) -> None:
    response = test_client.get("/_test/app-error", headers={"X-Request-ID": "inyectado"})

    assert response.json()["error"]["request_id"] != "inyectado"


@pytest.mark.parametrize(
    "host",
    [
        "auditoria.invalid",
        "127.0.0.1.evil.invalid",
        "localhost:bad",
        "[::1",
        "localhost/path",
        "user@localhost",
    ],
)
def test_untrusted_host_is_rejected_before_routes(test_client: TestClient, host: str) -> None:
    response = test_client.get("/_test/boom", headers={"Host": host, "Origin": f"http://{host}"})
    assert response.status_code == 422
    error = _assert_envelope(response.json(), response.headers["X-Request-ID"])
    assert error["code"] == "INVALID_FIELD" and error["details"] == {}
    assert host not in response.text


@pytest.mark.parametrize(
    "host", ["localhost", "localhost:8000", "127.0.0.1:8000", "[::1]", "[::1]:8000"]
)
def test_loopback_hosts_remain_supported(test_client: TestClient, host: str) -> None:
    response = test_client.get("/_test/app-error", headers={"Host": host})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "ANALYSIS_NOT_FOUND"


def test_duplicate_hosts_are_rejected(test_client: TestClient) -> None:
    response = test_client.get(
        "/_test/boom", headers=[("Host", "testserver"), ("Host", "localhost")]
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_FIELD"
