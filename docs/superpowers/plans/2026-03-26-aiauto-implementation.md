# AIAuto Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Xây dựng hệ thống web app cho phép AI đọc tài liệu game (DOCX/XLSX/JSON), tự động sinh test case, QA review rồi chạy test trên emulator Android/iOS và báo bug lên Jira.

**Architecture:** Monolithic pipeline — FastAPI backend + React/Vite frontend + SQLite. Pipeline tuần tự: Upload → Parse → Generate (Claude API) → QA Review → Run (Appium + httpx) → Report (Jira). QA luôn approve trước khi test chạy.

**Tech Stack:** Python 3.11+, FastAPI, SQLAlchemy, SQLite, Appium, httpx, Anthropic SDK (`claude-sonnet-4-6`), React 18, Vite, Tailwind CSS, shadcn/ui, Zustand, TanStack Query, Jira REST API v3.

---

## File Map

```
E:/AIAuto/
├── backend/
│   ├── shared/
│   │   ├── config.py          # pydantic-settings, đọc .env
│   │   ├── models.py          # SQLAlchemy models + DB init
│   │   └── utils.py           # uuid gen, timestamp helpers
│   ├── parser/
│   │   ├── docx_parser.py     # python-docx → ParsedDocument
│   │   ├── xlsx_parser.py     # openpyxl → ParsedDocument
│   │   └── json_parser.py     # json.load → ParsedDocument
│   ├── generator/
│   │   ├── prompts/
│   │   │   └── system_prompt.txt  # Prompt template cho Claude
│   │   ├── prompt_builder.py  # Build user message từ ParsedDocument
│   │   └── claude_client.py   # Gọi Claude API, retry, parse output
│   ├── runner/
│   │   ├── api_runner.py      # httpx runner cho APIAction steps
│   │   └── appium_runner.py   # Appium runner cho UIAction steps
│   ├── reporter/
│   │   └── jira_client.py     # Jira REST API v3 client
│   ├── api/
│   │   ├── upload.py          # POST /upload, GET /documents
│   │   ├── generate.py        # POST /generate/{doc_id}
│   │   ├── testcases.py       # GET/PATCH /testcases
│   │   ├── runner.py          # POST /runs, WS /ws/run/{run_id}
│   │   └── reporter.py        # GET /results, POST /jira/submit
│   └── main.py                # FastAPI app, mount routers, CORS
├── tests/
│   ├── fixtures/
│   │   ├── sample.docx        # File test DOCX mẫu
│   │   ├── sample.xlsx        # File test XLSX mẫu
│   │   └── sample.json        # File test JSON mẫu
│   ├── conftest.py            # pytest-asyncio config
│   ├── test_parser.py
│   ├── test_generator.py
│   ├── test_api_runner.py
│   ├── test_appium_runner.py
│   ├── test_jira_client.py
│   └── test_api_routes.py
├── frontend/
│   ├── src/
│   │   ├── lib/
│   │   │   ├── api.ts         # axios instance, TanStack Query hooks
│   │   │   └── ws.ts          # WebSocket wrapper
│   │   ├── store/
│   │   │   └── index.ts       # Zustand store
│   │   ├── components/
│   │   │   ├── Layout.tsx     # Sidebar + main content wrapper
│   │   │   └── Sidebar.tsx    # Nav links
│   │   ├── pages/
│   │   │   ├── Upload.tsx
│   │   │   ├── TestCases.tsx
│   │   │   ├── Run.tsx
│   │   │   ├── Results.tsx
│   │   │   ├── Report.tsx
│   │   │   └── Settings.tsx
│   │   ├── App.tsx            # Router setup
│   │   └── main.tsx
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts
│   └── tailwind.config.ts
├── data/
│   ├── input/
│   └── results/
├── .env.example
└── requirements.txt
```

---

## Task 1: Project Setup

**Files:**
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `data/input/.gitkeep`
- Create: `data/results/.gitkeep`

- [ ] **Step 1: Tạo requirements.txt**

```
fastapi==0.115.0
uvicorn[standard]==0.30.0
sqlalchemy==2.0.35
python-multipart==0.0.12
python-docx==1.1.2
openpyxl==3.1.5
anthropic==0.40.0
httpx==0.27.2
appium-python-client==4.3.0
pydantic-settings==2.5.2
pytest==8.3.3
pytest-asyncio==0.24.0
httpx[asyncio]
```

Run: `pip install -r requirements.txt`

- [ ] **Step 2: Tạo .env.example**

```env
# Claude API
ANTHROPIC_API_KEY=your_key_here

# Jira
JIRA_URL=https://yourcompany.atlassian.net
JIRA_USER_EMAIL=you@company.com
JIRA_API_TOKEN=your_jira_token
JIRA_PROJECT_KEY=PROJ

# App
APP_HOST=localhost
APP_PORT=8000
DATA_DIR=./data
```

- [ ] **Step 3: Tạo thư mục data**

```bash
mkdir -p data/input data/results
touch data/input/.gitkeep data/results/.gitkeep
```

- [ ] **Step 4: Tạo thư mục backend và tests**

```bash
mkdir -p backend/shared backend/parser backend/generator/prompts \
         backend/runner backend/reporter backend/api \
         tests/fixtures
touch backend/__init__.py backend/shared/__init__.py \
      backend/parser/__init__.py backend/generator/__init__.py \
      backend/runner/__init__.py backend/reporter/__init__.py \
      backend/api/__init__.py
```

- [ ] **Step 5: Tạo conftest.py**

```python
# tests/conftest.py
import pytest

# Cấu hình pytest-asyncio cho toàn bộ test suite
def pytest_configure(config):
    config.addinivalue_line("markers", "asyncio: mark test as async")
```

Tạo thêm `pytest.ini` ở thư mục gốc:
```ini
[pytest]
asyncio_mode = auto
testpaths = tests
```

- [ ] **Step 5: Commit**

```bash
git init
git add .
git commit -m "chore: initial project scaffold"
```

---

## Task 2: Config & Shared Models

**Files:**
- Create: `backend/shared/config.py`
- Create: `backend/shared/models.py`
- Create: `backend/shared/utils.py`
- Test: `tests/test_models.py`

- [ ] **Step 1: Viết test cho models**

```python
# tests/test_models.py
from backend.shared.models import init_db, get_db, Document, TestCase, TestRun, TestResult, JiraTicket
import tempfile, os

def test_init_db_creates_tables():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    try:
        engine = init_db(f"sqlite:///{db_path}")
        db = next(get_db(engine))
        doc = Document(id="d1", filename="test.docx", type="gdd", parsed_json="{}", )
        db.add(doc)
        db.commit()
        assert db.query(Document).count() == 1
    finally:
        os.unlink(db_path)
```

- [ ] **Step 2: Chạy test — xác nhận FAIL**

```bash
cd E:/AIAuto && python -m pytest tests/test_models.py -v
```
Expected: `ImportError` hoặc `ModuleNotFoundError`

- [ ] **Step 3: Tạo config.py**

```python
# backend/shared/config.py
from pydantic_settings import BaseSettings
from pathlib import Path

class Settings(BaseSettings):
    anthropic_api_key: str = ""
    jira_url: str = ""
    jira_user_email: str = ""
    jira_api_token: str = ""
    jira_project_key: str = ""
    app_host: str = "localhost"
    app_port: int = 8000
    data_dir: str = "./data"

    class Config:
        env_file = ".env"

settings = Settings()
```

- [ ] **Step 4: Tạo models.py**

```python
# backend/shared/models.py
from sqlalchemy import create_engine, Column, Text, Boolean, DateTime, Integer
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime, timezone

Base = declarative_base()

class Document(Base):
    __tablename__ = "documents"
    id = Column(Text, primary_key=True)
    filename = Column(Text, nullable=False)
    type = Column(Text, nullable=False)   # gdd|test_plan|test_spec|config
    parsed_json = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class TestCase(Base):
    __tablename__ = "test_cases"
    id = Column(Text, primary_key=True)   # TC-001
    document_id = Column(Text, nullable=False)
    title = Column(Text, nullable=False)
    type = Column(Text, nullable=False)   # ui|api
    priority = Column(Text, nullable=False)  # high|medium|low
    preconditions_json = Column(Text, default="[]")
    steps_json = Column(Text, nullable=False)
    expected = Column(Text, nullable=False)
    status = Column(Text, default="pending_review")  # pending_review|approved|rejected
    reviewed_by = Column(Text, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    is_edited_by_qa = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class TestRun(Base):
    __tablename__ = "test_runs"
    id = Column(Text, primary_key=True)
    started_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    finished_at = Column(DateTime, nullable=True)
    triggered_by = Column(Text, default="qa")
    config_json = Column(Text, nullable=True)  # JSON: test_case_ids, appium_url, api_base_url, etc.

class TestResult(Base):
    __tablename__ = "test_results"
    id = Column(Text, primary_key=True)
    run_id = Column(Text, nullable=False)
    test_case_id = Column(Text, nullable=False)
    status = Column(Text, nullable=False)  # pass|fail|error
    screenshot_path = Column(Text, nullable=True)
    actual_result = Column(Text, nullable=True)
    failed_step_index = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class JiraTicket(Base):
    __tablename__ = "jira_tickets"
    id = Column(Text, primary_key=True)
    result_id = Column(Text, nullable=False)
    jira_key = Column(Text, nullable=True)
    url = Column(Text, nullable=True)
    status = Column(Text, default="queued")  # queued|submitted|failed
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

def init_db(db_url: str):
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    return engine

def get_db(engine):
    Session = sessionmaker(bind=engine)
    db = Session()
    try:
        yield db
    finally:
        db.close()
```

