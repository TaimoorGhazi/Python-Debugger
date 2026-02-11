from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


# Load .env from the project root directory (where this config.py file is)
_project_root = Path(__file__).parent.parent
load_dotenv(_project_root / ".env")


@dataclass(frozen=True)
class Settings:
    groq_api_key: str
    groq_model: str
    max_iterations: int
    max_pipeline_retries: int
    docker_image: str
    mlflow_tracking_uri: str
    data_dir: str


def load_settings() -> Settings:
    data_dir = os.getenv("DATA_DIR", "data")
    return Settings(
        groq_api_key=os.getenv("GROQ_API_KEY", ""),
        groq_model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        max_iterations=int(os.getenv("MAX_ITERATIONS", "3")),
        max_pipeline_retries=int(os.getenv("MAX_PIPELINE_RETRIES", "2")),
        docker_image=os.getenv("DOCKER_IMAGE", "autonomous-debugging-sandbox:latest"),
        mlflow_tracking_uri=os.getenv("MLFLOW_TRACKING_URI", "mlruns"),
        data_dir=data_dir,
    )


settings = load_settings()
