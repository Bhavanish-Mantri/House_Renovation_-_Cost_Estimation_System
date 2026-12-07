import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.config import PROJECTS_DIR


def _project_path(project_id: str) -> Path:
    safe_id = "".join(c for c in project_id if c.isalnum() or c in ("-", "_"))
    return PROJECTS_DIR / f"{safe_id}.json"


def save_project(data: Dict[str, Any]) -> None:
    path = _project_path(data["project_id"])
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def load_project(project_id: str) -> Optional[Dict[str, Any]]:
    path = _project_path(project_id)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def list_projects() -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for p in sorted(PROJECTS_DIR.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        try:
            items.append(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            continue
    return items
