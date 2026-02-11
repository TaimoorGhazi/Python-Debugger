from __future__ import annotations

from typing import Any, Dict

import mlflow

from core.config import settings


def start_run(run_name: str):
    mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
    return mlflow.start_run(run_name=run_name)


def log_metrics(metrics: Dict[str, Any]):
    for key, value in metrics.items():
        try:
            mlflow.log_metric(key, value)
        except Exception:
            continue