- [ ] **Step 5: Tạo utils.py**

```python
# backend/shared/utils.py
import uuid
from datetime import datetime, timezone

def new_id() -> str:
    return str(uuid.uuid4())

def utcnow() -> datetime:
    return datetime.now(timezone.utc)
```

- [ ] **Step 6: Chạy test — xác nhận PASS**

```bash
python -m pytest tests/test_models.py -v
```
Expected: `PASSED`

- [ ] **Step 7: Commit**

```bash
git add backend/shared/ tests/test_models.py
git commit -m "feat: add shared config, SQLAlchemy models, utils"
```

---

## Task 3: Parser Module

**Files:**
- Create: `backend/parser/docx_parser.py`
- Create: `backend/parser/xlsx_parser.py`
- Create: `backend/parser/json_parser.py`
- Create: `tests/fixtures/` (sample files)
- Test: `tests/test_parser.py`

- [ ] **Step 1: Tạo fixture files**

Tạo `tests/fixtures/sample.json`:
```json
{
  "feature": "Login",
  "scenarios": [
    { "name": "Valid login", "steps": ["open app", "tap login"], "expected": "home screen" }
  ]
}
```

Tạo script tạo DOCX và XLSX mẫu:
```python
# tests/fixtures/create_fixtures.py
from docx import Document
import openpyxl

# DOCX
doc = Document()
doc.add_heading("Login Flow", level=1)
doc.add_paragraph("User có thể login bằng username và password.")
doc.add_heading("Battle System", level=1)
doc.add_paragraph("Hệ thống battle theo lượt.")
doc.save("tests/fixtures/sample.docx")

# XLSX
wb = openpyxl.Workbook()
ws = wb.active
ws.title = "TestCases"
ws.append(["id", "feature", "steps", "expected"])
ws.append(["TC-001", "Login", "open app; tap login", "home screen"])
wb.save("tests/fixtures/sample.xlsx")

print("Fixtures created.")
```

Run: `python tests/fixtures/create_fixtures.py`

- [ ] **Step 2: Viết tests**

```python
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
```

- [ ] **Step 3: Chạy test — xác nhận FAIL**

```bash
python -m pytest tests/test_parser.py -v
```

- [ ] **Step 4: Tạo docx_parser.py**

```python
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
```

- [ ] **Step 5: Tạo xlsx_parser.py**

```python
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
```

- [ ] **Step 6: Tạo json_parser.py**

```python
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
```

- [ ] **Step 7: Chạy test — xác nhận PASS**

```bash
python -m pytest tests/test_parser.py -v
```
Expected: 4 PASSED

- [ ] **Step 8: Commit**

```bash
git add backend/parser/ tests/test_parser.py tests/fixtures/
git commit -m "feat: add docx/xlsx/json parsers with tests"
```

---

## Task 4: Generator Module

**Files:**
- Create: `backend/generator/prompts/system_prompt.txt`
- Create: `backend/generator/prompt_builder.py`
- Create: `backend/generator/claude_client.py`
- Test: `tests/test_generator.py`

- [ ] **Step 1: Tạo system_prompt.txt**

```
Bạn là QA Engineer chuyên game mobile sử dụng engine Cocos (CocosCreator).
Game chạy trên Android/iOS. Nhiệm vụ của bạn là sinh test case từ tài liệu được cung cấp.

Với mỗi test case, hãy xuất ra JSON theo format sau:
- id: string (TC-XXX, đánh số tăng dần)
- title: string (tiếng Việt, mô tả ngắn gọn)
- type: "ui" hoặc "api"
- priority: "high" | "medium" | "low"
- preconditions: string[] (tiếng Việt)
- steps: object[] (xem schema bên dưới theo type)
- expected: string (tiếng Việt)

Nếu type = "ui", steps là mảng UIAction:
{ "action": "tap|swipe|input|assert_visible|assert_text|wait", "target": "accessibility_label_id", "value": "optional" }
Quy tắc bắt buộc cho "target":
- PHẢI là accessibility label string chính xác, dạng snake_case (ví dụ: "btn_login", "screen_home", "input_username")
- KHÔNG dùng mô tả tự nhiên như "nút đăng nhập" hay "màn hình chính"
- Với action "swipe": value là "up", "down", "left", hoặc "right"
- Với action "wait": value là số giây dạng string (ví dụ: "2")
- Với action "assert_text": value là text cần kiểm tra

Nếu type = "api", steps là mảng APIAction:
{ "method": "GET|POST|PUT|DELETE", "endpoint": "/path", "headers": {}, "body": {}, "assert_status": 200, "assert_body": {} }
Quy tắc cho "assert_body":
- Chỉ dùng equality check: { "field": "expected_value" }
- Để kiểm tra field tồn tại (không kiểm tra value): { "field": null }
- KHÔNG dùng MongoDB-style operators ($exists, $eq, v.v.)

Trả về một mảng JSON các test case. Không có text nào ngoài JSON.
```

- [ ] **Step 2: Viết test**

```python
# tests/test_generator.py
import json, pytest
from unittest.mock import patch, MagicMock

SAMPLE_DOC = {
    "id": "doc-1",
    "source": "gdd.docx",
    "type": "gdd",
    "sections": [
        {"title": "Login Flow", "content": "User login bằng username và password."}
    ]
}

MOCK_TC_OUTPUT = json.dumps([
    {
        "id": "TC-001",
        "title": "Login hợp lệ",
        "type": "ui",
        "priority": "high",
        "preconditions": ["App đã cài"],
        "steps": [{"action": "tap", "target": "btn_login"}],
        "expected": "Vào màn hình Home"
    }
])

def test_prompt_builder_creates_message():
    from backend.generator.prompt_builder import build_user_message
    msg = build_user_message(SAMPLE_DOC)
    assert "Login Flow" in msg
    assert "gdd" in msg

def test_claude_client_returns_test_cases():
    from backend.generator.claude_client import generate_test_cases
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text=MOCK_TC_OUTPUT)]

    with patch("backend.generator.claude_client.anthropic.Anthropic") as mock_anthropic:
        mock_client = MagicMock()
        mock_anthropic.return_value = mock_client
        mock_client.messages.create.return_value = mock_response

        result = generate_test_cases(SAMPLE_DOC, api_key="fake")
        assert len(result) == 1
        assert result[0]["id"] == "TC-001"
        assert result[0]["type"] == "ui"

def test_claude_client_retries_on_invalid_json():
    from backend.generator.claude_client import generate_test_cases
    bad_response = MagicMock()
    bad_response.content = [MagicMock(text="not json")]
    good_response = MagicMock()
    good_response.content = [MagicMock(text=MOCK_TC_OUTPUT)]

    with patch("backend.generator.claude_client.anthropic.Anthropic") as mock_anthropic:
        mock_client = MagicMock()
        mock_anthropic.return_value = mock_client
        mock_client.messages.create.side_effect = [bad_response, good_response]

        result = generate_test_cases(SAMPLE_DOC, api_key="fake", max_retries=2)
        assert len(result) == 1
        assert mock_client.messages.create.call_count == 2  # xác nhận retry thực sự xảy ra
```

- [ ] **Step 3: Chạy test — xác nhận FAIL**

```bash
python -m pytest tests/test_generator.py -v
```

- [ ] **Step 4: Tạo prompt_builder.py**

```python
# backend/generator/prompt_builder.py
import json

def build_user_message(parsed_doc: dict) -> str:
    lines = [
        f"Loại tài liệu: {parsed_doc['type']}",
        f"File: {parsed_doc['source']}",
        "",
        "Nội dung tài liệu:",
    ]
    for section in parsed_doc.get("sections", []):
        lines.append(f"\n## {section['title']}")
        lines.append(section["content"])
    return "\n".join(lines)
```

