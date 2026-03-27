# AIAuto — Game Test Automation Pipeline Design

**Date:** 2026-03-26
**Status:** Draft

---

## Overview

AIAuto là hệ thống tự động hóa QA cho game mobile (Android/iOS) sử dụng engine Cocos. Hệ thống đọc tài liệu GDD, test plan, test spec (DOCX) và config kỹ thuật (XLSX/JSON), dùng Claude AI sinh test case có cấu trúc, cho QA review rồi tự động chạy test và báo bug lên Jira.

---

## Goals

- Giảm thời gian viết test case thủ công
- Chuẩn hóa quy trình QA cho game Cocos trên Android/iOS
- QA giữ quyền kiểm soát toàn bộ (assisted mode — không fully automated)
- Tích hợp trực tiếp với Jira để tạo bug ticket

---

## Non-Goals (v1)

- Không hỗ trợ game engine khác (Unity, Unreal, Godot)
- Không chạy trên real device — chỉ emulator/simulator
- Không fully automated — QA luôn approve trước khi chạy
- Không có authentication/access control — single-user local tool
- Không có parallel test execution
- Không có test case versioning hay CI/CD integration

---

## Architecture

### Approach: Monolithic Pipeline with Web UI

```
[QA] → Upload Docs → Parse → Generate (Claude) → QA Review → Run Test → Report to Jira
```

### Project Structure

```
E:/AIAuto/
├── backend/
│   ├── api/
│   │   ├── upload.py
│   │   ├── generate.py
│   │   ├── testcases.py
│   │   ├── runner.py
│   │   └── reporter.py
│   ├── parser/
│   │   ├── docx_parser.py
│   │   ├── xlsx_parser.py
│   │   └── json_parser.py
│   ├── generator/
│   │   ├── prompt_builder.py
│   │   └── claude_client.py
│   ├── runner/
│   │   ├── appium_runner.py
│   │   └── api_runner.py
│   ├── reporter/
│   │   └── jira_client.py
│   ├── shared/
│   │   ├── models.py
│   │   ├── config.py
│   │   └── utils.py
│   └── main.py
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Upload.tsx
│   │   │   ├── TestCases.tsx
│   │   │   ├── Run.tsx
│   │   │   ├── Results.tsx
│   │   │   └── Report.tsx
│   │   ├── components/
│   │   └── store/
│   └── package.json
├── data/
│   ├── input/           # File upload từ QA
│   ├── results/         # Screenshots từ test run
│   └── aiauto.db        # SQLite database (single source of truth)
├── .env
└── README.md
```

**Lưu ý về storage**: SQLite database là nguồn dữ liệu duy nhất (single source of truth). Không có thư mục `data/test_cases/` — tất cả test case lưu trong bảng `test_cases`. Screenshots lưu file system tại `data/results/` vì là binary data, path được lưu trong DB.

---

## Tech Stack

| Layer | Công nghệ |
|---|---|
| Backend | Python 3.11+, FastAPI |
| LLM | Claude API (`claude-sonnet-4-6`) |
| UI Automation | Appium + Python client |
| API Testing | httpx |
| Database | SQLite + SQLAlchemy |
| Realtime | WebSocket (FastAPI native) |
| Frontend | React 18 + Vite |
| UI Components | shadcn/ui + Tailwind CSS |
| State | Zustand |
| API calls (FE) | TanStack Query |
| Bug tracking | Jira REST API v3 |
| Config | .env + pydantic-settings |

---

## Environment Variables

File `.env` cần có các biến sau:

```env
# Claude API
ANTHROPIC_API_KEY=

# Jira
JIRA_URL=https://yourcompany.atlassian.net
JIRA_USER_EMAIL=
JIRA_API_TOKEN=
JIRA_PROJECT_KEY=

# App
APP_HOST=localhost
APP_PORT=8000
DATA_DIR=./data
```

---

## Module Details

### 1. Parser Module

**Document types enum** (`ParsedDocument.type`):
- `gdd` — Game Design Document
- `test_plan` — Test plan tổng thể
- `test_spec` — Test spec chi tiết cho feature
- `config` — Config kỹ thuật (balance, level, item data)

**DOCX parsing**: dùng `python-docx`, extract heading/paragraph structure, nhận diện section theo heading level và keyword (Feature, Scenario, Expected Result, Precondition).

**XLSX parsing**: dùng `openpyxl`, map từng sheet thành list objects, dùng row đầu làm header.

