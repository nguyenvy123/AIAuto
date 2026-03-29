# backend/parser/xlsx_parser.py
import openpyxl, os
from backend.shared.utils import new_id

def parse_xlsx(file_path: str, doc_type: str) -> dict:
    if not os.path.exists(file_path):
        raise ValueError(f"Cannot read file: {file_path}")
    try:
        wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
    except Exception as e:
        raise ValueError(f"Cannot read XLSX: {e}")

    sections = []
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            continue
        headers = [str(h) if h is not None else f"col_{i}" for i, h in enumerate(rows[0])]
        data_rows = []
        for row in rows[1:]:
            if any(cell is not None for cell in row):
                data_rows.append(dict(zip(headers, row)))
        sections.append({
            "title": sheet_name,
            "content": str(data_rows),
        })

    if not sections:
        sections = [{"title": "Empty", "content": "No data found"}]

    return {
        "id": new_id(),
        "source": os.path.basename(file_path),
        "type": doc_type,
        "sections": sections,
    }