- [ ] **Step 5: Tạo claude_client.py**

```python
# backend/generator/claude_client.py
import json, time, anthropic
from pathlib import Path

_PROMPT_PATH = Path(__file__).parent / "prompts" / "system_prompt.txt"

def _load_system_prompt() -> str:
    return _PROMPT_PATH.read_text(encoding="utf-8")

def generate_test_cases(parsed_doc: dict, api_key: str, max_retries: int = 3) -> list[dict]:
    from backend.generator.prompt_builder import build_user_message
    client = anthropic.Anthropic(api_key=api_key)
    system_prompt = _load_system_prompt()
    user_message = build_user_message(parsed_doc)

    last_error = None
    for attempt in range(max_retries):
        try:
            response = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=8192,
                system=system_prompt,
                messages=[{"role": "user", "content": user_message}],
            )
            raw = response.content[0].text.strip()
            return json.loads(raw)
        except json.JSONDecodeError as e:
            last_error = f"Invalid JSON from Claude: {e}"
        except anthropic.APIError as e:
            last_error = f"Claude API error: {e}"

        if attempt < max_retries - 1:
            time.sleep(2 ** attempt)

    raise RuntimeError(f"Failed after {max_retries} attempts: {last_error}")
```

- [ ] **Step 6: Chạy test — xác nhận PASS**

```bash
python -m pytest tests/test_generator.py -v
```
Expected: 3 PASSED

- [ ] **Step 7: Commit**

```bash
git add backend/generator/ tests/test_generator.py
git commit -m "feat: add Claude API generator with retry logic"
```

---

## Task 5: API Test Runner

**Files:**
- Create: `backend/runner/api_runner.py`
- Test: `tests/test_api_runner.py`

- [ ] **Step 1: Viết test**

```python
# tests/test_api_runner.py
import pytest
from unittest.mock import patch, MagicMock

API_STEP_OK = {
    "method": "POST",
    "endpoint": "/api/login",
    "headers": {"Content-Type": "application/json"},
    "body": {"user": "test"},
    "assert_status": 200,
    "assert_body": {"token": None, "user_id": "123"}
}

def _mock_response(status=200, json_data=None):
    mock = MagicMock()
    mock.status_code = status
    mock.json.return_value = json_data or {}
    return mock

def test_api_runner_pass():
    from backend.runner.api_runner import run_api_step
    with patch("backend.runner.api_runner.httpx.request") as mock_req:
        mock_req.return_value = _mock_response(200, {"token": "abc", "user_id": "123"})
        result = run_api_step(API_STEP_OK, base_url="http://localhost:3000")
    assert result["status"] == "pass"

def test_api_runner_fail_wrong_status():
    from backend.runner.api_runner import run_api_step
    with patch("backend.runner.api_runner.httpx.request") as mock_req:
        mock_req.return_value = _mock_response(401)
        result = run_api_step(API_STEP_OK, base_url="http://localhost:3000")
    assert result["status"] == "fail"
    assert "status" in result["error"]

def test_api_runner_fail_missing_body_field():
    from backend.runner.api_runner import run_api_step
    with patch("backend.runner.api_runner.httpx.request") as mock_req:
        mock_req.return_value = _mock_response(200, {"token": "abc"})  # user_id missing
        result = run_api_step(API_STEP_OK, base_url="http://localhost:3000")
    assert result["status"] == "fail"

def test_api_runner_error_on_exception():
    from backend.runner.api_runner import run_api_step
    with patch("backend.runner.api_runner.httpx.request", side_effect=Exception("Connection refused")):
        result = run_api_step(API_STEP_OK, base_url="http://localhost:3000")
    assert result["status"] == "error"
```

- [ ] **Step 2: Chạy test — xác nhận FAIL**

```bash
python -m pytest tests/test_api_runner.py -v
```

- [ ] **Step 3: Tạo api_runner.py**

```python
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
```

- [ ] **Step 4: Chạy test — xác nhận PASS**

```bash
python -m pytest tests/test_api_runner.py -v
```
Expected: 4 PASSED

- [ ] **Step 5: Commit**

```bash
git add backend/runner/api_runner.py tests/test_api_runner.py
git commit -m "feat: add API test runner with httpx"
```

---

## Task 6: Appium UI Test Runner

**Files:**
- Create: `backend/runner/appium_runner.py`
- Test: `tests/test_appium_runner.py`

- [ ] **Step 1: Viết test**

```python
# tests/test_appium_runner.py
import pytest
from unittest.mock import patch, MagicMock

UI_STEPS = [
    {"action": "assert_visible", "target": "screen_login"},
    {"action": "input", "target": "input_username", "value": "testuser"},
    {"action": "tap", "target": "btn_login"},
    {"action": "assert_visible", "target": "screen_home"},
]

def _mock_driver(find_returns=None, find_raises=None):
    driver = MagicMock()
    if find_raises:
        driver.find_element.side_effect = find_raises
    else:
        el = MagicMock()
        el.is_displayed.return_value = True
        el.text = "some text"
        driver.find_element.return_value = el
    return driver

def test_run_ui_steps_all_pass():
    from backend.runner.appium_runner import run_ui_steps
    driver = _mock_driver()
    result = run_ui_steps(UI_STEPS, driver)
    assert result["status"] == "pass"
    assert result["failed_step_index"] is None

def test_run_ui_steps_element_not_found():
    from backend.runner.appium_runner import run_ui_steps
    from selenium.common.exceptions import NoSuchElementException
    driver = _mock_driver(find_raises=NoSuchElementException("not found"))
    result = run_ui_steps(UI_STEPS, driver)
    assert result["status"] == "fail"
    assert result["failed_step_index"] == 0
    assert "not found" in result["error"].lower() or "screen_login" in result["error"]

def test_run_ui_steps_assert_text_pass():
    from backend.runner.appium_runner import run_ui_steps
    driver = _mock_driver()
    driver.find_element.return_value.text = "Welcome"
    steps = [{"action": "assert_text", "target": "lbl_welcome", "value": "Welcome"}]
    result = run_ui_steps(steps, driver)
    assert result["status"] == "pass"

def test_run_ui_steps_assert_text_fail():
    from backend.runner.appium_runner import run_ui_steps
    driver = _mock_driver()
    driver.find_element.return_value.text = "Error"
    steps = [{"action": "assert_text", "target": "lbl_welcome", "value": "Welcome"}]
    result = run_ui_steps(steps, driver)
    assert result["status"] == "fail"

def test_check_appium_connection_ok():
    from backend.runner.appium_runner import check_appium_connection
    with patch("backend.runner.appium_runner.httpx.get") as mock_get:
        mock_get.return_value = MagicMock(status_code=200)
        assert check_appium_connection("http://localhost:4723") is True

def test_check_appium_connection_fail():
    from backend.runner.appium_runner import check_appium_connection
    with patch("backend.runner.appium_runner.httpx.get", side_effect=Exception("refused")):
        assert check_appium_connection("http://localhost:4723") is False
```

- [ ] **Step 2: Chạy test — xác nhận FAIL**

```bash
python -m pytest tests/test_appium_runner.py -v
```

- [ ] **Step 3: Tạo appium_runner.py**

```python
# backend/runner/appium_runner.py
import time, httpx
from selenium.common.exceptions import NoSuchElementException, WebDriverException
from appium.webdriver.common.appiumby import AppiumBy

def check_appium_connection(appium_url: str) -> bool:
    try:
        resp = httpx.get(f"{appium_url}/status", timeout=3)
        return resp.status_code == 200
    except Exception:
        return False

def _find(driver, target: str):
    return driver.find_element(AppiumBy.ACCESSIBILITY_ID, target)

def run_ui_steps(steps: list[dict], driver) -> dict:
    """
    Chạy list UIAction steps với Appium driver.
    Trả về {"status": "pass"|"fail"|"error", "failed_step_index": int|None, "error": str|None}
    """
    for i, step in enumerate(steps):
        action = step["action"]
        target = step.get("target", "")
        value = step.get("value", "")
        try:
            if action == "tap":
                _find(driver, target).click()
            elif action == "input":
                el = _find(driver, target)
                el.clear()
                el.send_keys(value)
            elif action == "assert_visible":
                el = _find(driver, target)
                if not el.is_displayed():
                    return {"status": "fail", "failed_step_index": i,
                            "error": f"Element '{target}' exists but not visible"}
            elif action == "assert_text":
                el = _find(driver, target)
                actual = el.text
                if actual != value:
                    return {"status": "fail", "failed_step_index": i,
                            "error": f"Element '{target}' text: expected '{value}', got '{actual}'"}
            elif action == "swipe":
                _swipe(driver, value)
            elif action == "wait":
                time.sleep(float(value) if value else 1)
        except NoSuchElementException:
            return {"status": "fail", "failed_step_index": i,
                    "error": f"Element '{target}' not found (accessibility label missing?)"}
        except WebDriverException as e:
            return {"status": "error", "failed_step_index": i, "error": str(e)}
        except Exception as e:
            return {"status": "error", "failed_step_index": i, "error": str(e)}

    return {"status": "pass", "failed_step_index": None, "error": None}

def _swipe(driver, direction: str):
    size = driver.get_window_size()
    w, h = size["width"], size["height"]
    swipes = {
        "up":    (w // 2, h * 3 // 4, w // 2, h // 4),
        "down":  (w // 2, h // 4, w // 2, h * 3 // 4),
        "left":  (w * 3 // 4, h // 2, w // 4, h // 2),
        "right": (w // 4, h // 2, w * 3 // 4, h // 2),
    }
    coords = swipes.get(direction, swipes["up"])
    driver.swipe(*coords, duration=500)
```

