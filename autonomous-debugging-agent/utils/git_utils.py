from __future__ import annotations

from pathlib import Path

from git import Repo


def get_repo_root(path: str = ".") -> str:
    repo = Repo(path, search_parent_directories=True)
    return str(Path(repo.working_tree_dir))


def list_changed_files(path: str = ".") -> list[str]:
    repo = Repo(path, search_parent_directories=True)
    return [item.a_path for item in repo.index.diff(None)]
