# tests/test_jira_client.py
import pytest
from unittest.mock import patch, MagicMock

JIRA_SETTINGS = {
    "url": "https://test.atlassian.net",
    "user_email": "test@test.com",
    "api_token": "token123",
    "project_key": "PROJ",
}

def _mock_post(status_code=201, json_data=None):
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = json_data or {"key": "PROJ-1", "self": "https://test.atlassian.net/rest/api/3/issue/1"}
    resp.raise_for_status = MagicMock()
    return resp

def test_create_ticket_returns_key_and_url():
    from backend.reporter.jira_client import create_jira_ticket
    with patch("backend.reporter.jira_client.httpx.post") as mock_post:
        mock_post.return_value = _mock_post(201, {"key": "PROJ-42", "self": "https://test.atlassian.net/rest/api/3/issue/42"})
        result = create_jira_ticket(
            summary="[AUTO] Login fail",
            description="Steps: ...",
            priority="high",
            settings=JIRA_SETTINGS,
        )
    assert result["jira_key"] == "PROJ-42"
    assert "PROJ-42" in result["url"]

def test_create_ticket_maps_priority():
    from backend.reporter.jira_client import _map_priority
    assert _map_priority("high") == "High"
    assert _map_priority("medium") == "Medium"
    assert _map_priority("low") == "Low"
    assert _map_priority("unknown") == "Medium"

def test_create_ticket_raises_on_api_error():
    from backend.reporter.jira_client import create_jira_ticket
    with patch("backend.reporter.jira_client.httpx.post") as mock_post:
        mock_post.side_effect = Exception("Connection refused")
        with pytest.raises(RuntimeError, match="Jira API error"):
            create_jira_ticket("title", "desc", "high", JIRA_SETTINGS)

def test_create_ticket_raises_with_status_on_http_error():
    from backend.reporter.jira_client import create_jira_ticket
    import httpx
    with patch("backend.reporter.jira_client.httpx.post") as mock_post:
        bad_resp = MagicMock()
        bad_resp.status_code = 401
        bad_resp.raise_for_status.side_effect = httpx.HTTPStatusError(
            "401", request=MagicMock(), response=bad_resp)
        mock_post.return_value = bad_resp
        with pytest.raises(RuntimeError, match="401"):
            create_jira_ticket("title", "desc", "high", JIRA_SETTINGS)

def test_upload_attachment_returns_false_on_403():
    from backend.reporter.jira_client import upload_attachment
    with patch("builtins.open", MagicMock()), \
         patch("backend.reporter.jira_client.httpx.post") as mock_post:
        mock_post.return_value = MagicMock(status_code=403)
        result = upload_attachment("PROJ-1", "fake.png", JIRA_SETTINGS)
    assert result is False

def test_upload_attachment_returns_true_on_success():
    from backend.reporter.jira_client import upload_attachment
    with patch("builtins.open", MagicMock()), \
         patch("backend.reporter.jira_client.httpx.post") as mock_post:
        good_resp = MagicMock()
        good_resp.status_code = 200
        good_resp.raise_for_status = MagicMock()
        mock_post.return_value = good_resp
        result = upload_attachment("PROJ-1", "fake.png", JIRA_SETTINGS)
    assert result is True
