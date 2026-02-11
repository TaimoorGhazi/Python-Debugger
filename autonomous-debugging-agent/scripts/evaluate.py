from __future__ import annotations

import json
from pathlib import Path


def evaluate(results_path: str) -> dict:
    path = Path(results_path)
    if not path.exists():
        return {"total": 0, "success": 0}
    data = json.loads(path.read_text(encoding="utf-8"))
    total = len(data)
    success = sum(1 for item in data if item.get("success"))
    return {"total": total, "success": success}


if __name__ == "__main__":
    stats = evaluate("metrics/results.json")
    print(json.dumps(stats))
