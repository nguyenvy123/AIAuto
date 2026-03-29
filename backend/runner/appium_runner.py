# backend/runner/appium_runner.py
import time, httpx
from selenium.common.exceptions import NoSuchElementException, WebDriverException
from appium.webdriver.common.appiumby import AppiumBy

def check_appium_connection(appium_url: str) -> bool:
    try:
        resp = httpx.get(f"{appium_url}/status", timeout=3)
        return resp.status_code == 200
    except Exception:
        return False

def _find(driver, target: str):
    return driver.find_element(AppiumBy.ACCESSIBILITY_ID, target)

def run_ui_steps(steps: list[dict], driver) -> dict:
    """
    Chạy list UIAction steps với Appium driver.
    Trả về {"status": "pass"|"fail"|"error", "failed_step_index": int|None, "error": str|None}
    """
    for i, step in enumerate(steps):
        action = step["action"]
        target = step.get("target", "")
        value = step.get("value", "")
        try:
            if action == "tap":
                _find(driver, target).click()
            elif action == "input":
                el = _find(driver, target)
                el.clear()
                el.send_keys(value)
            elif action == "assert_visible":
                el = _find(driver, target)
                if not el.is_displayed():
                    return {"status": "fail", "failed_step_index": i,
                            "error": f"Element '{target}' exists but not visible"}
            elif action == "assert_text":
                el = _find(driver, target)
                actual = el.text
                if actual != value:
                    return {"status": "fail", "failed_step_index": i,
                            "error": f"Element '{target}' text: expected '{value}', got '{actual}'"}
            elif action == "swipe":
                _swipe(driver, value)
            elif action == "wait":
                time.sleep(float(value) if value else 1)
        except NoSuchElementException:
            return {"status": "fail", "failed_step_index": i,
                    "error": f"Element '{target}' not found (accessibility label missing?)"}
        except WebDriverException as e:
            return {"status": "error", "failed_step_index": i, "error": str(e)}
        except Exception as e:
            return {"status": "error", "failed_step_index": i, "error": str(e)}

    return {"status": "pass", "failed_step_index": None, "error": None}

def _swipe(driver, direction: str):
    size = driver.get_window_size()
    w, h = size["width"], size["height"]
    swipes = {
        "up":    (w // 2, h * 3 // 4, w // 2, h // 4),
        "down":  (w // 2, h // 4, w // 2, h * 3 // 4),
        "left":  (w * 3 // 4, h // 2, w // 4, h // 2),
        "right": (w // 4, h // 2, w * 3 // 4, h // 2),
    }
    coords = swipes.get(direction, swipes["up"])
    driver.swipe(*coords, duration=500)
