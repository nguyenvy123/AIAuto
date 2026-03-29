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
    allow_origins=["http://localhost:5173", "http://localhost:5174", "http://localhost:3000"],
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
