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
