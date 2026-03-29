# tests/test_parser.py
import json, pytest
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"

def test_docx_parser_returns_sections():
    from backend.parser.docx_parser import parse_docx
    result = parse_docx(str(FIXTURES / "sample.docx"), doc_type="gdd")
    assert result["type"] == "gdd"
    assert len(result["sections"]) >= 1
    assert "title" in result["sections"][0]
    assert "content" in result["sections"][0]

def test_xlsx_parser_returns_sections():
    from backend.parser.xlsx_parser import parse_xlsx
    result = parse_xlsx(str(FIXTURES / "sample.xlsx"), doc_type="config")
    assert result["type"] == "config"
    assert len(result["sections"]) >= 1

def test_json_parser_returns_sections():
    from backend.parser.json_parser import parse_json
    result = parse_json(str(FIXTURES / "sample.json"), doc_type="test_spec")
    assert result["type"] == "test_spec"
    assert len(result["sections"]) >= 1

def test_docx_parser_invalid_file_raises():
    from backend.parser.docx_parser import parse_docx
    with pytest.raises(ValueError, match="Cannot read"):
        parse_docx("nonexistent.docx", doc_type="gdd")