**JSON parsing**: load + validate schema cơ bản.

Output `ParsedDocument` (lưu DB dưới dạng JSON string trong cột `parsed_json`):

```json
{
  "id": "doc-uuid",
  "source": "gdd_v2.docx",
  "type": "gdd",
  "sections": [
    { "title": "Login Flow", "content": "..." },
    { "title": "Battle System", "content": "..." }
  ]
}
```

---

### 2. Generator Module

**Prompt template** (lưu trong `generator/prompts/system_prompt.txt`):

```
Bạn là QA Engineer chuyên game mobile sử dụng engine Cocos (CocosCreator).
Game chạy trên Android/iOS. Nhiệm vụ của bạn là sinh test case từ tài liệu được cung cấp.

Với mỗi test case, hãy xuất ra JSON theo format sau:
- id: string (TC-XXX)
- title: string (tiếng Việt)
- type: "ui" hoặc "api"
- priority: "high" | "medium" | "low"
- preconditions: string[]
- steps: object[] (xem schema bên dưới theo type)
- expected: string

Nếu type = "ui", steps là mảng UIAction:
{ "action": "tap|swipe|input|assert_visible|assert_text|wait", "target": "accessibility_label_id", "value": "optional" }
- "target" PHẢI là accessibility label string chính xác (ví dụ: "btn_login", "screen_home", "input_username")
- KHÔNG dùng mô tả tự nhiên như "nút đăng nhập" hay "màn hình chính"
- Với action "swipe": value là hướng "up|down|left|right"
- Với action "wait": value là số giây (ví dụ: "2")
- Với action "assert_text": value là text cần kiểm tra

Nếu type = "api", steps là mảng APIAction:
{ "method": "GET|POST|PUT|DELETE", "endpoint": "/path", "headers": {}, "body": {}, "assert_status": 200, "assert_body": {} }
- "assert_body" chỉ hỗ trợ equality check đơn giản: { "field": "expected_value" }
- Để kiểm tra field tồn tại: { "field": null } (null = chỉ cần tồn tại, không kiểm tra value)
- Không dùng MongoDB-style operators ($exists, $eq, v.v.)

Trả về mảng JSON các test case. Không có text ngoài JSON.
```

**Ngôn ngữ output**: Claude sinh test case bằng **tiếng Việt** (title, expected, preconditions). Steps sử dụng `target` là element ID/selector — ngôn ngữ kỹ thuật, không phụ thuộc locale.

**Retry**: 3 lần với exponential backoff (1s, 2s, 4s). Nếu vẫn fail → báo QA.

---

### 3. Test Case Schema

**UI Test Case:**
```json
{
  "id": "TC-001",
  "title": "Login với tài khoản hợp lệ",
  "type": "ui",
  "priority": "high",
  "preconditions": ["App đã cài đặt", "Server đang chạy"],
  "steps": [
    { "action": "assert_visible", "target": "screen_login" },
    { "action": "input", "target": "input_username", "value": "testuser" },
    { "action": "input", "target": "input_password", "value": "123456" },
    { "action": "tap", "target": "btn_login" },
    { "action": "assert_visible", "target": "screen_home" }
  ],
  "expected": "Chuyển vào màn hình Home sau khi login thành công",
  "status": "pending_review"
}
```

**API Test Case:**
```json
{
  "id": "TC-042",
  "title": "API Login trả về token hợp lệ",
  "type": "api",
  "priority": "high",
  "preconditions": ["Server đang chạy"],
  "steps": [
    {
      "method": "POST",
      "endpoint": "/api/v1/auth/login",
      "headers": { "Content-Type": "application/json" },
      "body": { "username": "testuser", "password": "123456" },
      "assert_status": 200,
      "assert_body": { "token": null }
    }
  ],
  "expected": "Response 200 với token trong body",
  "status": "pending_review"
}
```

`status` enum: `pending_review` | `approved` | `rejected`

---

### 4. Runner Module

#### UI Test — Appium + Cocos

**Quan trọng**: Cocos engine render toàn bộ game UI lên một OpenGL/Metal canvas. Appium không thể dùng XPath hay accessibility ID để tìm element trong canvas game. Để automation hoạt động, cần một trong hai phương án:

**Phương án A (khuyến nghị cho v1)**: Game team thêm **accessibility labels** cho các element quan trọng (buttons, inputs, screens) thông qua Cocos accessibility API. Appium sẽ tìm qua `accessibility id`.

