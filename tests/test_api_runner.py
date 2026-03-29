# tests/test_api_runner.py
import pytest
from unittest.mock import patch, MagicMock

API_STEP_OK = {
    "method": "POST",
    "endpoint": "/api/login",
    "headers": {"Content-Type": "application/json"},
    "body": {"user": "test"},
    "assert_status": 200,
    "assert_body": {"token": None, "user_id": "123"}
}

def _mock_response(status=200, json_data=None):
    mock = MagicMock()
    mock.status_code = status
    mock.json.return_value = json_data or {}
    return mock

def test_api_runner_pass():
    from backend.runner.api_runner import run_api_step
    with patch("backend.runner.api_runner.httpx.request") as mock_req:
        mock_req.return_value = _mock_response(200, {"token": "abc", "user_id": "123"})
        result = run_api_step(API_STEP_OK, base_url="http://localhost:3000")
    assert result["status"] == "pass"

def test_api_runner_fail_wrong_status():
    from backend.runner.api_runner import run_api_step
    with patch("backend.runner.api_runner.httpx.request") as mock_req:
        mock_req.return_value = _mock_response(401)
        result = run_api_step(API_STEP_OK, base_url="http://localhost:3000")
    assert result["status"] == "fail"
    assert "status" in result["error"]

def test_api_runner_fail_missing_body_field():
    from backend.runner.api_runner import run_api_step
    with patch("backend.runner.api_runner.httpx.request") as mock_req:
        mock_req.return_value = _mock_response(200, {"token": "abc"})  # user_id missing
        result = run_api_step(API_STEP_OK, base_url="http://localhost:3000")
    assert result["status"] == "fail"

def test_api_runner_error_on_exception():
    from backend.runner.api_runner import run_api_step
    with patch("backend.runner.api_runner.httpx.request", side_effect=Exception("Connection refused")):
        result = run_api_step(API_STEP_OK, base_url="http://localhost:3000")
    assert result["status"] == "error"
