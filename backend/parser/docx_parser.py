# backend/parser/docx_parser.py
from docx import Document as DocxDocument
from backend.shared.utils import new_id
import os

def parse_docx(file_path: str, doc_type: str) -> dict:
    if not os.path.exists(file_path):
        raise ValueError(f"Cannot read file: {file_path}")
    try:
        doc = DocxDocument(file_path)
    except Exception as e:
        raise ValueError(f"Cannot read DOCX: {e}")

    sections = []
    current_title = "General"
    current_lines = []

    for para in doc.paragraphs:
        if para.style.name.startswith("Heading"):
            if current_lines:
                sections.append({"title": current_title, "content": "\n".join(current_lines).strip()})
                current_lines = []
            current_title = para.text.strip() or current_title
        else:
            if para.text.strip():
                current_lines.append(para.text.strip())

    if current_lines:
        sections.append({"title": current_title, "content": "\n".join(current_lines).strip()})

    if not sections:
        sections = [{"title": "Document", "content": "\n".join(
            p.text.strip() for p in doc.paragraphs if p.text.strip()
        )}]

    return {
        "id": new_id(),
        "source": os.path.basename(file_path),
        "type": doc_type,
        "sections": sections,
    }