- [ ] **Step 4: Chạy test — xác nhận PASS**

```bash
python -m pytest tests/test_appium_runner.py -v
```
Expected: 6 PASSED

- [ ] **Step 5: Commit**

```bash
git add backend/runner/appium_runner.py tests/test_appium_runner.py
git commit -m "feat: add Appium UI test runner with step execution"
```

---

## Task 7: Jira Reporter

**Files:**
- Create: `backend/reporter/jira_client.py`
- Test: `tests/test_jira_client.py`

- [ ] **Step 1: Viết test**

```python
# tests/test_jira_client.py
import pytest
from unittest.mock import patch, MagicMock

JIRA_SETTINGS = {
    "url": "https://test.atlassian.net",
    "user_email": "test@test.com",
    "api_token": "token123",
    "project_key": "PROJ",
}

def _mock_post(status_code=201, json_data=None):
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = json_data or {"key": "PROJ-1", "self": "https://test.atlassian.net/rest/api/3/issue/1"}
    resp.raise_for_status = MagicMock()
    return resp

def test_create_ticket_returns_key_and_url():
    from backend.reporter.jira_client import create_jira_ticket
    with patch("backend.reporter.jira_client.httpx.post") as mock_post:
        mock_post.return_value = _mock_post(201, {"key": "PROJ-42", "self": "https://test.atlassian.net/rest/api/3/issue/42"})
        result = create_jira_ticket(
            summary="[AUTO] Login fail",
            description="Steps: ...",
            priority="high",
            settings=JIRA_SETTINGS,
        )
    assert result["jira_key"] == "PROJ-42"
    assert "PROJ-42" in result["url"]

def test_create_ticket_maps_priority():
    from backend.reporter.jira_client import _map_priority
    assert _map_priority("high") == "High"
    assert _map_priority("medium") == "Medium"
    assert _map_priority("low") == "Low"
    assert _map_priority("unknown") == "Medium"

def test_create_ticket_raises_on_api_error():
    from backend.reporter.jira_client import create_jira_ticket
    with patch("backend.reporter.jira_client.httpx.post") as mock_post:
        mock_post.side_effect = Exception("Connection refused")
        with pytest.raises(RuntimeError, match="Jira API error"):
            create_jira_ticket("title", "desc", "high", JIRA_SETTINGS)

def test_create_ticket_raises_with_status_on_http_error():
    from backend.reporter.jira_client import create_jira_ticket
    import httpx
    with patch("backend.reporter.jira_client.httpx.post") as mock_post:
        bad_resp = MagicMock()
        bad_resp.status_code = 401
        bad_resp.raise_for_status.side_effect = httpx.HTTPStatusError(
            "401", request=MagicMock(), response=bad_resp)
        mock_post.return_value = bad_resp
        with pytest.raises(RuntimeError, match="401"):
            create_jira_ticket("title", "desc", "high", JIRA_SETTINGS)

def test_upload_attachment_returns_false_on_403():
    from backend.reporter.jira_client import upload_attachment
    with patch("builtins.open", MagicMock()), \
         patch("backend.reporter.jira_client.httpx.post") as mock_post:
        mock_post.return_value = MagicMock(status_code=403)
        result = upload_attachment("PROJ-1", "fake.png", JIRA_SETTINGS)
    assert result is False

def test_upload_attachment_returns_true_on_success():
    from backend.reporter.jira_client import upload_attachment
    with patch("builtins.open", MagicMock()), \
         patch("backend.reporter.jira_client.httpx.post") as mock_post:
        good_resp = MagicMock()
        good_resp.status_code = 200
        good_resp.raise_for_status = MagicMock()
        mock_post.return_value = good_resp
        result = upload_attachment("PROJ-1", "fake.png", JIRA_SETTINGS)
    assert result is True
```

- [ ] **Step 2: Chạy test — xác nhận FAIL**

```bash
python -m pytest tests/test_jira_client.py -v
```

- [ ] **Step 3: Tạo jira_client.py**

```python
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
```

- [ ] **Step 4: Chạy test — xác nhận PASS**

```bash
python -m pytest tests/test_jira_client.py -v
```
Expected: 6 PASSED

- [ ] **Step 5: Commit**

```bash
git add backend/reporter/jira_client.py tests/test_jira_client.py
git commit -m "feat: add Jira REST API client"
```

---

## Task 8: FastAPI Backend

**Files:**
- Create: `backend/main.py`
- Create: `backend/api/upload.py`
- Create: `backend/api/generate.py`
- Create: `backend/api/testcases.py`
- Create: `backend/api/runner.py`
- Create: `backend/api/reporter.py`
- Test: `tests/test_api_routes.py`

- [ ] **Step 1: Tạo main.py**

```python
# backend/main.py
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from backend.shared.config import settings
from backend.shared.models import init_db
from backend.api import upload, generate, testcases, runner, reporter

app = FastAPI(title="AIAuto")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs(f"{settings.data_dir}/input", exist_ok=True)
os.makedirs(f"{settings.data_dir}/results", exist_ok=True)

db_url = f"sqlite:///{settings.data_dir}/aiauto.db"
engine = init_db(db_url)
app.state.engine = engine

app.include_router(upload.router, prefix="/api")
app.include_router(generate.router, prefix="/api")
app.include_router(testcases.router, prefix="/api")
app.include_router(runner.router, prefix="/api")
app.include_router(reporter.router, prefix="/api")

# Serve screenshot files — truy cập qua /screenshots/<filename>
app.mount("/screenshots", StaticFiles(directory=f"{settings.data_dir}/results"), name="screenshots")
```

- [ ] **Step 2: Tạo api/upload.py**

```python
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
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Unsupported file type: {ext}. Allowed: {', '.join(ALLOWED_EXTENSIONS)}")
    if doc_type not in ("gdd", "test_plan", "test_spec", "config"):
        raise HTTPException(400, f"Invalid doc_type: {doc_type}")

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
```

- [ ] **Step 3: Tạo api/generate.py**

```python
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
```

- [ ] **Step 4: Tạo api/testcases.py**

```python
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
```

- [ ] **Step 5: Tạo api/runner.py với WebSocket**

