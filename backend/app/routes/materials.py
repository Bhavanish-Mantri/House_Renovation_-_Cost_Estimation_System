import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "materials.json"

router = APIRouter(prefix="/api/materials", tags=["materials"])


class MaterialUpdate(BaseModel):
    rate: Optional[float] = Field(default=None, ge=0)
    coverage: Optional[float] = Field(default=None, gt=0)
    wastage_percent: Optional[float] = Field(default=None, ge=0, le=100)
    labour_rate: Optional[float] = Field(default=None, ge=0)


def load_materials() -> List[Dict[str, Any]]:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def save_materials(materials: List[Dict[str, Any]]) -> None:
    DATA_PATH.write_text(json.dumps(materials, indent=2), encoding="utf-8")


@router.get("")
def get_materials():
    return {
        "note": "Read-only sample rates for demonstration only. Customize rates per project in the Estimate step.",
        "materials": load_materials(),
    }
