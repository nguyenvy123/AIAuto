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
    config_json = Column(Text, nullable=True)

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
