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
