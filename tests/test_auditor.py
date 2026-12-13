import json
import pytest
from fastapi.testclient import TestClient
from backend import main
from backend.analyzer import analyze


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", str(tmp_path / "test.db"))
    monkeypatch.delenv("API_KEY", raising=False)
    with TestClient(main.app) as c:
        yield c


def test_ast_aliases_and_safe_calls():
    result = analyze(
        {
            "app.py": "from pickle import loads as read\nread(payload)\nimport subprocess as sp\nsp.run(command, shell=True)\n"
        }
    )
    assert {f["rule"] for f in result["findings"]} == {"PY003", "PY002"}
    assert not analyze({"safe.py": "import json\njson.loads(payload)\n"})["findings"]


def test_secret_values_never_return_or_persist(client, tmp_path):
    secret = "synthetic-credential-value-123"
    response = client.post(
        "/api/audits", json={"files": {"config.py": f'api_key = "{secret}"'}}
    )
    assert response.status_code == 200
    assert response.json()["findings"][0]["rule"] == "SEC001"
    assert secret not in response.text
    assert secret not in client.get("/api/audits").text
    assert secret.encode() not in open(main.DB, "rb").read()


def test_validation_auth_and_report(client, monkeypatch):
    assert (
        client.post(
            "/api/audits", json={"files": {"../evil.py": "eval(x)"}}
        ).status_code
        == 422
    )
    assert client.post("/api/audits", json={"files": {}}).status_code == 422
    monkeypatch.setenv("API_KEY", "test-only-key")
    assert client.get("/api/audits").status_code == 401
    response = client.post(
        "/api/audits",
        headers={"X-API-Key": "test-only-key"},
        json={"files": {"a.py": "eval(x)"}},
    )
    audit = response.json()
    assert (
        client.get(
            f"/api/audits/{audit['id']}/report", headers={"X-API-Key": "test-only-key"}
        ).json()["id"]
        == audit["id"]
    )
    assert (
        client.get(
            "/api/audits/unknown/report", headers={"X-API-Key": "test-only-key"}
        ).status_code
        == 404
    )


def test_no_execution_and_parse_failure(client, tmp_path):
    target = tmp_path / "should-not-exist"
    result = client.post(
        "/api/audits",
        json={
            "files": {
                "unsafe.py": f"open({str(target)!r}, 'w').write('executed')",
                "syntax.py": "def !!!",
            }
        },
    ).json()
    assert not target.exists()
    assert any(f["rule"] == "PARSE001" for f in result["findings"])


def test_github_rejects_urls_and_osv_empty(client):
    assert (
        client.post(
            "/api/github", json={"repository": "http://127.0.0.1/admin"}
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/dependencies", json={"requirements": "requests>=2"}
        ).status_code
        == 422
    )


def test_deterministic_explanation(client):
    audit = client.post("/api/audits", json={"files": {"x.py": "eval(value)"}}).json()
    result = client.post(f"/api/audits/{audit['id']}/explain").json()
    assert result["mode"] == "deterministic"
    assert "allowlist" in result["text"]


def test_osv_sends_only_package_metadata(client, monkeypatch):
    import httpx

    original = httpx.AsyncClient
    captured = []

    def handler(request):
        captured.append(json.loads(request.content))
        return httpx.Response(
            200, json={"results": [{"vulns": [{"id": "TEST-ADVISORY"}]}]}
        )

    monkeypatch.setattr(
        main.httpx,
        "AsyncClient",
        lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs),
    )
    response = client.post(
        "/api/dependencies",
        json={"requirements": "requests==2.19.1\n# private note never sent"},
    )
    assert response.status_code == 200
    assert captured == [
        {
            "queries": [
                {
                    "package": {"name": "requests", "ecosystem": "PyPI"},
                    "version": "2.19.1",
                }
            ]
        }
    ]
    assert response.json()["packages"][0]["advisories"][0]["id"] == "TEST-ADVISORY"


def test_external_failure_is_explicit(client, monkeypatch):
    import httpx

    original = httpx.AsyncClient

    def handler(request):
        raise httpx.ConnectError("unavailable", request=request)

    monkeypatch.setattr(
        main.httpx,
        "AsyncClient",
        lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs),
    )
    assert (
        client.post("/api/github", json={"repository": "owner/repo"}).status_code == 502
    )
    assert (
        client.post(
            "/api/dependencies", json={"requirements": "requests==2.19.1"}
        ).status_code
        == 502
    )


@pytest.mark.parametrize(
    "payload",
    [
        [],
        {},
        {"results": []},
        {"results": [None]},
        {"results": [{"error": "unavailable"}]},
        {"results": [{"vulns": "not-a-list"}]},
    ],
)
def test_malformed_osv_never_looks_clean(client, monkeypatch, payload):
    import httpx

    original = httpx.AsyncClient
    monkeypatch.setattr(
        main.httpx,
        "AsyncClient",
        lambda **kwargs: original(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, json=payload)
            ),
            **kwargs,
        ),
    )
    assert (
        client.post(
            "/api/dependencies", json={"requirements": "requests==2.19.1"}
        ).status_code
        == 502
    )


@pytest.mark.parametrize("payload", [[], {}, {"response": " "}, {"response": 17}])
def test_malformed_ollama_is_unavailable(client, monkeypatch, payload):
    import httpx

    audit = client.post("/api/audits", json={"files": {"test.py": "eval(x)"}}).json()
    monkeypatch.setenv("OLLAMA_MODEL", "test-fixture")
    original = httpx.AsyncClient
    monkeypatch.setattr(
        main.httpx,
        "AsyncClient",
        lambda **kwargs: original(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, json=payload)
            ),
            **kwargs,
        ),
    )
    assert client.post(f"/api/audits/{audit['id']}/explain").status_code == 503


def test_malformed_github_metadata_is_upstream_error(client, monkeypatch):
    import httpx

    original = httpx.AsyncClient
    monkeypatch.setattr(
        main.httpx,
        "AsyncClient",
        lambda **kwargs: original(
            transport=httpx.MockTransport(lambda request: httpx.Response(200, json={})),
            **kwargs,
        ),
    )
    assert (
        client.post("/api/github", json={"repository": "owner/repo"}).status_code == 502
    )
