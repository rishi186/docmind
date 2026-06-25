import sys
import os
import pytest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi.testclient import TestClient


@pytest.fixture
def client():
    os.environ.pop("API_KEY", None)
    if "api.main" in sys.modules:
        del sys.modules["api.main"]
    from api.main import app
    return TestClient(app)


@pytest.fixture
def authed_client():
    os.environ["API_KEY"] = "test-secret-key"
    if "api.main" in sys.modules:
        del sys.modules["api.main"]
    from api.main import app
    c = TestClient(app)
    yield c
    os.environ.pop("API_KEY", None)
    if "api.main" in sys.modules:
        del sys.modules["api.main"]


class TestHealthEndpoint:
    def test_health_returns_200(self, client):
        resp = client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "model" in data

    def test_health_lists_collections(self, client):
        resp = client.get("/api/health")
        assert "collections" in resp.json()


class TestAPIKeyMiddleware:
    def test_no_key_required_when_not_configured(self, client):
        resp = client.get("/api/health")
        assert resp.status_code == 200

    def test_protected_endpoint_without_key(self, authed_client):
        resp = authed_client.get("/api/collections")
        assert resp.status_code == 401
        assert "error" in resp.json()

    def test_protected_endpoint_with_wrong_key(self, authed_client):
        resp = authed_client.get("/api/collections", headers={"X-API-Key": "wrong"})
        assert resp.status_code == 401

    def test_protected_endpoint_with_correct_key(self, authed_client):
        resp = authed_client.get("/api/collections", headers={"X-API-Key": "test-secret-key"})
        assert resp.status_code == 200

    def test_health_exempt_from_auth(self, authed_client):
        resp = authed_client.get("/api/health")
        assert resp.status_code == 200

    def test_docs_exempt_from_auth(self, authed_client):
        resp = authed_client.get("/docs")
        assert resp.status_code == 200


class TestQueryValidation:
    def test_empty_question_rejected(self, client):
        resp = client.post("/api/query", json={"question": ""})
        assert resp.status_code == 422

    def test_missing_question_rejected(self, client):
        resp = client.post("/api/query", json={})
        assert resp.status_code == 422

    def test_question_too_long_rejected(self, client):
        resp = client.post("/api/query", json={"question": "x" * 2001})
        assert resp.status_code == 422

    def test_invalid_collection_rejected(self, client):
        resp = client.post("/api/query", json={"question": "test", "collection_name": "../etc"})
        assert resp.status_code in (422, 400)

    def test_invalid_temperature_rejected(self, client):
        resp = client.post("/api/query", json={"question": "test", "temperature": 2.0})
        assert resp.status_code == 422


class TestUploadValidation:
    def test_no_files_rejected(self, client):
        resp = client.post("/api/upload")
        assert resp.status_code == 422

    def test_invalid_collection_rejected(self, client):
        resp = client.post(
            "/api/upload",
            params={"collection_name": "../etc/passwd"},
            files=[("files", ("test.txt", b"hello", "text/plain"))],
        )
        assert resp.status_code in (422, 400)


class TestCollectionsEndpoint:
    def test_list_collections(self, client):
        resp = client.get("/api/collections")
        assert resp.status_code == 200
        assert "collections" in resp.json()

    def test_stats_for_nonexistent_collection(self, client):
        resp = client.get("/api/collections/nonexistent123/stats")
        assert resp.status_code == 404


class TestCORSSecurity:
    def test_cors_not_wildcard(self, client):
        resp = client.options(
            "/api/health",
            headers={
                "Origin": "http://evil.com",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert resp.headers.get("access-control-allow-origin") != "*"


class TestErrorHandler:
    def test_404_returns_json(self, client):
        resp = client.get("/api/nonexistent")
        assert resp.status_code == 404

    def test_method_not_allowed(self, client):
        resp = client.put("/api/health")
        assert resp.status_code == 405


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
