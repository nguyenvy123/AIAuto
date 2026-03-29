# backend/reporter/jira_client.py
import httpx
from base64 import b64encode

def _auth_header(email: str, token: str) -> str:
    return "Basic " + b64encode(f"{email}:{token}".encode()).decode()

def _map_priority(priority: str) -> str:
    return {"high": "High", "medium": "Medium", "low": "Low"}.get(priority, "Medium")

def create_jira_ticket(summary: str, description: str, priority: str, settings: dict) -> dict:
    url = settings["url"].rstrip("/") + "/rest/api/3/issue"
    headers = {
        "Authorization": _auth_header(settings["user_email"], settings["api_token"]),
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    payload = {
        "fields": {
            "project": {"key": settings["project_key"]},
            "summary": summary,
            "description": {
                "type": "doc", "version": 1,
                "content": [{"type": "paragraph", "content": [{"type": "text", "text": description}]}]
            },
            "issuetype": {"name": "Bug"},
            "priority": {"name": _map_priority(priority)},
            "labels": ["auto-generated", "aiauto"],
        }
    }
    try:
        resp = httpx.post(url, json=payload, headers=headers, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        jira_key = data["key"]
        browse_url = f"{settings['url'].rstrip('/')}/browse/{jira_key}"
        return {"jira_key": jira_key, "url": browse_url}
    except httpx.HTTPStatusError as e:
        raise RuntimeError(f"Jira API error: HTTP {e.response.status_code} — {e}")
    except Exception as e:
        raise RuntimeError(f"Jira API error: {e}")

def upload_attachment(jira_key: str, file_path: str, settings: dict) -> bool:
    """Upload screenshot. Returns False nếu permission denied, không raise."""
    url = settings["url"].rstrip("/") + f"/rest/api/3/issue/{jira_key}/attachments"
    headers = {
        "Authorization": _auth_header(settings["user_email"], settings["api_token"]),
        "X-Atlassian-Token": "no-check",
    }
    try:
        with open(file_path, "rb") as f:
            resp = httpx.post(url, headers=headers, files={"file": f}, timeout=30)
        if resp.status_code == 403:
            return False
        resp.raise_for_status()
        return True
    except Exception:
        return False
