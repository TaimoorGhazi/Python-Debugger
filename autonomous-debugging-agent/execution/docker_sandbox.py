from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional

import docker


@dataclass
class SandboxResult:
    exit_code: int
    logs: str


def run_in_sandbox(
    image: str,
    command: str,
    volumes: Optional[Dict[str, Dict[str, str]]] = None,
    working_dir: Optional[str] = None,
) -> SandboxResult:
    client = docker.from_env()
    container = client.containers.run(
        image=image,
        command=command,
        detach=True,
        volumes=volumes or {},
        working_dir=working_dir,
    )
    result = container.wait()
    logs = container.logs().decode("utf-8", errors="ignore")
    container.remove()
    return SandboxResult(exit_code=result.get("StatusCode", 1), logs=logs)
