# backend/parser/json_parser.py
import json, os
from backend.shared.utils import new_id

def parse_json(file_path: str, doc_type: str) -> dict:
    if not os.path.exists(file_path):
        raise ValueError(f"Cannot read file: {file_path}")
    try:
        with open(file_path, encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON: {e}")

    if isinstance(data, list):
        sections = [{"title": f"Item {i}", "content": json.dumps(item, ensure_ascii=False)} for i, item in enumerate(data)]
    elif isinstance(data, dict):
        sections = [{"title": k, "content": json.dumps(v, ensure_ascii=False)} for k, v in data.items()]
    else:
        sections = [{"title": "data", "content": str(data)}]

    return {
        "id": new_id(),
        "source": os.path.basename(file_path),
        "type": doc_type,
        "sections": sections,
    }
