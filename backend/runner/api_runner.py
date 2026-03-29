# backend/runner/api_runner.py
import httpx

def run_api_step(step: dict, base_url: str) -> dict:
    """
    Chạy một APIAction step. Trả về {"status": "pass"|"fail"|"error", "error": str|None, "response": dict|None}
    assert_body: {key: value} — nếu value là None, chỉ kiểm tra key tồn tại
    """
    try:
        resp = httpx.request(
            method=step["method"],
            url=base_url.rstrip("/") + step["endpoint"],
            headers=step.get("headers", {}),
            json=step.get("body") or None,
            timeout=15,
        )
    except Exception as e:
        return {"status": "error", "error": str(e), "response": None}

    if resp.status_code != step.get("assert_status", 200):
        return {
            "status": "fail",
            "error": f"Expected status {step.get('assert_status')}, got {resp.status_code}",
            "response": {"status_code": resp.status_code},
        }

    try:
        body = resp.json()
    except Exception:
        body = {}

    assert_body = step.get("assert_body", {})
    for key, expected in assert_body.items():
        if key not in body:
            return {"status": "fail", "error": f"Missing field '{key}' in response body", "response": body}
        if expected is not None and body[key] != expected:
            return {"status": "fail", "error": f"Field '{key}': expected {expected!r}, got {body[key]!r}", "response": body}

    return {"status": "pass", "error": None, "response": body}
