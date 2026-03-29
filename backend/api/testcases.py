# backend/api/testcases.py
import json
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session
from backend.shared.models import TestCase, get_db
from backend.shared.utils import utcnow

router = APIRouter()

class TestCaseUpdate(BaseModel):
    status: Optional[str] = None
    title: Optional[str] = None
    steps_json: Optional[str] = None
    expected: Optional[str] = None
    reviewed_by: Optional[str] = "qa"

@router.get("/testcases")
async def list_test_cases(request: Request, status: Optional[str] = None):
    db: Session = next(get_db(request.app.state.engine))
    q = db.query(TestCase)
    if status:
        q = q.filter(TestCase.status == status)
    tcs = q.order_by(TestCase.created_at).all()
    return [_tc_to_dict(tc) for tc in tcs]

@router.patch("/testcases/{tc_id}")
async def update_test_case(tc_id: str, body: TestCaseUpdate, request: Request):
    db: Session = next(get_db(request.app.state.engine))
    tc = db.query(TestCase).filter(TestCase.id == tc_id).first()
    if not tc:
        raise HTTPException(404, "TestCase not found")

    if body.status:
        if body.status not in ("pending_review", "approved", "rejected"):
            raise HTTPException(400, "Invalid status")
        tc.status = body.status
        tc.reviewed_by = body.reviewed_by or "qa"
        tc.reviewed_at = utcnow()
    if body.title:
        tc.title = body.title
        tc.is_edited_by_qa = True
    if body.steps_json:
        tc.steps_json = body.steps_json
        tc.is_edited_by_qa = True
    if body.expected:
        tc.expected = body.expected
        tc.is_edited_by_qa = True
    db.commit()
    return _tc_to_dict(tc)

def _tc_to_dict(tc: TestCase) -> dict:
    return {
        "id": tc.id, "document_id": tc.document_id, "title": tc.title,
        "type": tc.type, "priority": tc.priority,
        "preconditions": json.loads(tc.preconditions_json or "[]"),
        "steps": json.loads(tc.steps_json or "[]"),
        "expected": tc.expected, "status": tc.status,
        "reviewed_by": tc.reviewed_by, "reviewed_at": tc.reviewed_at,
        "is_edited_by_qa": tc.is_edited_by_qa, "created_at": tc.created_at,
    }
