"""Los datos sinteticos de demostracion se analizan como se espera y evolucionan."""

from collections import defaultdict

from fastapi.testclient import TestClient

from tests.integration.test_analyses_api import BASE
from tests.integration.test_analyses_api import api_client as api_client
from tests.integration.test_repository import gateway as gateway
from tests.integration.test_repository import repository_engine as repository_engine
from tools.seed_demo import build_demo_runs

EXPECTED_FORMATS = {
    "tienda-pedidos": "SPRING_BOOT",
    "pasarela-pagos": "JSON_LINES",
    "web-publica": "NGINX_ACCESS",
    "batch-facturas": "PYTHON_LOGGING",
}


def test_demo_runs_are_deterministic_and_within_limits() -> None:
    first, second = build_demo_runs(), build_demo_runs()
    assert [run.content for run in first] == [run.content for run in second]
    assert len(first) == 16
    assert all(len(run.content) < 2 * 1024 * 1024 for run in first)
    assert [run.day for run in first] == sorted(run.day for run in first)
    assert sum(run.context is not None for run in first) == 1


def test_demo_runs_are_saved_with_expected_formats_and_trends(api_client: TestClient) -> None:
    saved: dict[str, list[str]] = defaultdict(list)
    for run in build_demo_runs():
        files = {"log_file": (run.filename, run.content)}
        if run.context:
            files["context_file"] = (f"{run.application}.md", run.context.encode())
        response = api_client.post(BASE, files=files, data={"application": run.application})
        assert response.status_code == 201, response.text
        body = response.json()
        assert body["format"] == EXPECTED_FORMATS[run.application]
        assert body["statistics"]["unparsed_lines"] == 0
        assert body["statistics"]["unique_issue_groups"] >= 2
        assert body["statistics"]["timeline"] is not None
        assert body["statistics"]["first_event_at"][:10].replace("-", "") in run.filename
        saved[run.application].append(body["id"])

    for application, identifiers in saved.items():
        comparison = api_client.get(
            f"{BASE}/{identifiers[-1]}/compare", params={"baseline_id": identifiers[0]}
        ).json()
        summary = comparison["summary"]
        assert comparison["same_format"] and comparison["same_application"], application
        assert summary["new"] >= 1 and summary["resolved"] >= 1, application
        assert summary["increased"] + summary["decreased"] >= 1, application
    web = api_client.get(f"{BASE}/{saved['web-publica'][0]}").json()["statistics"]
    assert web["http_summary"]["status_classes"]["5xx"] > 0
