"""Registro, cookies, CSRF, revocacion e historial privado con SQLite temporal."""

import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.ai.contracts import DiagnosisContent, DiagnosisRequest
from app.ai.fake import FakeAIProvider
from app.core.config import Settings
from app.db.engine import create_sqlite_engine
from app.db.models import User, UserSession
from app.main import create_app
from tests.integration.test_analyses_api import no_external_network as no_external_network
from tests.integration.test_persistence import _migration_config

ORIGIN = {"Origin": "http://127.0.0.1:5173"}
PASSWORD = "clave sintetica de pruebas"


@pytest.fixture
def account_client(tmp_path: Path, settings: Settings) -> Iterator[TestClient]:
    url = f"sqlite:///{tmp_path / 'accounts.db'}"
    engine = create_sqlite_engine(url)
    with engine.begin() as connection:
        command.upgrade(_migration_config(connection), "head")
    engine.dispose()
    with TestClient(
        create_app(settings.model_copy(update={"database_url": url, "auth_enabled": True}))
    ) as client:
        yield client


def register(client: TestClient, username: str = "demo") -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/register", json={"username": username, "password": PASSWORD}, headers=ORIGIN
    )
    assert response.status_code == 201, response.text
    return {**ORIGIN, "X-CSRF-Token": response.json()["csrf_token"]}


@pytest.mark.parametrize(("password", "expected_status"), [("a" * 7, 422), ("a" * 8, 201)])
def test_registration_requires_eight_character_password(
    account_client: TestClient, password: str, expected_status: int
) -> None:
    response = account_client.post(
        "/api/v1/auth/register",
        json={"username": "length-check", "password": password},
        headers=ORIGIN,
    )
    assert response.status_code == expected_status
    if expected_status == 422:
        assert response.json()["error"]["code"] == "INVALID_FIELD"
        assert password not in response.text
    else:
        assert response.json()["user"]["username"] == "length-check"


@pytest.mark.parametrize("origin", [ORIGIN["Origin"], "https://no-autorizado.invalid", None])
def test_disabled_session_bootstrap_has_scoped_cors(
    settings: Settings, tmp_path: Path, origin: str | None
) -> None:
    database = tmp_path / "bootstrap.db"
    assert not settings.auth_enabled
    configured = settings.model_copy(update={"database_url": f"sqlite:///{database.as_posix()}"})
    headers = {"Origin": origin} if origin is not None else {}
    with TestClient(create_app(configured)) as client:
        response = client.get("/api/v1/auth/session", headers=headers)
        preview = client.post(
            "/preview/logs",
            headers=headers,
            files={"log_file": ("demo.jsonl", b'{"level":"INFO","message":"Demo"}')},
        )
    assert response.status_code == 200 and response.json() == {
        "enabled": False,
        "user": None,
        "csrf_token": None,
        "expires_at": None,
    }
    if origin == ORIGIN["Origin"]:
        assert response.headers["access-control-allow-origin"] == origin
        assert response.headers.get("access-control-allow-credentials") == "true"
        assert "origin" in response.headers["vary"].lower()
    else:
        assert "access-control-allow-origin" not in response.headers
        assert "access-control-allow-credentials" not in response.headers
    assert preview.status_code == (422 if origin == "https://no-autorizado.invalid" else 200)
    assert "access-control-allow-credentials" not in preview.headers
    assert "set-cookie" not in response.headers
    assert not database.exists()


def test_registration_has_http_only_cookie_and_no_plaintext_secrets(
    account_client: TestClient,
) -> None:
    response = account_client.get("/api/v1/auth/session")
    assert response.json() == {
        "enabled": True,
        "user": None,
        "csrf_token": None,
        "expires_at": None,
    }
    register(account_client)
    response = account_client.get("/api/v1/auth/session")
    assert response.json()["user"]["username"] == "demo"
    assert PASSWORD not in response.text
    token = account_client.cookies.get("loganalyzer_session")
    application = account_client.app
    assert isinstance(application, FastAPI)
    with application.state.database_engine.connect() as connection:
        password_hash = connection.scalar(select(User.password_hash))
        token_hash = connection.scalar(select(UserSession.token_hash))
    assert password_hash.startswith("$argon2id$")
    assert token != token_hash
    assert token not in response.text


def test_authentication_protects_every_analysis_operation(account_client: TestClient) -> None:
    identifier = "00000000-0000-4000-8000-000000000001"
    for path in [
        "/api/v1/analyses",
        f"/api/v1/analyses/{identifier}",
        f"/api/v1/analyses/{identifier}/issues",
        f"/api/v1/analyses/{identifier}/report",
        f"/api/v1/analyses/{identifier}/compare?baseline_id={identifier}",
    ]:
        assert account_client.get(path).status_code == 401
    assert account_client.delete(f"/api/v1/analyses/{identifier}").status_code == 401
    assert account_client.post("/preview/logs").status_code == 401
    assert account_client.post("/api/v1/analyses").status_code == 401
    assert account_client.post(f"/api/v1/analyses/{identifier}/diagnose").status_code == 401
    assert (
        account_client.post(
            f"/api/v1/analyses/{identifier}/follow-up", json={"question": "Pregunta sintetica"}
        ).status_code
        == 401
    )