```python
# backend/api/runner.py
import json, asyncio
from fastapi import APIRouter, HTTPException, Request, WebSocket
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session
from backend.shared.models import TestCase, TestRun, TestResult, get_db
from backend.shared.utils import new_id, utcnow
from backend.shared.config import settings
from backend.runner.api_runner import run_api_step
from backend.runner.appium_runner import run_ui_steps, check_appium_connection

router = APIRouter()

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}

class RunRequest(BaseModel):
    test_case_ids: Optional[list[str]] = None
    appium_url: str = "http://localhost:4723"
    app_package: Optional[str] = None
    app_activity: Optional[str] = None
    api_base_url: str = "http://localhost:3000"  # base URL cho API test cases

@router.post("/runs")
async def create_run(body: RunRequest, request: Request):
    db: Session = next(get_db(request.app.state.engine))
    query = db.query(TestCase).filter(TestCase.status == "approved")
    if body.test_case_ids:
        query = query.filter(TestCase.id.in_(body.test_case_ids))
    test_cases = sorted(query.all(), key=lambda tc: (PRIORITY_ORDER.get(tc.priority, 1), tc.id))

    if not test_cases:
        raise HTTPException(400, "No approved test cases to run")

    # Lưu config vào run để WebSocket dùng lại chính xác cùng bộ test case + config
    run = TestRun(
        id=new_id(),
        started_at=utcnow(),
        triggered_by="qa",
        # Lưu selected IDs + config vào run để WebSocket không cần query lại
        config_json=json.dumps({
            "test_case_ids": [tc.id for tc in test_cases],
            "appium_url": body.appium_url,
            "app_package": body.app_package,
            "app_activity": body.app_activity,
            "api_base_url": body.api_base_url,
        })
    )
    db.add(run)
    db.commit()
    return {"run_id": run.id, "test_case_count": len(test_cases)}

@router.websocket("/ws/run/{run_id}")
async def websocket_run(websocket: WebSocket, run_id: str):
    await websocket.accept()
    app = websocket.app
    db: Session = next(get_db(app.state.engine))

    run = db.query(TestRun).filter(TestRun.id == run_id).first()
    if not run:
        await websocket.send_json({"type": "error", "message": "Run not found"})
        await websocket.close()
        return

    # Đọc config từ run (đã được lock tại thời điểm POST /runs)
    config = json.loads(run.config_json or "{}")
    tc_ids = config.get("test_case_ids", [])
    appium_url = config.get("appium_url", "http://localhost:4723")
    app_package = config.get("app_package")
    app_activity = config.get("app_activity")
    api_base_url = config.get("api_base_url", "http://localhost:3000")

    if not tc_ids:
        await websocket.send_json({"type": "error", "message": "No test cases found in run config"})
        await websocket.close()
        return

    test_cases = sorted(
        db.query(TestCase).filter(TestCase.id.in_(tc_ids)).all(),
        key=lambda tc: (PRIORITY_ORDER.get(tc.priority, 1), tc.id)
    )

    await websocket.send_json({"type": "start", "total": len(test_cases)})

    # Khởi tạo Appium driver một lần nếu có UI test cases
    appium_driver = None
    has_ui = any(tc.type == "ui" for tc in test_cases)
    if has_ui:
        if not check_appium_connection(appium_url):
            await websocket.send_json({"type": "error", "message": f"Cannot connect to Appium at {appium_url}. Start Appium server and emulator first."})
            await websocket.close()
            return
        try:
            from appium import webdriver as appium_webdriver
            capabilities = {
                "platformName": "Android",
                "appium:automationName": "UiAutomator2",
                "appium:app": app_package or "",
                "appium:appPackage": app_package or "",
                "appium:appActivity": app_activity or "",
                "appium:noReset": True,
            }
            appium_driver = appium_webdriver.Remote(f"{appium_url}/wd/hub", capabilities)
        except Exception as e:
            await websocket.send_json({"type": "error", "message": f"Appium driver init failed: {e}"})
            await websocket.close()
            return

    try:
        for i, tc in enumerate(test_cases):
            await websocket.send_json({"type": "progress", "index": i, "tc_id": tc.id, "title": tc.title})
            steps = json.loads(tc.steps_json)

            if tc.type == "api":
                result_status = "pass"
                actual_result = ""
                failed_step_index = None
                for j, step in enumerate(steps):
                    step_result = run_api_step(step, base_url=api_base_url)
                    if step_result["status"] != "pass":
                        result_status = step_result["status"]
                        actual_result = step_result.get("error", "")
                        failed_step_index = j
                        break
            else:  # ui
                ui_result = run_ui_steps(steps, appium_driver)
                result_status = ui_result["status"]
                actual_result = ui_result.get("error") or ""
                failed_step_index = ui_result.get("failed_step_index")

            result = TestResult(
                id=new_id(),
                run_id=run_id,
                test_case_id=tc.id,
                status=result_status,
                actual_result=actual_result,
                failed_step_index=failed_step_index,
                created_at=utcnow(),
            )
            db.add(result)
            db.commit()

            await websocket.send_json({
                "type": "result",
                "tc_id": tc.id,
                "status": result_status,
                "actual_result": actual_result,
            })
            await asyncio.sleep(0.1)
    finally:
        if appium_driver:
            try:
                appium_driver.quit()
            except Exception:
                pass

    run.finished_at = utcnow()
    db.commit()
    await websocket.send_json({"type": "done", "run_id": run_id})

@router.get("/runs/{run_id}/results")
async def get_run_results(run_id: str, request: Request):
    db: Session = next(get_db(request.app.state.engine))
    results = db.query(TestResult).filter(TestResult.run_id == run_id).all()
    return [{"id": r.id, "run_id": r.run_id, "test_case_id": r.test_case_id,
             "status": r.status, "screenshot_path": r.screenshot_path,
             "actual_result": r.actual_result, "failed_step_index": r.failed_step_index,
             "created_at": r.created_at} for r in results]
```

- [ ] **Step 6: Tạo api/reporter.py**

```python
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
```

- [ ] **Step 7: Viết integration test**

```python
# tests/test_api_routes.py
import pytest, json, importlib, os
from fastapi.testclient import TestClient

@pytest.fixture
def client(tmp_path, monkeypatch):
    # Dùng monkeypatch để set env vars TRƯỚC khi import backend modules
    # tránh pydantic-settings singleton cache issue
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake")
    monkeypatch.setenv("JIRA_URL", "https://fake.atlassian.net")
    monkeypatch.setenv("JIRA_USER_EMAIL", "a@b.com")
    monkeypatch.setenv("JIRA_API_TOKEN", "token")
    monkeypatch.setenv("JIRA_PROJECT_KEY", "TEST")

    # Reload settings và main để pick up env vars mới
    import backend.shared.config as cfg_mod
    importlib.reload(cfg_mod)
    import backend.main as main_mod
    importlib.reload(main_mod)
    return TestClient(main_mod.app)

def test_list_documents_empty(client):
    resp = client.get("/api/documents")
    assert resp.status_code == 200
    assert resp.json() == []

def test_upload_invalid_extension(client):
    resp = client.post("/api/upload", data={"doc_type": "gdd"},
                       files={"file": ("test.pdf", b"content", "application/pdf")})
    assert resp.status_code == 400

def test_upload_valid_json(client):
    content = json.dumps({"feature": "Login"}).encode()
    resp = client.post("/api/upload", data={"doc_type": "gdd"},
                       files={"file": ("test.json", content, "application/json")})
    assert resp.status_code == 200
    assert "id" in resp.json()

def test_list_testcases_empty(client):
    resp = client.get("/api/testcases")
    assert resp.status_code == 200
    assert resp.json() == []

def test_patch_testcase_approve(client):
    # Upload + tạo test case thủ công để test PATCH
    from backend.shared.models import TestCase, get_db
    import backend.main as main_mod
    db = next(get_db(main_mod.app.state.engine))
    tc = TestCase(id="TC-TEST", document_id="d1", title="Test", type="ui",
                  priority="high", steps_json="[]", expected="ok")
    db.add(tc)
    db.commit()

    resp = client.patch("/api/testcases/TC-TEST", json={"status": "approved"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "approved"
```

- [ ] **Step 8: Chạy test**

```bash
python -m pytest tests/test_api_routes.py -v
```
Expected: 4 PASSED

- [ ] **Step 9: Chạy toàn bộ test suite**

```bash
python -m pytest tests/ -v
```
Expected: tất cả PASSED

- [ ] **Step 10: Commit**

```bash
git add backend/ tests/test_api_routes.py
git commit -m "feat: add FastAPI backend with all routes and WebSocket runner"
```

---

## Task 9: React Frontend Scaffold

**Files:**
- Create: `frontend/` (Vite project)
- Create: `frontend/src/lib/api.ts`
- Create: `frontend/src/lib/ws.ts`
- Create: `frontend/src/store/index.ts`
- Create: `frontend/src/components/Layout.tsx`
- Create: `frontend/src/components/Sidebar.tsx`
- Create: `frontend/src/App.tsx`

- [ ] **Step 1: Tạo Vite project**

```bash
cd E:/AIAuto
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install
npm install -D tailwindcss postcss autoprefixer
npx tailwindcss init -p
npm install @tanstack/react-query zustand axios react-router-dom
npm install lucide-react
npx shadcn@latest init
```

Khi `shadcn init` hỏi, chọn: Default, CSS variables, yes cho tất cả.

- [ ] **Step 2: Cấu hình Tailwind — sửa `tailwind.config.ts`**

```typescript
import type { Config } from "tailwindcss";
export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: { extend: {} },
  plugins: [],
} satisfies Config;
```

- [ ] **Step 3: Cấu hình Vite proxy — sửa `vite.config.ts`**

```typescript
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "path";

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { "@": path.resolve(__dirname, "./src") } },
  server: {
    proxy: {
      "/api": "http://localhost:8000",
      "/ws": { target: "ws://localhost:8000", ws: true },
    },
  },
});
```

- [ ] **Step 4: Tạo api.ts**

