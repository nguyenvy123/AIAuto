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
    openai_proxy_url: str = ""
    openai_proxy_key: str = ""
    openai_proxy_model: str = "claude-sonnet-4-6"

    class Config:
        env_file = ".env"

settings = Settings()
