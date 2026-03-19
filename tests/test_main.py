from fastapi.testclient import TestClient
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

os.environ["EXCHANGE_API_KEY"] = "bbc6af0889bdac74ea22cf03"

from app.main import app

client = TestClient(app)


def test_health_check():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_convert_success(monkeypatch):
    import httpx

    async def mock_get(self, url, **kwargs):
        class MockResp:
            status_code = 200
            def json(self):
                return {"conversion_result": 83.45}
        return MockResp()

    monkeypatch.setattr(httpx.AsyncClient, "get", mock_get)
    r = client.get("/convert?from_c=USD&to_c=INR&amount=1")
    assert r.status_code == 200
    assert r.json()["result"] == 83.45


def test_convert_api_failure(monkeypatch):
    import httpx

    async def mock_get(self, url, **kwargs):
        class MockResp:
            status_code = 500
            def json(self):
                return {}
        return MockResp()

    monkeypatch.setattr(httpx.AsyncClient, "get", mock_get)
    r = client.get("/convert?from_c=USD&to_c=INR&amount=1")
    assert r.status_code == 502


def test_missing_api_key():
    import importlib
    import app.main as main_module
    original = os.environ.pop("EXCHANGE_API_KEY", None)
    importlib.reload(main_module)
    from app.main import app as fresh_app
    fresh_client = TestClient(fresh_app)
    r = fresh_client.get("/convert?from_c=USD&to_c=INR&amount=1")
    if original:
        os.environ["EXCHANGE_API_KEY"] = original
    assert r.status_code == 500


def test_history_returns_list():
    r = client.get("/history")
    assert r.status_code == 200
    assert isinstance(r.json(), list)