**Phương án B (nếu không thêm được accessibility)**: Dùng **image-based matching** — Appium chụp screenshot, dùng template matching (OpenCV) để tìm element theo ảnh mẫu. Tốc độ chậm hơn và fragile hơn.

**v1 scope**: Chỉ hỗ trợ Phương án A. Game team phải đảm bảo accessibility labels tồn tại cho các element trong test case. Nếu element không tìm được → step fail với message rõ ràng.

**Runner thực thi steps:**
```
for each step in test_case.steps:
  - "tap"           → driver.find_element(ACCESSIBILITY_ID, target).click()
  - "input"         → driver.find_element(ACCESSIBILITY_ID, target).send_keys(value)
  - "swipe"         → driver.swipe(direction=value)  -- value: "up"|"down"|"left"|"right"
  - "assert_visible"→ assert element exists + visible
  - "assert_text"   → assert element.text == value
  - "wait"          → time.sleep(value)

  nếu step fail → capture screenshot → mark step FAIL → dừng test case này
```

#### API Test — httpx
- Đọc steps là list APIAction
- Thực thi tuần tự: gọi endpoint, assert status + body
- `assert_body`: với mỗi key-value trong dict — nếu value là `null` → chỉ kiểm tra key tồn tại; nếu value khác null → kiểm tra bằng nhau (equality)
- Kết quả từng step lưu vào result

#### Execution order
Test case chạy tuần tự (không parallel), theo thứ tự `priority` (high → medium → low), sau đó theo `id`.

#### Test result status
- `pass` — tất cả steps thành công
- `fail` — ít nhất một step thất bại (expected behavior)
- `error` — exception không mong đợi (app crash, connection lost, timeout)

---

### 5. Reporter Module

Với mỗi test result có status `fail` hoặc `error`:

1. Tạo Jira ticket draft:
   - **Summary**: `[AUTO] {test_case.title}`
   - **Description**: Steps đã chạy, step nào fail, expected vs actual
   - **Priority**: map từ test case priority
   - **Labels**: `["auto-generated", "aiauto"]`
   - **Attachment**: screenshot nếu có (upload riêng sau khi tạo ticket)

2. QA preview ticket draft trên UI trước khi submit. QA có thể edit summary/description.

3. QA bấm "Submit to Jira" → gọi Jira REST API v3:
   - `POST /rest/api/3/issue` → tạo ticket
   - `POST /rest/api/3/issue/{key}/attachments` → upload screenshot (nếu có)

4. Lưu `jira_key` + `url` vào bảng `jira_tickets` để tránh tạo duplicate.

**Lưu ý**: Jira attachment upload yêu cầu permission `ADD_ATTACHMENTS` trên project. Nếu thiếu permission → tạo ticket thành công nhưng bỏ qua attachment, log warning.

---

## Data Flow

```
[QA Upload File]
      │
      ▼
[Parser] ──── lỗi format ──→ UI báo lỗi rõ, reject file
      │
      ▼ ParsedDocument → lưu DB (documents table)
      │
[Generator] ── Claude error ──→ retry 3x → báo QA nếu vẫn fail
      │
      ▼ List<TestCase> status=pending_review → lưu DB (test_cases table)
      │
[QA Review UI] — "Parse & Generate" và "Review" là 2 bước riêng trên UI
  ├── Approve → status=approved
  ├── Edit   → QA sửa steps/expected → status=approved, ghi audit
  └── Reject → status=rejected, ghi audit
      │
      ▼ chỉ chạy status=approved, theo thứ tự: high→medium→low→id
      │
[Runner]
  ├── Kiểm tra emulator online trước khi run
  ├── Appium connect fail → báo lỗi, dừng toàn bộ run
  └── Step fail → screenshot → mark fail/error → tiếp tục case tiếp theo
      │
      ▼ List<TestResult> → lưu DB (test_results table)
      │
[Reporter]
  ├── Filter: status = fail hoặc error
  ├── QA preview + edit draft ticket
  ├── QA bấm Submit
  └── Jira API → lưu jira_key vào DB
```

---

## Database Schema (SQLite)

