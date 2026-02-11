from __future__ import annotations

import shutil
from pathlib import Path


def collect(source_dir: str, target_dir: str):
    source = Path(source_dir)
    target = Path(target_dir)
    target.mkdir(parents=True, exist_ok=True)
    for path in source.glob("*.py"):
        shutil.copy2(path, target / path.name)


if __name__ == "__main__":
    collect("data/test_bugs", "data/collected_bugs")
