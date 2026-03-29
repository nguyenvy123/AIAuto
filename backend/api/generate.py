# backend/api/generate.py
import json
from fastapi import APIRouter, HTTPException, Request
from sqlalchemy.orm import Session
from backend.shared.models import Document, TestCase, get_db
from backend.shared.utils import new_id, utcnow
from backend.generator.claude_client import generate_test_cases
from backend.shared.config import settings

router = APIRouter()

@router.post("/generate/{doc_id}")
async def generate_for_document(doc_id: str, request: Request):
    db: Session = next(get_db(request.app.state.engine))
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(404, "Document not found")

    parsed_doc = json.loads(doc.parsed_json)
    try:
        test_cases_raw = generate_test_cases(parsed_doc, api_key=settings.anthropic_api_key)
    except RuntimeError as e:
        raise HTTPException(502, str(e))

    created = []
    for i, tc in enumerate(test_cases_raw):
        tc_id = tc.get("id") or f"TC-{new_id()[:6]}"
        existing = db.query(TestCase).filter(TestCase.id == tc_id).first()
        if existing:
            tc_id = f"{tc_id}-{new_id()[:4]}"
        test_case = TestCase(
            id=tc_id,
            document_id=doc_id,
            title=tc.get("title", ""),
            type=tc.get("type", "ui"),
            priority=tc.get("priority", "medium"),
            preconditions_json=json.dumps(tc.get("preconditions", []), ensure_ascii=False),
            steps_json=json.dumps(tc.get("steps", []), ensure_ascii=False),
            expected=tc.get("expected", ""),
            status="pending_review",
            created_at=utcnow(),
        )
        db.add(test_case)
        created.append(tc_id)
    db.commit()
    return {"generated": len(created), "ids": created}
