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
        db.close()
        engine.dispose()
    finally:
        os.unlink(db_path)
