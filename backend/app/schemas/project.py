from typing import List, Optional
from pydantic import BaseModel, Field


class RegionItem(BaseModel):
    region_id: str
    name: str
    category: str = "wall"
    polygon: List[List[float]] = Field(..., min_length=3)
    material_id: Optional[str] = None
    color: Optional[str] = None
    texture: Optional[str] = None
    visible: bool = True
    suggested: bool = False


class ProjectCreateResponse(BaseModel):
    project_id: str
    project_name: str
    image_url: str
    image_width: int
    image_height: int
    quality_warnings: List[str] = []


class ProjectDetail(BaseModel):
    project_id: str
    project_name: str
    image_url: str
    image_width: int
    image_height: int
    preview_url: Optional[str] = None
    designs: List[dict] = []
    regions: List[RegionItem] = []
    rate_overrides: dict = {}
    quality_warnings: List[str] = []
    created_at: str