```sql
documents (
  id TEXT PRIMARY KEY,
  filename TEXT,
  type TEXT,              -- gdd | test_plan | test_spec | config
  parsed_json TEXT,       -- JSON string của ParsedDocument
  created_at DATETIME
)

test_cases (
  id TEXT PRIMARY KEY,    -- TC-001, TC-002...
  document_id TEXT,
  title TEXT,
  type TEXT,              -- ui | api
  priority TEXT,          -- high | medium | low
  preconditions_json TEXT,
  steps_json TEXT,        -- JSON string của list UIAction hoặc APIAction
  expected TEXT,
  status TEXT,            -- pending_review | approved | rejected
  reviewed_by TEXT,       -- username hoặc "qa" (free text, no auth in v1)
  reviewed_at DATETIME,
  is_edited_by_qa BOOLEAN DEFAULT FALSE,
  created_at DATETIME
)

test_runs (
  id TEXT PRIMARY KEY,
  started_at DATETIME,
  finished_at DATETIME,
  triggered_by TEXT       -- free text, mặc định "qa"
)

test_results (
  id TEXT PRIMARY KEY,
  run_id TEXT,
  test_case_id TEXT,
  status TEXT,            -- pass | fail | error
  screenshot_path TEXT,   -- relative path trong data/results/
  actual_result TEXT,     -- mô tả kết quả thực tế
  failed_step_index INTEGER,
  created_at DATETIME
)

jira_tickets (
  id TEXT PRIMARY KEY,
  result_id TEXT,
  jira_key TEXT,          -- e.g. PROJ-123, NULL nếu chưa submit thành công
  url TEXT,
  status TEXT,            -- queued | submitted | failed
  created_at DATETIME
)
```

---

## Error Handling

| Lỗi | Xử lý |
|---|---|
| File sai format/extension | Reject ngay khi upload, hiển thị lỗi cụ thể |
| DOCX không có heading structure | Parse best-effort, cảnh báo QA về chất lượng output |
| Claude API timeout/error | Retry 3x exponential backoff (1s, 2s, 4s), báo QA nếu vẫn fail |
| Claude output không phải valid JSON | Retry với prompt yêu cầu JSON strict, log raw output |
| Appium không kết nối được emulator | Kiểm tra trước khi run, hiển thị hướng dẫn khởi động emulator |
| Accessibility element không tìm thấy | Mark step FAIL với message "Element '{target}' not found", capture screenshot |
| App crash trong test | Mark result ERROR, capture screenshot + logcat, tiếp tục case tiếp |
| Jira API fail khi tạo ticket | Đánh dấu `jira_tickets.status = 'queued'`, hiển thị trong trang Report để QA retry thủ công |
| Jira attachment permission denied | Tạo ticket thành công, bỏ qua attachment, log warning |

---

## Web UI Layout

```
┌─────────────────────────────────────────────────┐
│  AIAuto                              [Settings]  │
├──────────┬──────────────────────────────────────┤
│ Upload   │                                       │
│ TestCases│         MAIN CONTENT AREA             │
│ Run      │                                       │
│ Results  │                                       │
│ Report   │                                       │
└──────────┴──────────────────────────────────────┘
```

| Trang | Chức năng |
|---|---|
| **Upload** | Drag & drop file (docx/xlsx/json), chọn type cho mỗi file, nút "Parse" (bước 1), nút "Generate Test Cases" (bước 2 — sau khi parse xong) |
| **Test Cases** | Bảng filter (all/pending/approved/rejected), inline edit steps/expected, approve/reject từng case hoặc bulk approve, hiển thị badge "Edited by QA" |
| **Run** | Chọn test case approved, chọn emulator từ danh sách, bấm Run, xem progress bar + log stream realtime qua WebSocket |
| **Results** | Bảng pass/fail/error, click vào xem screenshot + steps detail + actual result |
| **Report** | List bug cards (title, priority, screenshot preview), checkbox chọn ticket, edit summary/description, nút "Submit to Jira", hiển thị Jira URL sau khi tạo |

---

## Testing Strategy (cho hệ thống AIAuto)

| Layer | Phương pháp |
|---|---|
| Parser | Unit test với file docx/xlsx/json mẫu — assert output schema |
| Generator | Mock Claude API, assert output JSON hợp lệ theo schema |
| Runner | Mock Appium driver + httpx, test logic xử lý pass/fail/error |
| Reporter | Mock Jira API, assert request payload đúng format |
| API endpoints | Integration test với FastAPI TestClient |
| Frontend | Manual test — ưu tiên kiểm tra E2E flow |
