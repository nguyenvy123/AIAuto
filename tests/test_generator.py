import json, pytest
from unittest.mock import patch, MagicMock

SAMPLE_DOC = {
    "id": "doc-1",
    "source": "gdd.docx",
    "type": "gdd",
    "sections": [
        {"title": "Login Flow", "content": "User login bằng username và password."}
    ]
}

MOCK_TC_OUTPUT = json.dumps([
    {
        "id": "TC-001",
        "title": "Login hợp lệ",
        "type": "ui",
        "priority": "high",
        "preconditions": ["App đã cài"],
        "steps": [{"action": "tap", "target": "btn_login"}],
        "expected": "Vào màn hình Home"
    }
])

def test_prompt_builder_creates_message():
    from backend.generator.prompt_builder import build_user_message
    msg = build_user_message(SAMPLE_DOC)
    assert "Login Flow" in msg
    assert "gdd" in msg

def test_claude_client_returns_test_cases():
    from backend.generator.claude_client import generate_test_cases
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text=MOCK_TC_OUTPUT)]

    with patch("backend.generator.claude_client.anthropic.Anthropic") as mock_anthropic:
        mock_client = MagicMock()
        mock_anthropic.return_value = mock_client
        mock_client.messages.create.return_value = mock_response

        result = generate_test_cases(SAMPLE_DOC, api_key="fake")
        assert len(result) == 1
        assert result[0]["id"] == "TC-001"
        assert result[0]["type"] == "ui"

def test_claude_client_retries_on_invalid_json():
    from backend.generator.claude_client import generate_test_cases
    bad_response = MagicMock()
    bad_response.content = [MagicMock(text="not json")]
    good_response = MagicMock()
    good_response.content = [MagicMock(text=MOCK_TC_OUTPUT)]

    with patch("backend.generator.claude_client.anthropic.Anthropic") as mock_anthropic:
        mock_client = MagicMock()
        mock_anthropic.return_value = mock_client
        mock_client.messages.create.side_effect = [bad_response, good_response]

        result = generate_test_cases(SAMPLE_DOC, api_key="fake", max_retries=2)
        assert len(result) == 1
        assert mock_client.messages.create.call_count == 2  # xác nhận retry thực sự xảy ra