def test_diagnose_enforces_csrf_owner_and_private_cache(
    account_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    application = account_client.app
    assert isinstance(application, FastAPI)
    application.state.settings.ai_provider = "fake"
    original = FakeAIProvider.diagnose
    calls: list[DiagnosisRequest] = []

    async def counted(provider: FakeAIProvider, request: DiagnosisRequest) -> DiagnosisContent:
        calls.append(request)
        return await original(provider, request)

    monkeypatch.setattr(FakeAIProvider, "diagnose", counted)
    first = register(account_client, "primero")
    saved = account_client.post(
        "/api/v1/analyses",
        files={"log_file": ("demo.jsonl", b'{"level":"ERROR","message":"Fallo sintetico"}\n')},
        headers=first,
    )
    assert saved.status_code == 201
    location = saved.headers["Location"]
    for headers in (
        {},
        ORIGIN,
        {**first, "X-CSRF-Token": "a" * 64},
        {**first, "Origin": "https://no-autorizado.invalid"},
    ):
        forbidden = account_client.post(location + "/diagnose", headers=headers)
        assert forbidden.status_code == 403 and forbidden.json()["error"]["code"] == "CSRF_REJECTED"
    duplicated = account_client.post(
        location + "/diagnose",
        headers=[*first.items(), ("Origin", "https://no-autorizado.invalid")],
    )
    assert duplicated.status_code == 403 and duplicated.json()["error"]["code"] == "CSRF_REJECTED"
    assert (
        not calls and account_client.get(location).json()["diagnosis"]["status"] == "NOT_REQUESTED"
    )
    fresh = account_client.post(location + "/diagnose", headers=first)
    assert fresh.status_code == 200 and len(calls) == 1
    second = register(account_client, "segundo")
    for force in ("false", "true"):
        denied = account_client.post(location + "/diagnose?force=" + force, headers=second)
        assert denied.status_code == 404 and denied.json()["error"]["code"] == "ANALYSIS_NOT_FOUND"
    assert len(calls) == 1
    own = account_client.post(
        "/api/v1/analyses",
        files={"log_file": ("otro.jsonl", b'{"level":"INFO","message":"Normal"}\n')},
        headers=second,
    )
    assert own.status_code == 201
    assert (
        account_client.post(own.headers["Location"] + "/diagnose", headers=second).status_code
        == 200
    )
    login = account_client.post(
        "/api/v1/auth/login", json={"username": "primero", "password": PASSWORD}, headers=ORIGIN
    )
    assert login.status_code == 200
    cached = account_client.post(
        location + "/diagnose", headers={**ORIGIN, "X-CSRF-Token": login.json()["csrf_token"]}
    )
    assert cached.status_code == 200 and cached.json()["diagnosis"] == {
        **fresh.json()["diagnosis"],
        "cached": True,
    }
    assert (
        len(calls) == 2
        and account_client.get(location).json()["statistics"] == saved.json()["statistics"]
    )


def test_follow_up_enforces_csrf_and_analysis_ownership(
    account_client: TestClient,
) -> None:
    assert isinstance(account_client.app, FastAPI)
    account_client.app.state.settings.ai_provider = "fake"
    first = register(account_client, "primero")
    saved = account_client.post(
        "/api/v1/analyses",
        files={"log_file": ("demo.jsonl", b'{"level":"ERROR","message":"Fallo sintetico"}\n')},
        headers=first,
    )
    location = saved.headers["Location"]
    assert (
        account_client.post(
            location + "/follow-up", json={"question": "Pregunta sintetica"}, headers=first
        ).status_code
        == 409
    )
    assert account_client.post(location + "/diagnose", headers=first).status_code == 200
    second = register(account_client, "segundo")
    for headers in ({}, first, {**first, "X-CSRF-Token": "a" * 64}):
        denied = account_client.post(
            location + "/follow-up", json={"question": "Pregunta sintetica"}, headers=headers
        )
        assert denied.status_code == 403
        assert denied.json()["error"]["code"] == "CSRF_REJECTED"
    foreign = account_client.post(
        location + "/follow-up", json={"question": "Pregunta sintetica"}, headers=second
    )
    assert foreign.status_code == 404
    assert foreign.json()["error"]["code"] == "ANALYSIS_NOT_FOUND"


def test_compare_hides_analyses_from_other_accounts(account_client: TestClient) -> None:
    content = b'{"level":"ERROR","message":"Fallo sintetico"}\n'
    first = register(account_client, "primero")
    foreign = account_client.post(
        "/api/v1/analyses", files={"log_file": ("demo.jsonl", content)}, headers=first
    ).json()["id"]
    second = register(account_client, "segundo")
    own = [
        account_client.post(
            "/api/v1/analyses", files={"log_file": ("demo.jsonl", content)}, headers=second
        ).json()["id"]
        for _ in range(2)
    ]
    for current, baseline in ((own[0], foreign), (foreign, own[0])):
        denied = account_client.get(
            f"/api/v1/analyses/{current}/compare", params={"baseline_id": baseline}
        )
        assert denied.status_code == 404
        assert denied.json()["error"]["code"] == "ANALYSIS_NOT_FOUND"
        assert foreign not in denied.text
    allowed = account_client.get(
        f"/api/v1/analyses/{own[1]}/compare", params={"baseline_id": own[0]}
    )
    assert allowed.status_code == 200 and allowed.json()["summary"]["unchanged"] == 1


def test_csrf_logout_and_revocation(account_client: TestClient) -> None:
    headers = register(account_client)
    assert account_client.post("/api/v1/auth/logout").status_code == 403
    assert (
        account_client.post(
            "/api/v1/auth/logout", headers={**headers, "X-CSRF-Token": "a" * 63}
        ).status_code
        == 403
    )
    assert (
        account_client.post(
            "/api/v1/auth/logout",
            headers=[(b"Origin", ORIGIN["Origin"].encode()), (b"X-CSRF-Token", b"\xff" * 64)],
        ).status_code
        == 403
    )
    assert (
        account_client.post(
            "/api/v1/auth/logout", headers={**headers, "Origin": "https://evil.invalid"}
        ).status_code
        == 403
    )
    old_token = account_client.cookies.get("loganalyzer_session")
    response = account_client.post("/api/v1/auth/logout", headers=headers)
    assert response.status_code == 204 and response.content == b""
    account_client.cookies.set("loganalyzer_session", old_token)
    assert account_client.get("/api/v1/analyses").status_code == 401


def test_login_is_generic_and_password_change_revokes_sessions(account_client: TestClient) -> None:
    headers = register(account_client)
    for name in ["demo", "no-existe"]:
        response = account_client.post(
            "/api/v1/auth/login", json={"username": name, "password": "incorrecta"}, headers=ORIGIN
        )
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"
        assert "incorrecta" not in response.text
    response = account_client.post(
        "/api/v1/auth/password",
        json={"current_password": PASSWORD, "new_password": "nueva123"},
        headers=headers,
    )
    assert response.status_code == 204
    assert account_client.get("/api/v1/analyses").status_code == 401
    response = account_client.post(
        "/api/v1/auth/login",
        json={"username": "DEMO", "password": "nueva123"},
        headers=ORIGIN,
    )
    assert response.status_code == 200
    assert "HttpOnly" in response.headers["set-cookie"]
    assert "SameSite=strict" in response.headers["set-cookie"]


def test_history_and_children_are_not_accessible_by_other_user(account_client: TestClient) -> None:
    first = register(account_client, "primero")
    log = (Path(__file__).resolve().parents[2] / "examples/spring_boot.log").read_bytes()
    saved = account_client.post(
        "/api/v1/analyses", files={"log_file": ("demo.log", log)}, headers=first
    )
    assert saved.status_code == 201, saved.text
    identifier = saved.json()["id"]
    assert account_client.get("/api/v1/analyses").json()["pagination"]["total"] == 1
    second = register(account_client, "segundo")
    assert account_client.get("/api/v1/analyses").json()["pagination"]["total"] == 0
    for suffix in ["", "/issues", "/report"]:
        response = account_client.get(f"/api/v1/analyses/{identifier}{suffix}")
        assert response.status_code == 404
    assert (
        account_client.delete(f"/api/v1/analyses/{identifier}", headers=second).status_code == 404
    )


def test_origin_and_rate_limit_before_hashing(account_client: TestClient) -> None:
    body = {"username": "demo", "password": PASSWORD}
    assert account_client.post("/api/v1/auth/register", json=body).status_code == 403
    assert (
        account_client.post(
            "/api/v1/auth/register", json=body, headers={"Origin": "null"}
        ).status_code
        == 403
    )
    for _ in range(10):
        assert (
            account_client.post("/api/v1/auth/login", json=body, headers=ORIGIN).status_code == 401
        )
    assert account_client.post("/api/v1/auth/login", json=body, headers=ORIGIN).status_code == 429


def test_expired_session_is_rejected_and_cleared(account_client: TestClient) -> None:
    register(account_client)
    application = account_client.app
    assert isinstance(application, FastAPI)
    with application.state.database_engine.begin() as connection:
        connection.execute(update(UserSession).values(expires_at="2000-01-01T00:00:00.000000Z"))
    assert account_client.get("/api/v1/analyses").status_code == 401
    response = account_client.get("/api/v1/auth/session")
    assert response.json()["user"] is None
    assert "Max-Age=0" in response.headers["set-cookie"]


def test_invalid_unicode_password_has_no_echo_or_internal_error(account_client: TestClient) -> None:
    response = account_client.post(
        "/api/v1/auth/register",
        content=json.dumps({"username": "demo", "password": "\ud800" + "privado-sintetico"}),
        headers={**ORIGIN, "Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert "privado-sintetico" not in response.text


def test_private_libraries_and_snapshot_reuse(account_client: TestClient) -> None:
    first = register(account_client, "primero")
    application = account_client.post(
        "/api/v1/applications",
        json={"name": "Pedidos", "description": "password=secreto-sintetico"},
        headers=first,
    )
    assert application.status_code == 201
    assert "secreto-sintetico" not in application.text
    app_id = application.json()["id"]
    context = account_client.post(
        "/api/v1/contexts",
        json={
            "name": "Contexto pedidos",
            "markdown": "# Version inicial\npassword=secreto-sintetico",
        },
        headers=first,
    )
    assert context.status_code == 201
    context_id = context.json()["id"]
    markdown = context.json()["sanitized_markdown"]
    assert "secreto-sintetico" not in markdown
    assert "sanitized_markdown" not in account_client.get("/api/v1/contexts").text
    log = (Path(__file__).resolve().parents[2] / "examples/spring_boot.log").read_bytes()
    saved = account_client.post(
        "/api/v1/analyses",
        data={"application": application.json()["name"]},
        files={"log_file": ("demo.log", log), "context_file": ("contexto.md", markdown.encode())},
        headers=first,
    )
    assert saved.status_code == 201
    changed = account_client.put(
        f"/api/v1/contexts/{context_id}",
        json={"name": "Contexto editado", "markdown": "# Version nueva"},
        headers=first,
    )
    assert changed.status_code == 200 and changed.json()["version"] == 2
    assert account_client.delete(f"/api/v1/contexts/{context_id}", headers=first).status_code == 204
    assert account_client.delete(f"/api/v1/applications/{app_id}", headers=first).status_code == 204
    detail = account_client.get(f"/api/v1/analyses/{saved.json()['id']}")
    assert detail.json()["application"] == "Pedidos"
    assert detail.json()["context"]["provided"] is True


def test_other_users_cannot_read_edit_or_delete_libraries(account_client: TestClient) -> None:
    first = register(account_client, "primero")
    app_id = account_client.post(
        "/api/v1/applications", json={"name": "Privada"}, headers=first
    ).json()["id"]
    ctx_id = account_client.post(
        "/api/v1/contexts",
        json={"name": "Privado", "markdown": "# Contexto privado"},
        headers=first,
    ).json()["id"]
    second = register(account_client, "segundo")
    assert account_client.get("/api/v1/applications").json()["pagination"]["total"] == 0
    assert account_client.get("/api/v1/contexts").json()["pagination"]["total"] == 0
    assert account_client.get(f"/api/v1/contexts/{ctx_id}").status_code == 404
    for kind, identifier, payload in [
        ("applications", app_id, {"name": "Otro"}),
        ("contexts", ctx_id, {"name": "Otro", "markdown": "# Otro"}),
    ]:
        assert (
            account_client.put(
                f"/api/v1/{kind}/{identifier}", json=payload, headers=second
            ).status_code
            == 404
        )
        assert (
            account_client.delete(f"/api/v1/{kind}/{identifier}", headers=second).status_code == 404
        )


def test_limits_validation_and_duplicate_names(account_client: TestClient) -> None:
    headers = register(account_client)
    assert (
        account_client.post(
            "/api/v1/applications", json={"name": "Demo"}, headers=headers
        ).status_code
        == 201
    )
    assert (
        account_client.post(
            "/api/v1/applications", json={"name": "demo"}, headers=headers
        ).status_code
        == 409
    )
    assert (
        account_client.post(
            "/api/v1/contexts", json={"name": "Demo", "markdown": "x" * 20481}, headers=headers
        ).status_code
        == 422
    )
    assert (
        account_client.post(
            "/api/v1/contexts", json={"name": "Demo", "markdown": "\u00e1" * 11000}, headers=headers
        ).status_code
        == 413
    )
    assert (
        account_client.post(
            "/api/v1/applications", json={"name": "Demo", "user_id": "ajeno"}, headers=headers
        ).status_code
        == 422
    )
    response = account_client.post(
        "/api/v1/auth/register",
        content=b"x" * 4097,
        headers={**ORIGIN, "Content-Type": "application/json"},
    )
    assert response.status_code == 413 and response.json()["error"]["code"] == "REQUEST_TOO_LARGE"
