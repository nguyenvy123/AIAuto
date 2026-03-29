# tests/test_api_routes.py
import pytest, json, importlib, os
from fastapi.testclient import TestClient

@pytest.fixture
def client(tmp_path, monkeypatch):
    # Dùng monkeypatch để set env vars TRƯỚC khi import backend modules
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake")
    monkeypatch.setenv("JIRA_URL", "https://fake.atlassian.net")
    monkeypatch.setenv("JIRA_USER_EMAIL", "a@b.com")
    monkeypatch.setenv("JIRA_API_TOKEN", "token")
    monkeypatch.setenv("JIRA_PROJECT_KEY", "TEST")

    # Reload settings và main để pick up env vars mới
    import backend.shared.config as cfg_mod
    importlib.reload(cfg_mod)
    import backend.main as main_mod
    importlib.reload(main_mod)
    return TestClient(main_mod.app)

def test_list_documents_empty(client):
    resp = client.get("/api/documents")
    assert resp.status_code == 200
    assert resp.json() == []

def test_upload_invalid_extension(client):
    resp = client.post("/api/upload", data={"doc_type": "gdd"},
                       files={"file": ("test.pdf", b"content", "application/pdf")})
    assert resp.status_code == 400

def test_upload_valid_json(client):
    content = json.dumps({"feature": "Login"}).encode()
    resp = client.post("/api/upload", data={"doc_type": "gdd"},
                       files={"file": ("test.json", content, "application/json")})
    assert resp.status_code == 200
    assert "id" in resp.json()

def test_list_testcases_empty(client):
    resp = client.get("/api/testcases")
    assert resp.status_code == 200
    assert resp.json() == []

def test_patch_testcase_approve(client):
    from backend.shared.models import TestCase, get_db
    import backend.main as main_mod
    db = next(get_db(main_mod.app.state.engine))
    tc = TestCase(id="TC-TEST", document_id="d1", title="Test", type="ui",
                  priority="high", steps_json="[]", expected="ok")
    db.add(tc)
    db.commit()

    resp = client.patch("/api/testcases/TC-TEST", json={"status": "approved"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "approved"
