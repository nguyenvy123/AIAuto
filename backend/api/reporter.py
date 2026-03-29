# backend/api/reporter.py
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session
from backend.shared.models import TestResult, TestCase, JiraTicket, get_db
from backend.shared.utils import new_id, utcnow
from backend.reporter.jira_client import create_jira_ticket, upload_attachment
from backend.shared.config import settings

router = APIRouter()

class SubmitTicketRequest(BaseModel):
    result_id: str
    summary: Optional[str] = None
    description: Optional[str] = None

@router.get("/results")
async def list_all_results(request: Request):
    db: Session = next(get_db(request.app.state.engine))
    results = db.query(TestResult).order_by(TestResult.created_at.desc()).all()
    return [{"id": r.id, "run_id": r.run_id, "test_case_id": r.test_case_id,
             "status": r.status, "screenshot_path": r.screenshot_path,
             "actual_result": r.actual_result, "failed_step_index": r.failed_step_index,
             "created_at": r.created_at} for r in results]

@router.post("/jira/submit")
async def submit_to_jira(body: SubmitTicketRequest, request: Request):
    db: Session = next(get_db(request.app.state.engine))
    result = db.query(TestResult).filter(TestResult.id == body.result_id).first()
    if not result:
        raise HTTPException(404, "Result not found")

    existing = db.query(JiraTicket).filter(
        JiraTicket.result_id == body.result_id,
        JiraTicket.status == "submitted"
    ).first()
    if existing:
        raise HTTPException(409, f"Ticket already submitted: {existing.jira_key}")

    tc = db.query(TestCase).filter(TestCase.id == result.test_case_id).first()
    summary = body.summary or f"[AUTO] {tc.title if tc else result.test_case_id}"
    description = body.description or (
        f"Test Case: {result.test_case_id}\n"
        f"Status: {result.status}\n"
        f"Actual: {result.actual_result or 'N/A'}\n"
        f"Failed step index: {result.failed_step_index}"
    )

    jira_settings = {
        "url": settings.jira_url,
        "user_email": settings.jira_user_email,
        "api_token": settings.jira_api_token,
        "project_key": settings.jira_project_key,
    }

    ticket = JiraTicket(id=new_id(), result_id=body.result_id, status="queued", created_at=utcnow())
    db.add(ticket)
    db.commit()

    try:
        jira_result = create_jira_ticket(summary, description, tc.priority if tc else "medium", jira_settings)
        ticket.jira_key = jira_result["jira_key"]
        ticket.url = jira_result["url"]
        ticket.status = "submitted"

        if result.screenshot_path:
            import os
            screenshot_abs = os.path.join(settings.data_dir, "results", os.path.basename(result.screenshot_path))
            if os.path.exists(screenshot_abs):
                upload_attachment(jira_result["jira_key"], screenshot_abs, jira_settings)
    except RuntimeError as e:
        ticket.status = "failed"
        db.commit()
        raise HTTPException(502, str(e))

    db.commit()
    return {"jira_key": ticket.jira_key, "url": ticket.url}