```typescript
// frontend/src/lib/api.ts
import axios from "axios";

export const api = axios.create({ baseURL: "/api" });

// Types
export interface Document { id: string; filename: string; type: string; created_at: string; }
export interface TestCase {
  id: string; document_id: string; title: string; type: string;
  priority: string; preconditions: string[]; steps: object[];
  expected: string; status: string; is_edited_by_qa: boolean;
  reviewed_by?: string; reviewed_at?: string;
}
export interface TestResult {
  id: string; run_id: string; test_case_id: string; status: string;
  screenshot_path?: string; actual_result?: string; failed_step_index?: number;
}
export interface JiraTicketSubmit { result_id: string; summary?: string; description?: string; }
```

- [ ] **Step 5: Tạo ws.ts**

```typescript
// frontend/src/lib/ws.ts
export type WsMessage =
  | { type: "start"; total: number }
  | { type: "progress"; index: number; tc_id: string; title: string }
  | { type: "result"; tc_id: string; status: string; actual_result: string }
  | { type: "done"; run_id: string }
  | { type: "error"; message: string };

export function connectRunWs(
  runId: string,
  onMessage: (msg: WsMessage) => void,
  onClose: () => void
): WebSocket {
  // Dùng relative URL để đi qua Vite proxy — hoạt động ở mọi môi trường
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  const ws = new WebSocket(`${proto}//${window.location.host}/api/ws/run/${runId}`);
  ws.onmessage = (e) => onMessage(JSON.parse(e.data));
  ws.onclose = onClose;
  return ws;
}
```

- [ ] **Step 6: Tạo Zustand store**

```typescript
// frontend/src/store/index.ts
import { create } from "zustand";
import type { TestCase, TestResult } from "@/lib/api";

interface AppStore {
  activeRunId: string | null;
  runResults: TestResult[];
  setActiveRunId: (id: string | null) => void;
  addRunResult: (r: TestResult) => void;
  clearRunResults: () => void;
}

export const useAppStore = create<AppStore>((set) => ({
  activeRunId: null,
  runResults: [],
  setActiveRunId: (id) => set({ activeRunId: id }),
  addRunResult: (r) => set((s) => ({ runResults: [...s.runResults, r] })),
  clearRunResults: () => set({ runResults: [] }),
}));
```

- [ ] **Step 7: Tạo Sidebar.tsx**

```tsx
// frontend/src/components/Sidebar.tsx
import { NavLink } from "react-router-dom";
import { Upload, List, Play, BarChart2, Bug, Settings } from "lucide-react";
import { cn } from "@/lib/utils";

const links = [
  { to: "/upload", icon: Upload, label: "Upload" },
  { to: "/testcases", icon: List, label: "Test Cases" },
  { to: "/run", icon: Play, label: "Run" },
  { to: "/results", icon: BarChart2, label: "Results" },
  { to: "/report", icon: Bug, label: "Report" },
  { to: "/settings", icon: Settings, label: "Settings" },
];

export function Sidebar() {
  return (
    <aside className="w-40 h-screen bg-gray-900 text-white flex flex-col pt-4 shrink-0">
      <div className="px-4 py-2 text-lg font-bold text-white mb-4">AIAuto</div>
      {links.map(({ to, icon: Icon, label }) => (
        <NavLink key={to} to={to}
          className={({ isActive }) =>
            cn("flex items-center gap-2 px-4 py-2 text-sm hover:bg-gray-700",
               isActive && "bg-gray-700 font-semibold")}>
          <Icon size={16} /> {label}
        </NavLink>
      ))}
    </aside>
  );
}
```

- [ ] **Step 8: Tạo Layout.tsx**

```tsx
// frontend/src/components/Layout.tsx
import { Outlet } from "react-router-dom";
import { Sidebar } from "./Sidebar";

export function Layout() {
  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar />
      <main className="flex-1 overflow-auto p-6 bg-gray-50">
        <Outlet />
      </main>
    </div>
  );
}
```

- [ ] **Step 9: Tạo App.tsx**

```tsx
// frontend/src/App.tsx
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Layout } from "@/components/Layout";
import { Upload } from "@/pages/Upload";
import { TestCases } from "@/pages/TestCases";
import { Run } from "@/pages/Run";
import { Results } from "@/pages/Results";
import { Report } from "@/pages/Report";
import { Settings } from "@/pages/Settings";

const qc = new QueryClient();

