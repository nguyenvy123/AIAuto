# backend/api/upload.py
import os, shutil, json
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Request
from sqlalchemy.orm import Session
from backend.shared.models import Document, get_db
from backend.shared.utils import new_id, utcnow
from backend.parser.docx_parser import parse_docx
from backend.parser.xlsx_parser import parse_xlsx
from backend.parser.json_parser import parse_json
from backend.shared.config import settings

router = APIRouter()

ALLOWED_EXTENSIONS = {".docx", ".xlsx", ".json"}
PARSERS = {".docx": parse_docx, ".xlsx": parse_xlsx, ".json": parse_json}

@router.post("/upload")
async def upload_file(request: Request, file: UploadFile = File(...), doc_type: str = Form(...)):
    import logging
    logging.warning(f"[upload] filename={file.filename!r} doc_type={doc_type!r} content_type={file.content_type!r}")
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Unsupported file type: {ext!r}. Allowed: {', '.join(ALLOWED_EXTENSIONS)}")
    if doc_type not in ("gdd", "test_plan", "test_spec", "config"):
        raise HTTPException(400, f"Invalid doc_type: {doc_type!r}")

    save_path = os.path.join(settings.data_dir, "input", f"{new_id()}{ext}")
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    try:
        parsed = PARSERS[ext](save_path, doc_type)
    except ValueError as e:
        os.unlink(save_path)
        raise HTTPException(422, str(e))

    db: Session = next(get_db(request.app.state.engine))
    doc = Document(
        id=parsed["id"],
        filename=file.filename,
        type=doc_type,
        parsed_json=json.dumps(parsed, ensure_ascii=False),
        created_at=utcnow(),
    )
    db.add(doc)
    db.commit()
    return {"id": doc.id, "filename": doc.filename, "type": doc.type, "sections": len(parsed["sections"])}

@router.get("/documents")
async def list_documents(request: Request):
    db: Session = next(get_db(request.app.state.engine))
    docs = db.query(Document).order_by(Document.created_at.desc()).all()
    return [{"id": d.id, "filename": d.filename, "type": d.type, "created_at": d.created_at} for d in docs]
