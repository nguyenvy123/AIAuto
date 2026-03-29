# tests/test_appium_runner.py
import pytest
from unittest.mock import patch, MagicMock

UI_STEPS = [
    {"action": "assert_visible", "target": "screen_login"},
    {"action": "input", "target": "input_username", "value": "testuser"},
    {"action": "tap", "target": "btn_login"},
    {"action": "assert_visible", "target": "screen_home"},
]

def _mock_driver(find_returns=None, find_raises=None):
    driver = MagicMock()
    if find_raises:
        driver.find_element.side_effect = find_raises
    else:
        el = MagicMock()
        el.is_displayed.return_value = True
        el.text = "some text"
        driver.find_element.return_value = el
    return driver

def test_run_ui_steps_all_pass():
    from backend.runner.appium_runner import run_ui_steps
    driver = _mock_driver()
    result = run_ui_steps(UI_STEPS, driver)
    assert result["status"] == "pass"
    assert result["failed_step_index"] is None

def test_run_ui_steps_element_not_found():
    from backend.runner.appium_runner import run_ui_steps
    from selenium.common.exceptions import NoSuchElementException
    driver = _mock_driver(find_raises=NoSuchElementException("not found"))
    result = run_ui_steps(UI_STEPS, driver)
    assert result["status"] == "fail"
    assert result["failed_step_index"] == 0
    assert "not found" in result["error"].lower() or "screen_login" in result["error"]

def test_run_ui_steps_assert_text_pass():
    from backend.runner.appium_runner import run_ui_steps
    driver = _mock_driver()
    driver.find_element.return_value.text = "Welcome"
    steps = [{"action": "assert_text", "target": "lbl_welcome", "value": "Welcome"}]
    result = run_ui_steps(steps, driver)
    assert result["status"] == "pass"

def test_run_ui_steps_assert_text_fail():
    from backend.runner.appium_runner import run_ui_steps
    driver = _mock_driver()
    driver.find_element.return_value.text = "Error"
    steps = [{"action": "assert_text", "target": "lbl_welcome", "value": "Welcome"}]
    result = run_ui_steps(steps, driver)
    assert result["status"] == "fail"

def test_check_appium_connection_ok():
    from backend.runner.appium_runner import check_appium_connection
    with patch("backend.runner.appium_runner.httpx.get") as mock_get:
        mock_get.return_value = MagicMock(status_code=200)
        assert check_appium_connection("http://localhost:4723") is True

def test_check_appium_connection_fail():
    from backend.runner.appium_runner import check_appium_connection
    with patch("backend.runner.appium_runner.httpx.get", side_effect=Exception("refused")):
        assert check_appium_connection("http://localhost:4723") is False