export default function App() {
  return (
    <QueryClientProvider client={qc}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Layout />}>
            <Route index element={<Navigate to="/upload" replace />} />
            <Route path="upload" element={<Upload />} />
            <Route path="testcases" element={<TestCases />} />
            <Route path="run" element={<Run />} />
            <Route path="results" element={<Results />} />
            <Route path="report" element={<Report />} />
            <Route path="settings" element={<Settings />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
```

- [ ] **Step 10: Tạo page stubs để app compile**

Tạo `frontend/src/pages/Settings.tsx`:
```tsx
export function Settings() {
  return <div><h1 className="text-xl font-bold">Settings</h1><p>Jira & Appium config coming soon.</p></div>;
}
```

Lặp tương tự cho Upload, TestCases, Run, Results, Report — chỉ cần stub để compile:
```tsx
export function Upload() { return <div><h1 className="text-xl font-bold">Upload</h1></div>; }
```

- [ ] **Step 11: Chạy frontend để kiểm tra compile**

```bash
cd frontend && npm run dev
```
Expected: server chạy tại `http://localhost:5173`, không có lỗi compile

- [ ] **Step 12: Commit**

```bash
cd E:/AIAuto
git add frontend/
git commit -m "feat: scaffold React frontend with routing, layout, sidebar"
```

---

## Task 10: Upload Page

**Files:**
- Modify: `frontend/src/pages/Upload.tsx`

- [ ] **Step 1: Implement Upload page**

```tsx
// frontend/src/pages/Upload.tsx
import { useState, useRef } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { Document } from "@/lib/api";

const DOC_TYPES = ["gdd", "test_plan", "test_spec", "config"];

export function Upload() {
  const qc = useQueryClient();
  const fileRef = useRef<HTMLInputElement>(null);
  const [docType, setDocType] = useState("gdd");
  const [error, setError] = useState("");
  const [parseSuccess, setParseSuccess] = useState<{id: string; sections: number} | null>(null);

  const { data: docs } = useQuery<Document[]>({
    queryKey: ["documents"],
    queryFn: () => api.get("/documents").then(r => r.data),
  });

  const uploadMut = useMutation({
    mutationFn: (formData: FormData) => api.post("/upload", formData).then(r => r.data),
    onSuccess: (data) => {
      setParseSuccess(data);
      setError("");
      qc.invalidateQueries({ queryKey: ["documents"] });
    },
    onError: (e: any) => setError(e.response?.data?.detail || "Upload failed"),
  });

  const generateMut = useMutation({
    mutationFn: (docId: string) => api.post(`/generate/${docId}`).then(r => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["testcases"] }),
    onError: (e: any) => setError(e.response?.data?.detail || "Generation failed"),
  });

  function handleDrop(e: React.DragEvent) {
    e.preventDefault();
    const file = e.dataTransfer.files[0];
    if (file) submitFile(file);
  }

  function submitFile(file: File) {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("doc_type", docType);
    uploadMut.mutate(fd);
  }

  return (
    <div className="max-w-2xl">
      <h1 className="text-2xl font-bold mb-4">Upload Documents</h1>

      <div className="mb-4">
        <label className="block text-sm font-medium mb-1">Document Type</label>
        <select value={docType} onChange={e => setDocType(e.target.value)}
          className="border rounded px-2 py-1">
          {DOC_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
        </select>
      </div>

      <div onDrop={handleDrop} onDragOver={e => e.preventDefault()}
        onClick={() => fileRef.current?.click()}
        className="border-2 border-dashed rounded-lg p-12 text-center cursor-pointer hover:bg-gray-100">
        <p className="text-gray-500">Drag & drop .docx, .xlsx, or .json</p>
        <p className="text-sm text-gray-400 mt-1">or click to browse</p>
        <input ref={fileRef} type="file" accept=".docx,.xlsx,.json" className="hidden"
          onChange={e => e.target.files?.[0] && submitFile(e.target.files[0])} />
      </div>

      {uploadMut.isPending && <p className="mt-2 text-blue-600">Uploading & parsing...</p>}
      {error && <p className="mt-2 text-red-600">{error}</p>}
      {parseSuccess && (
        <div className="mt-3 p-3 bg-green-50 border border-green-200 rounded flex items-center justify-between">
          <span className="text-green-700">Parsed {parseSuccess.sections} sections</span>
          <button onClick={() => generateMut.mutate(parseSuccess.id)}
            disabled={generateMut.isPending}
            className="bg-blue-600 text-white px-3 py-1 rounded text-sm disabled:opacity-50">
            {generateMut.isPending ? "Generating..." : "Generate Test Cases"}
          </button>
        </div>
      )}
      {generateMut.isSuccess && (
        <p className="mt-2 text-green-600">Generated {generateMut.data.generated} test cases</p>
      )}

      <h2 className="text-lg font-semibold mt-8 mb-2">Uploaded Documents</h2>
      {docs?.length === 0 && <p className="text-gray-400">No documents yet.</p>}
      <ul className="space-y-1">
        {docs?.map(d => (
          <li key={d.id} className="flex items-center gap-2 text-sm">
            <span className="bg-gray-200 rounded px-1">{d.type}</span>
            <span>{d.filename}</span>
            <button onClick={() => generateMut.mutate(d.id)}
              className="ml-auto text-blue-600 hover:underline text-xs">
              Re-generate
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
```

- [ ] **Step 2: Kiểm tra trong browser** — upload một file JSON mẫu, bấm Generate

- [ ] **Step 3: Commit**

```bash
git add frontend/src/pages/Upload.tsx
git commit -m "feat: implement Upload page with parse + generate flow"
```

---

## Task 11: Test Cases Page

**Files:**
- Modify: `frontend/src/pages/TestCases.tsx`

- [ ] **Step 1: Implement TestCases page**

```tsx
// frontend/src/pages/TestCases.tsx
import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { TestCase } from "@/lib/api";

const STATUS_COLORS: Record<string, string> = {
  pending_review: "bg-yellow-100 text-yellow-800",
  approved: "bg-green-100 text-green-800",
  rejected: "bg-red-100 text-red-800",
};

export function TestCases() {
  const qc = useQueryClient();
  const [filter, setFilter] = useState("all");
  const [editing, setEditing] = useState<string | null>(null);
  const [editExpected, setEditExpected] = useState("");

  const { data: testcases = [] } = useQuery<TestCase[]>({
    queryKey: ["testcases", filter],
    queryFn: () => api.get("/testcases", { params: filter !== "all" ? { status: filter } : {} }).then(r => r.data),
  });

  const updateMut = useMutation({
    mutationFn: ({ id, body }: { id: string; body: object }) =>
      api.patch(`/testcases/${id}`, body).then(r => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["testcases"] }),
  });

  function approve(id: string) { updateMut.mutate({ id, body: { status: "approved" } }); }
  function reject(id: string) { updateMut.mutate({ id, body: { status: "rejected" } }); }
  function saveEdit(id: string) {
    updateMut.mutate({ id, body: { expected: editExpected, status: "approved" } });
    setEditing(null);
  }

  const FILTERS = ["all", "pending_review", "approved", "rejected"];

  return (
    <div>
      <h1 className="text-2xl font-bold mb-4">Test Cases</h1>
      <div className="flex gap-2 mb-4">
        {FILTERS.map(f => (
          <button key={f} onClick={() => setFilter(f)}
            className={`px-3 py-1 rounded text-sm ${filter === f ? "bg-blue-600 text-white" : "bg-gray-200"}`}>
            {f}
          </button>
        ))}
      </div>
      {testcases.length === 0 && <p className="text-gray-400">No test cases found.</p>}
      <div className="space-y-2">
        {testcases.map(tc => (
          <div key={tc.id} className="border rounded p-3 bg-white">
            <div className="flex items-start justify-between gap-2">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-1">
                  <span className="font-mono text-xs text-gray-500">{tc.id}</span>
                  <span className={`text-xs px-1 rounded ${STATUS_COLORS[tc.status]}`}>{tc.status}</span>
                  <span className="text-xs bg-gray-100 px-1 rounded">{tc.type}</span>
                  <span className="text-xs bg-orange-100 px-1 rounded">{tc.priority}</span>
                  {tc.is_edited_by_qa && <span className="text-xs bg-purple-100 text-purple-700 px-1 rounded">Edited by QA</span>}
                </div>
                <p className="font-medium text-sm">{tc.title}</p>
                {editing === tc.id ? (
                  <div className="mt-2">
                    <textarea value={editExpected} onChange={e => setEditExpected(e.target.value)}
                      className="w-full border rounded p-1 text-sm" rows={2} />
                    <div className="flex gap-2 mt-1">
                      <button onClick={() => saveEdit(tc.id)} className="text-xs bg-green-600 text-white px-2 py-1 rounded">Save & Approve</button>
                      <button onClick={() => setEditing(null)} className="text-xs bg-gray-300 px-2 py-1 rounded">Cancel</button>
                    </div>
                  </div>
                ) : (
                  <p className="text-xs text-gray-500 mt-1">Expected: {tc.expected}</p>
                )}
              </div>
              <div className="flex gap-1 shrink-0">
                <button onClick={() => approve(tc.id)}
                  className="text-xs bg-green-500 text-white px-2 py-1 rounded hover:bg-green-600">✓</button>
                <button onClick={() => { setEditing(tc.id); setEditExpected(tc.expected); }}
                  className="text-xs bg-blue-500 text-white px-2 py-1 rounded hover:bg-blue-600">Edit</button>
                <button onClick={() => reject(tc.id)}
                  className="text-xs bg-red-500 text-white px-2 py-1 rounded hover:bg-red-600">✗</button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Kiểm tra trong browser** — approve/reject vài test case

- [ ] **Step 3: Commit**

```bash
git add frontend/src/pages/TestCases.tsx
git commit -m "feat: implement Test Cases review page"
```

---

## Task 12: Run Page

**Files:**
- Modify: `frontend/src/pages/Run.tsx`

- [ ] **Step 1: Implement Run page**

```tsx
// frontend/src/pages/Run.tsx
import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { connectRunWs, WsMessage } from "@/lib/ws";
import { useAppStore } from "@/store";
import type { TestCase } from "@/lib/api";

export function Run() {
  const [logs, setLogs] = useState<string[]>([]);
  const [running, setRunning] = useState(false);
  const [total, setTotal] = useState(0);
  const [done, setDone] = useState(0);
  const { setActiveRunId, addRunResult, clearRunResults } = useAppStore();

  const { data: approved = [] } = useQuery<TestCase[]>({
    queryKey: ["testcases", "approved"],
    queryFn: () => api.get("/testcases", { params: { status: "approved" } }).then(r => r.data),
  });

  const startMut = useMutation({
    mutationFn: () => api.post("/runs", {}).then(r => r.data),
    onSuccess: (data) => {
      clearRunResults();
      setLogs([`Run started: ${data.run_id} (${data.test_case_count} cases)`]);
      setRunning(true);
      setDone(0);
      setActiveRunId(data.run_id);
      const ws = connectRunWs(data.run_id, handleWsMsg, () => setRunning(false));
    },
  });

  function handleWsMsg(msg: WsMessage) {
    if (msg.type === "start") { setTotal(msg.total); setLogs(l => [...l, `Total: ${msg.total} test cases`]); }
    else if (msg.type === "progress") setLogs(l => [...l, `[${msg.index + 1}] Running: ${msg.title}`]);
    else if (msg.type === "result") {
      setDone(d => d + 1);
      setLogs(l => [...l, `  → ${msg.status.toUpperCase()}${msg.actual_result ? ": " + msg.actual_result : ""}`]);
    }
    else if (msg.type === "done") { setRunning(false); setLogs(l => [...l, "✓ Run complete"]); }
    else if (msg.type === "error") { setRunning(false); setLogs(l => [...l, `ERROR: ${msg.message}`]); }
  }

  return (
    <div className="max-w-2xl">
      <h1 className="text-2xl font-bold mb-4">Run Tests</h1>
      <p className="text-sm text-gray-500 mb-4">{approved.length} approved test case(s) ready</p>
      <button onClick={() => startMut.mutate()} disabled={running || approved.length === 0}
        className="bg-blue-600 text-white px-4 py-2 rounded disabled:opacity-50">
        {running ? "Running..." : "Start Run"}
      </button>
      {running && total > 0 && (
        <div className="mt-3">
          <div className="w-full bg-gray-200 rounded h-2">
            <div className="bg-blue-500 h-2 rounded transition-all" style={{ width: `${(done / total) * 100}%` }} />
          </div>
          <p className="text-xs text-gray-500 mt-1">{done} / {total}</p>
        </div>
      )}
      <div className="mt-4 bg-gray-900 text-green-400 font-mono text-xs p-3 rounded h-64 overflow-auto">
        {logs.map((l, i) => <div key={i}>{l}</div>)}
        {logs.length === 0 && <span className="text-gray-600">Logs will appear here...</span>}
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Kiểm tra trong browser** — bấm Start Run, xem log stream

- [ ] **Step 3: Commit**

```bash
git add frontend/src/pages/Run.tsx
git commit -m "feat: implement Run page with WebSocket progress"
```

---

## Task 13: Results Page

**Files:**
- Modify: `frontend/src/pages/Results.tsx`

- [ ] **Step 1: Implement Results page**

```tsx
// frontend/src/pages/Results.tsx
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { TestResult } from "@/lib/api";

const STATUS_COLORS: Record<string, string> = {
  pass: "bg-green-100 text-green-800",
  fail: "bg-red-100 text-red-800",
  error: "bg-orange-100 text-orange-800",
};

export function Results() {
  const [selected, setSelected] = useState<TestResult | null>(null);

  const { data: results = [] } = useQuery<TestResult[]>({
    queryKey: ["results"],
    queryFn: () => api.get("/results").then(r => r.data),
  });

  return (
    <div>
      <h1 className="text-2xl font-bold mb-4">Test Results</h1>
      <div className="flex gap-4">
        <div className="flex-1 space-y-1">
          {results.length === 0 && <p className="text-gray-400">No results yet. Run a test first.</p>}
          {results.map(r => (
            <div key={r.id} onClick={() => setSelected(r)}
              className={`border rounded p-2 cursor-pointer hover:bg-gray-50 flex items-center gap-2 ${selected?.id === r.id ? "ring-2 ring-blue-400" : ""}`}>
              <span className={`text-xs px-1 rounded ${STATUS_COLORS[r.status]}`}>{r.status}</span>
              <span className="text-sm font-mono">{r.test_case_id}</span>
              {r.actual_result && <span className="text-xs text-gray-500 truncate">{r.actual_result}</span>}
            </div>
          ))}
        </div>
        {selected && (
          <div className="w-80 border rounded p-3 bg-white text-sm">
            <h2 className="font-semibold mb-2">{selected.test_case_id}</h2>
            <p><span className="text-gray-500">Status:</span> {selected.status}</p>
            {selected.failed_step_index != null && (
              <p><span className="text-gray-500">Failed at step:</span> {selected.failed_step_index}</p>
            )}
            {selected.actual_result && (
              <p className="mt-1"><span className="text-gray-500">Actual:</span> {selected.actual_result}</p>
            )}
            {selected.screenshot_path && (
              <img src={`/screenshots/${selected.screenshot_path.split('/').pop()}`} alt="screenshot"
                className="mt-2 border rounded max-w-full" />
            )}
          </div>
        )}
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/pages/Results.tsx
git commit -m "feat: implement Results page with detail panel"
```

---

## Task 14: Report Page

**Files:**
- Modify: `frontend/src/pages/Report.tsx`

- [ ] **Step 1: Implement Report page**

```tsx
// frontend/src/pages/Report.tsx
import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { TestResult } from "@/lib/api";

export function Report() {
  const qc = useQueryClient();
  const [summaries, setSummaries] = useState<Record<string, string>>({});
  const [submitted, setSubmitted] = useState<Record<string, { key: string; url: string }>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});

  const { data: results = [] } = useQuery<TestResult[]>({
    queryKey: ["results"],
    queryFn: () => api.get("/results").then(r => r.data),
  });

  const failed = results.filter(r => r.status === "fail" || r.status === "error");

  const submitMut = useMutation({
    mutationFn: ({ result_id, summary }: { result_id: string; summary: string }) =>
      api.post("/jira/submit", { result_id, summary }).then(r => r.data),
    onSuccess: (data, vars) => {
      setSubmitted(s => ({ ...s, [vars.result_id]: data }));
      setErrors(e => { const n = { ...e }; delete n[vars.result_id]; return n; });
    },
    onError: (e: any, vars) => {
      setErrors(err => ({ ...err, [vars.result_id]: e.response?.data?.detail || "Submit failed" }));
    },
  });

  return (
    <div>
      <h1 className="text-2xl font-bold mb-4">Bug Report</h1>
      {failed.length === 0 && <p className="text-gray-400">No failed tests to report.</p>}
      <div className="space-y-3">
        {failed.map(r => (
          <div key={r.id} className="border rounded p-3 bg-white">
            <div className="flex items-center gap-2 mb-2">
              <span className={`text-xs px-1 rounded ${r.status === "fail" ? "bg-red-100 text-red-800" : "bg-orange-100 text-orange-800"}`}>
                {r.status}
              </span>
              <span className="font-mono text-sm">{r.test_case_id}</span>
            </div>
            {r.actual_result && <p className="text-xs text-gray-500 mb-2">{r.actual_result}</p>}
            <input
              value={summaries[r.id] ?? `[AUTO] ${r.test_case_id} - ${r.status}`}
              onChange={e => setSummaries(s => ({ ...s, [r.id]: e.target.value }))}
              className="w-full border rounded px-2 py-1 text-sm mb-2"
              placeholder="Jira ticket summary..."
            />
            {submitted[r.id] ? (
              <a href={submitted[r.id].url} target="_blank" rel="noreferrer"
                className="text-blue-600 text-sm hover:underline">
                ✓ {submitted[r.id].key} — View in Jira
              </a>
            ) : (
              <>
                <button onClick={() => submitMut.mutate({ result_id: r.id, summary: summaries[r.id] || "" })}
                  disabled={submitMut.isPending}
                  className="bg-blue-600 text-white px-3 py-1 rounded text-sm disabled:opacity-50">
                  Submit to Jira
                </button>
                {errors[r.id] && <p className="text-red-500 text-xs mt-1">{errors[r.id]}</p>}
              </>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/pages/Report.tsx
git commit -m "feat: implement Report page with Jira ticket submission"
```

---

## Task 15: Settings Page

**Files:**
- Modify: `frontend/src/pages/Settings.tsx`

- [ ] **Step 1: Implement Settings page**

```tsx
// frontend/src/pages/Settings.tsx
export function Settings() {
  return (
    <div className="max-w-lg">
      <h1 className="text-2xl font-bold mb-4">Settings</h1>
      <div className="bg-yellow-50 border border-yellow-200 rounded p-3 text-sm text-yellow-800 mb-4">
        Cấu hình được quản lý qua file <code>.env</code> ở thư mục gốc. Restart backend sau khi thay đổi.
      </div>
      <div className="space-y-2 text-sm">
        {[
          ["ANTHROPIC_API_KEY", "Claude API key"],
          ["JIRA_URL", "Jira instance URL (vd: https://company.atlassian.net)"],
          ["JIRA_USER_EMAIL", "Email tài khoản Jira"],
          ["JIRA_API_TOKEN", "Jira API token"],
          ["JIRA_PROJECT_KEY", "Jira project key (vd: PROJ)"],
        ].map(([key, desc]) => (
          <div key={key} className="border rounded p-2">
            <code className="font-mono text-xs text-blue-700">{key}</code>
            <p className="text-gray-500 text-xs">{desc}</p>
          </div>
        ))}
      </div>
      <h2 className="text-lg font-semibold mt-6 mb-2">Appium Requirements</h2>
      <ul className="text-sm text-gray-600 list-disc pl-4 space-y-1">
        <li>Appium Server chạy tại <code>http://localhost:4723</code></li>
        <li>Android Emulator hoặc iOS Simulator đang chạy</li>
        <li>Game đã cài trên emulator với accessibility labels</li>
        <li>Appium UiAutomator2 driver (Android) hoặc XCUITest driver (iOS)</li>
      </ul>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/pages/Settings.tsx
git commit -m "feat: implement Settings page with env var docs"
```

---

## Task 16: Final Integration Check

- [ ] **Step 1: Chạy toàn bộ backend tests**

```bash
cd E:/AIAuto
python -m pytest tests/ -v
```
Expected: tất cả PASSED

- [ ] **Step 2: Khởi động backend**

```bash
cd E:/AIAuto
cp .env.example .env  # điền giá trị thật
uvicorn backend.main:app --reload --port 8000
```

- [ ] **Step 3: Khởi động frontend**

```bash
cd E:/AIAuto/frontend
npm run dev
```

- [ ] **Step 4: Smoke test E2E flow**

1. Mở `http://localhost:5173`
2. Upload trang — drag & drop file JSON mẫu, chọn type "gdd", bấm Parse & Generate
3. Test Cases trang — approve 2-3 test case
4. Run trang — bấm Start Run, xem progress log
5. Results trang — xem kết quả
6. Report trang — xem failed cases

- [ ] **Step 5: Commit cuối**

```bash
cd E:/AIAuto
git add .
git commit -m "feat: complete AIAuto v1 implementation"
```

---

## Checklist Cuối

- [ ] Tất cả unit tests pass (`pytest tests/ -v`)
- [ ] Backend chạy không lỗi (`uvicorn backend.main:app --reload`)
- [ ] Frontend compile không lỗi (`npm run dev`)
- [ ] E2E flow upload → generate → review → run → report hoạt động
- [ ] `.env.example` có đủ biến
- [ ] Không commit `.env` thật
